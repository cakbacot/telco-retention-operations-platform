"""Logika bisnis: siklus status kasus retensi, RBAC operasional, CSV batch, dan agregasi KPI."""
import csv
import io
import json
import sqlite3

from fastapi import HTTPException

from .model_service import ChurnModel, recommend_offer, risk_category
from .repositories import (
    customer_row_to_feature_dict,
    insert_assessment,
    log_audit,
    query_customers_with_latest_score,
    upsert_customer,
    utc_now,
)
from .schemas import CustomerInput

# Aturan transisi status siklus kasus retensi (State Machine)
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "Open": {"Contacted", "Churned"},
    "Contacted": {"Offer Sent", "Retained", "Churned"},
    "Offer Sent": {"Retained", "Churned", "Contacted"},
    "Retained": set(),
    "Churned": set(),
}

TERMINAL_STATUSES = {"Retained", "Churned"}


def validate_case_transition(current_status: str, next_status: str, actor_role: str) -> None:
    if current_status == next_status:
        return
    # Supervisor (lead) atau admin boleh membuka kembali kasus terminal ke Open
    if current_status in TERMINAL_STATUSES and next_status == "Open" and actor_role in {"admin", "lead"}:
        return
    allowed = ALLOWED_TRANSITIONS.get(current_status, set())
    if next_status not in allowed:
        raise HTTPException(
            status_code=409,
            detail=f"Transisi status tidak diizinkan dari '{current_status}' ke '{next_status}'.",
        )


def score_feature_row(model: ChurnModel, row: dict) -> dict:
    data = dict(row)
    if data.get("TotalCharges") is None:
        data["TotalCharges"] = round(float(data["tenure"]) * float(data["MonthlyCharges"]), 2)
    p = model.predict_proba(data)
    cat = risk_category(p)
    factors = model.top_factors(data)
    offer = recommend_offer(data, cat)
    return {
        "churn_probability": round(p, 4),
        "prediction": "Yes" if p >= 0.5 else "No",
        "risk_category": cat,
        "recommended_offer": offer,
        "top_factors": factors,
        "snapshot": data,
    }


def next_case_number(conn: sqlite3.Connection) -> str:
    row = conn.execute("SELECT COUNT(*) AS cnt FROM retention_cases").fetchone()
    seq = int(row["cnt"]) + 1
    return f"RET-2026-{seq:04d}"


def create_retention_case(
    conn: sqlite3.Connection,
    model: ChurnModel,
    actor: dict,
    customer_id: int,
    assigned_to: int | None,
    priority: str | None,
    recommended_offer: str | None,
    note: str,
) -> dict:
    cust = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
    if not cust:
        raise HTTPException(status_code=404, detail="Pelanggan tidak ditemukan.")

    open_existing = conn.execute(
        "SELECT case_number, status FROM retention_cases WHERE customer_id = ? AND status NOT IN ('Retained', 'Churned')",
        (customer_id,),
    ).fetchone()
    if open_existing:
        raise HTTPException(
            status_code=409,
            detail=f"Pelanggan sudah memiliki kasus aktif ({open_existing['case_number']} — {open_existing['status']}).",
        )

    latest = conn.execute(
        "SELECT * FROM churn_assessments WHERE customer_id = ? ORDER BY id DESC LIMIT 1",
        (customer_id,),
    ).fetchone()
    feat = customer_row_to_feature_dict(cust)
    if not latest:
        scored = score_feature_row(model, feat)
        assess_id = insert_assessment(
            conn,
            customer_id,
            actor["id"],
            "customer_eval",
            scored["churn_probability"],
            scored["prediction"],
            scored["risk_category"],
            scored["top_factors"],
            scored["snapshot"],
        )
        risk = scored["risk_category"]
        auto_offer = scored["recommended_offer"]
    else:
        assess_id = int(latest["id"])
        risk = latest["risk_category"]
        auto_offer = recommend_offer(feat, risk)

    prio = priority or ("High" if risk == "Tinggi" else "Medium" if risk == "Sedang" else "Low")
    assignee = assigned_to if assigned_to is not None else (actor["id"] if actor["role"] == "agent" else None)
    if assignee is not None:
        u = conn.execute("SELECT id FROM users WHERE id = ? AND is_active = 1", (assignee,)).fetchone()
        if not u:
            raise HTTPException(status_code=422, detail="Petugas yang ditugaskan tidak valid atau tidak aktif.")

    now = utc_now()
    cnum = next_case_number(conn)
    cur = conn.execute(
        """
        INSERT INTO retention_cases (
            case_number, customer_id, latest_assessment_id, assigned_to, status,
            priority, recommended_offer, outcome_notes, opened_at, updated_at, closed_at
        ) VALUES (?, ?, ?, ?, 'Open', ?, ?, ?, ?, ?, NULL)
        """,
        (cnum, customer_id, assess_id, assignee, prio, recommended_offer or auto_offer, note, now, now),
    )
    case_id = int(cur.lastrowid)
    conn.execute(
        "INSERT INTO case_notes (case_id, author_id, status_from, status_to, note, created_at) VALUES (?, ?, NULL, 'Open', ?, ?)",
        (case_id, actor["id"], note, now),
    )
    log_audit(conn, actor["id"], "CASE_CREATED", "retention_case", cnum, {"customer_id": customer_id, "priority": prio})
    return get_case_detail(conn, case_id)


def update_retention_case(
    conn: sqlite3.Connection,
    actor: dict,
    case_id: int,
    status: str | None,
    assigned_to: int | None,
    priority: str | None,
    recommended_offer: str | None,
    note: str,
) -> dict:
    rc = conn.execute("SELECT * FROM retention_cases WHERE id = ?", (case_id,)).fetchone()
    if not rc:
        raise HTTPException(status_code=404, detail="Kasus retensi tidak ditemukan.")

    if actor["role"] == "agent":
        if rc["assigned_to"] not in (None, actor["id"]):
            raise HTTPException(status_code=403, detail="Agent hanya dapat memperbarui kasus miliknya atau yang belum ditugaskan.")
        if assigned_to is not None and assigned_to != actor["id"]:
            raise HTTPException(status_code=403, detail="Agent tidak berwenang mengalihkan kasus ke petugas lain.")

    old_status = rc["status"]
    new_status = status or old_status
    validate_case_transition(old_status, new_status, actor["role"])

    new_assignee = assigned_to if assigned_to is not None else (actor["id"] if rc["assigned_to"] is None and actor["role"] == "agent" else rc["assigned_to"])
    if new_assignee is not None:
        u = conn.execute("SELECT id FROM users WHERE id = ? AND is_active = 1", (new_assignee,)).fetchone()
        if not u:
            raise HTTPException(status_code=422, detail="Petugas tujuan tidak valid atau nonaktif.")

    new_prio = priority or rc["priority"]
    new_offer = recommended_offer or rc["recommended_offer"]
    now = utc_now()
    closed_at = now if new_status in TERMINAL_STATUSES else (None if new_status == "Open" else rc["closed_at"])

    conn.execute(
        """
        UPDATE retention_cases
        SET status=?, assigned_to=?, priority=?, recommended_offer=?, outcome_notes=?, updated_at=?, closed_at=?
        WHERE id=?
        """,
        (new_status, new_assignee, new_prio, new_offer, note, now, closed_at, case_id),
    )
    conn.execute(
        "INSERT INTO case_notes (case_id, author_id, status_from, status_to, note, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (case_id, actor["id"], old_status, new_status, note, now),
    )
    log_audit(
        conn,
        actor["id"],
        "CASE_UPDATED",
        "retention_case",
        rc["case_number"],
        {"status_from": old_status, "status_to": new_status, "priority": new_prio},
    )
    return get_case_detail(conn, case_id)


def list_cases(conn: sqlite3.Connection, status: str = "", priority: str = "") -> list[dict]:
    sql = """
    SELECT
        rc.*,
        c.customer_code,
        c.full_name AS customer_name,
        c.monthly_charges,
        c.contract,
        c.tenure,
        a.churn_probability,
        a.risk_category,
        u.full_name AS assignee_name
    FROM retention_cases rc
    INNER JOIN customers c ON c.id = rc.customer_id
    LEFT JOIN churn_assessments a ON a.id = rc.latest_assessment_id
    LEFT JOIN users u ON u.id = rc.assigned_to
    WHERE 1=1
    """
    params: list = []
    if status:
        sql += " AND rc.status = ?"
        params.append(status)
    if priority:
        sql += " AND rc.priority = ?"
        params.append(priority)
    sql += """
    ORDER BY
        CASE rc.status
            WHEN 'Open' THEN 1
            WHEN 'Contacted' THEN 2
            WHEN 'Offer Sent' THEN 3
            ELSE 4
        END ASC,
        COALESCE(a.churn_probability, 0) DESC,
        rc.id DESC
    """
    rows = conn.execute(sql, params).fetchall()
    return [_format_case_row(conn, r) for r in rows]


def get_case_detail(conn: sqlite3.Connection, case_id: int) -> dict:
    row = conn.execute(
        """
        SELECT
            rc.*,
            c.customer_code,
            c.full_name AS customer_name,
            c.monthly_charges,
            c.contract,
            c.tenure,
            a.churn_probability,
            a.risk_category,
            u.full_name AS assignee_name
        FROM retention_cases rc
        INNER JOIN customers c ON c.id = rc.customer_id
        LEFT JOIN churn_assessments a ON a.id = rc.latest_assessment_id
        LEFT JOIN users u ON u.id = rc.assigned_to
        WHERE rc.id = ?
        """,
        (case_id,),
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Kasus retensi tidak ditemukan.")
    return _format_case_row(conn, row)


def _format_case_row(conn: sqlite3.Connection, r: sqlite3.Row) -> dict:
    notes_rows = conn.execute(
        """
        SELECT cn.*, COALESCE(u.full_name, 'Sistem') AS author_name
        FROM case_notes cn
        LEFT JOIN users u ON u.id = cn.author_id
        WHERE cn.case_id = ?
        ORDER BY cn.id ASC
        """,
        (r["id"],),
    ).fetchall()
    return {
        "id": r["id"],
        "case_number": r["case_number"],
        "customer_id": r["customer_id"],
        "customer_code": r["customer_code"],
        "customer_name": r["customer_name"],
        "monthly_charges": r["monthly_charges"],
        "contract": r["contract"],
        "tenure": r["tenure"],
        "churn_probability": r["churn_probability"],
        "risk_category": r["risk_category"],
        "assigned_to": r["assigned_to"],
        "assignee_name": r["assignee_name"],
        "status": r["status"],
        "priority": r["priority"],
        "recommended_offer": r["recommended_offer"],
        "outcome_notes": r["outcome_notes"],
        "opened_at": r["opened_at"],
        "updated_at": r["updated_at"],
        "closed_at": r["closed_at"],
        "notes": [
            {
                "id": n["id"],
                "author_name": n["author_name"],
                "status_from": n["status_from"],
                "status_to": n["status_to"],
                "note": n["note"],
                "created_at": n["created_at"],
            }
            for n in notes_rows
        ],
    }


def compute_dashboard_summary(conn: sqlite3.Connection) -> dict:
    customers = query_customers_with_latest_score(conn)
    high = [c for c in customers if c["risk_category"] == "Tinggi"]
    med = [c for c in customers if c["risk_category"] == "Sedang"]
    low = [c for c in customers if c["risk_category"] == "Rendah"]

    mrr_high = round(sum(c["monthly_charges"] for c in high), 2)
    mrr_med = round(sum(c["monthly_charges"] for c in med), 2)
    mrr_low = round(sum(c["monthly_charges"] for c in low), 2)
    mrr_total = round(sum(c["monthly_charges"] for c in customers), 2)

    status_counts = {"Open": 0, "Contacted": 0, "Offer Sent": 0, "Retained": 0, "Churned": 0}
    for row in conn.execute("SELECT status, COUNT(*) AS cnt FROM retention_cases GROUP BY status").fetchall():
        status_counts[row["status"]] = int(row["cnt"])

    open_active = status_counts["Open"] + status_counts["Contacted"] + status_counts["Offer Sent"]
    retained = status_counts["Retained"]
    churned = status_counts["Churned"]
    closed_total = retained + churned
    success_rate = round((retained / closed_total) * 100, 1) if closed_total > 0 else 0.0

    by_contract = {"Month-to-month": 0, "One year": 0, "Two year": 0}
    for c in high:
        by_contract[c["contract"]] = by_contract.get(c["contract"], 0) + 1

    return {
        "total_customers": len(customers),
        "high_risk_count": len(high),
        "medium_risk_count": len(med),
        "low_risk_count": len(low),
        "mrr_total": mrr_total,
        "mrr_high_risk": mrr_high,
        "mrr_medium_risk": mrr_med,
        "mrr_low_risk": mrr_low,
        "open_cases_count": open_active,
        "retained_cases_count": retained,
        "churned_cases_count": churned,
        "retention_success_rate": success_rate,
        "cases_by_status": status_counts,
        "high_risk_by_contract": by_contract,
    }


def process_csv_batch(
    conn: sqlite3.Connection,
    model: ChurnModel,
    actor: dict,
    csv_text: str,
    persist_customers: bool,
    max_rows: int,
) -> list[dict]:
    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames:
        raise HTTPException(status_code=422, detail="File CSV kosong atau tidak memiliki baris header.")

    rows = list(reader)
    if not 1 <= len(rows) <= max_rows:
        raise HTTPException(status_code=422, detail=f"Jumlah baris CSV harus antara 1 hingga {max_rows}.")

    results: list[dict] = []
    for idx, raw in enumerate(rows):
        cleaned = {k.strip(): (v.strip() if isinstance(v, str) else v) for k, v in raw.items() if k}
        if cleaned.get("SeniorCitizen") in {"0", "1"}:
            cleaned["SeniorCitizen"] = "Yes" if cleaned["SeniorCitizen"] == "1" else "No"
        if cleaned.get("TotalCharges") in {"", None}:
            cleaned["TotalCharges"] = None
        try:
            validated = CustomerInput(**cleaned)
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"Baris CSV ke-{idx + 1} tidak valid: {exc}") from exc

        feat = validated.model_dump()
        scored = score_feature_row(model, feat)
        code = cleaned.get("customer_code") or cleaned.get("customerID") or f"CSV-{idx + 1:04d}"
        name = cleaned.get("full_name") or f"Pelanggan Batch {code}"

        cust_id: int | None = None
        if persist_customers:
            cust_id = upsert_customer(conn, str(code).upper()[:24], str(name)[:80], scored["snapshot"])

        assess_id = insert_assessment(
            conn,
            cust_id,
            actor["id"],
            "batch_csv",
            scored["churn_probability"],
            scored["prediction"],
            scored["risk_category"],
            scored["top_factors"],
            scored["snapshot"],
        )
        results.append(
            {
                "index": idx,
                "assessment_id": assess_id,
                "customer_code": str(code).upper()[:24],
                "full_name": str(name)[:80],
                "churn_probability": scored["churn_probability"],
                "prediction": scored["prediction"],
                "risk_category": scored["risk_category"],
                "recommended_offer": scored["recommended_offer"],
                "top_factors": scored["top_factors"],
            }
        )

    log_audit(
        conn,
        actor["id"],
        "BATCH_CSV_SCORED",
        "churn_assessment",
        None,
        {"rows": len(results), "persisted": persist_customers},
    )
    return sorted(results, key=lambda x: x["churn_probability"], reverse=True)


def export_customers_csv(conn: sqlite3.Connection, risk: str = "", contract: str = "") -> str:
    customers = query_customers_with_latest_score(conn, risk=risk, contract=contract)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "customer_code",
            "full_name",
            "tenure",
            "contract",
            "internet_service",
            "payment_method",
            "monthly_charges",
            "total_charges",
            "churn_probability",
            "risk_category",
            "active_case_number",
            "active_case_status",
        ]
    )
    for c in customers:
        writer.writerow(
            [
                c["customer_code"],
                c["full_name"],
                c["tenure"],
                c["contract"],
                c["internet_service"],
                c["payment_method"],
                c["monthly_charges"],
                c["total_charges"],
                c["churn_probability"],
                c["risk_category"],
                c["active_case_number"] or "",
                c["active_case_status"] or "",
            ]
        )
    return buf.getvalue()


def list_audit_logs(conn: sqlite3.Connection, limit: int = 100) -> list[dict]:
    rows = conn.execute(
        """
        SELECT a.*, u.username AS actor_username, u.role AS actor_role
        FROM audit_logs a
        LEFT JOIN users u ON u.id = a.actor_id
        ORDER BY a.id DESC
        LIMIT ?
        """,
        (min(max(limit, 1), 300),),
    ).fetchall()
    return [
        {
            "id": r["id"],
            "actor_username": r["actor_username"],
            "actor_role": r["actor_role"],
            "action": r["action"],
            "entity_type": r["entity_type"],
            "entity_id": r["entity_id"],
            "detail": json.loads(r["detail_json"]) if r["detail_json"] else {},
            "created_at": r["created_at"],
        }
        for r in rows
    ]
