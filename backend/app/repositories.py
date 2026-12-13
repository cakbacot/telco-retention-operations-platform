"""Lapisan akses data (Repository) SQLite dengan query terparameterisasi."""
import json
import sqlite3
from datetime import datetime, timezone


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log_audit(
    conn: sqlite3.Connection,
    actor_id: int | None,
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    detail: dict | None = None,
) -> None:
    conn.execute(
        """
        INSERT INTO audit_logs (actor_id, action, entity_type, entity_id, detail_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (actor_id, action, entity_type, entity_id, json.dumps(detail or {}, ensure_ascii=False), utc_now()),
    )


def get_user_by_username(conn: sqlite3.Connection, username: str) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def get_user_by_id(conn: sqlite3.Connection, user_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def list_users(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT id, username, full_name, role, is_active, created_at FROM users ORDER BY id ASC"
    ).fetchall()


def upsert_customer(conn: sqlite3.Connection, code: str, full_name: str, row: dict) -> int:
    now = utc_now()
    total_charges = row["TotalCharges"] if row.get("TotalCharges") is not None else row["tenure"] * row["MonthlyCharges"]
    existing = conn.execute("SELECT id FROM customers WHERE customer_code = ?", (code,)).fetchone()
    params = (
        full_name,
        row["gender"],
        row["SeniorCitizen"],
        row["Partner"],
        row["Dependents"],
        int(row["tenure"]),
        row["PhoneService"],
        row["MultipleLines"],
        row["InternetService"],
        row["OnlineSecurity"],
        row["OnlineBackup"],
        row["DeviceProtection"],
        row["TechSupport"],
        row["StreamingTV"],
        row["StreamingMovies"],
        row["Contract"],
        row["PaperlessBilling"],
        row["PaymentMethod"],
        float(row["MonthlyCharges"]),
        float(total_charges),
        now,
    )
    if existing:
        conn.execute(
            """
            UPDATE customers SET
                full_name=?, gender=?, senior_citizen=?, partner=?, dependents=?,
                tenure=?, phone_service=?, multiple_lines=?, internet_service=?,
                online_security=?, online_backup=?, device_protection=?, tech_support=?,
                streaming_tv=?, streaming_movies=?, contract=?, paperless_billing=?,
                payment_method=?, monthly_charges=?, total_charges=?, updated_at=?
            WHERE id=?
            """,
            (*params, existing["id"]),
        )
        return int(existing["id"])
    cur = conn.execute(
        """
        INSERT INTO customers (
            customer_code, full_name, gender, senior_citizen, partner, dependents,
            tenure, phone_service, multiple_lines, internet_service,
            online_security, online_backup, device_protection, tech_support,
            streaming_tv, streaming_movies, contract, paperless_billing,
            payment_method, monthly_charges, total_charges, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (code, *params, now),
    )
    return int(cur.lastrowid)


def insert_assessment(
    conn: sqlite3.Connection,
    customer_id: int | None,
    assessed_by: int | None,
    source: str,
    probability: float,
    prediction: str,
    risk: str,
    top_factors: list[dict],
    snapshot: dict,
) -> int:
    cur = conn.execute(
        """
        INSERT INTO churn_assessments (
            customer_id, assessed_by, source, churn_probability, prediction,
            risk_category, top_factors_json, input_snapshot_json, assessed_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            customer_id,
            assessed_by,
            source,
            round(probability, 4),
            prediction,
            risk,
            json.dumps(top_factors, ensure_ascii=False),
            json.dumps(snapshot, ensure_ascii=False),
            utc_now(),
        ),
    )
    return int(cur.lastrowid)


def customer_row_to_feature_dict(c: sqlite3.Row) -> dict:
    return {
        "gender": c["gender"],
        "SeniorCitizen": c["senior_citizen"],
        "Partner": c["partner"],
        "Dependents": c["dependents"],
        "tenure": c["tenure"],
        "PhoneService": c["phone_service"],
        "MultipleLines": c["multiple_lines"],
        "InternetService": c["internet_service"],
        "OnlineSecurity": c["online_security"],
        "OnlineBackup": c["online_backup"],
        "DeviceProtection": c["device_protection"],
        "TechSupport": c["tech_support"],
        "StreamingTV": c["streaming_tv"],
        "StreamingMovies": c["streaming_movies"],
        "Contract": c["contract"],
        "PaperlessBilling": c["paperless_billing"],
        "PaymentMethod": c["payment_method"],
        "MonthlyCharges": c["monthly_charges"],
        "TotalCharges": c["total_charges"],
    }


def query_customers_with_latest_score(
    conn: sqlite3.Connection,
    search: str = "",
    risk: str = "",
    contract: str = "",
) -> list[dict]:
    sql = """
    WITH latest_assess AS (
        SELECT a.*
        FROM churn_assessments a
        INNER JOIN (
            SELECT customer_id, MAX(id) AS max_id
            FROM churn_assessments
            WHERE customer_id IS NOT NULL
            GROUP BY customer_id
        ) m ON a.id = m.max_id
    ),
    latest_open_case AS (
        SELECT rc.*
        FROM retention_cases rc
        INNER JOIN (
            SELECT customer_id, MAX(id) AS max_id
            FROM retention_cases
            GROUP BY customer_id
        ) mc ON rc.id = mc.max_id
    )
    SELECT
        c.*,
        la.churn_probability,
        la.prediction,
        la.risk_category,
        la.top_factors_json,
        loc.id AS active_case_id,
        loc.case_number AS active_case_number,
        loc.status AS active_case_status
    FROM customers c
    LEFT JOIN latest_assess la ON la.customer_id = c.id
    LEFT JOIN latest_open_case loc ON loc.customer_id = c.id
    WHERE 1=1
    """
    params: list = []
    if search:
        sql += " AND (LOWER(c.customer_code) LIKE ? OR LOWER(c.full_name) LIKE ?)"
        pat = f"%{search.lower().strip()}%"
        params.extend([pat, pat])
    if risk:
        sql += " AND la.risk_category = ?"
        params.append(risk)
    if contract:
        sql += " AND c.contract = ?"
        params.append(contract)
    sql += " ORDER BY COALESCE(la.churn_probability, 0) DESC, c.id ASC"
    rows = conn.execute(sql, params).fetchall()
    result = []
    for r in rows:
        factors = json.loads(r["top_factors_json"]) if r["top_factors_json"] else []
        result.append(
            {
                "id": r["id"],
                "customer_code": r["customer_code"],
                "full_name": r["full_name"],
                "tenure": r["tenure"],
                "contract": r["contract"],
                "internet_service": r["internet_service"],
                "payment_method": r["payment_method"],
                "monthly_charges": r["monthly_charges"],
                "total_charges": r["total_charges"],
                "churn_probability": r["churn_probability"],
                "prediction": r["prediction"],
                "risk_category": r["risk_category"],
                "top_factors": factors,
                "active_case_id": r["active_case_id"],
                "active_case_number": r["active_case_number"],
                "active_case_status": r["active_case_status"],
            }
        )
    return result
