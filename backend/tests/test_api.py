"""Suite pengujian otomatis RetainOps: unit test, integrasi API, RBAC, state machine kasus retensi, CSV batch, dan batas nilai."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.model_service import MODEL_PATH, ChurnModel, recommend_offer, risk_category
from app.security import create_access_token, decode_access_token, hash_password, verify_password

BASE_CUSTOMER = {"tenure": 12, "MonthlyCharges": 70.0}
RISKY_CUSTOMER = {
    "tenure": 2,
    "MonthlyCharges": 85.5,
    "InternetService": "Fiber optic",
    "Contract": "Month-to-month",
    "PaymentMethod": "Electronic check",
}
LOYAL_CUSTOMER = {
    "tenure": 60,
    "MonthlyCharges": 45.2,
    "InternetService": "DSL",
    "Contract": "Two year",
    "PaymentMethod": "Bank transfer (automatic)",
    "Partner": "Yes",
    "Dependents": "Yes",
    "OnlineSecurity": "Yes",
    "TechSupport": "Yes",
    "PaperlessBilling": "No",
}


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_retainops.db"
    settings = Settings(
        app_env="test",
        app_title="RetainOps Test",
        database_path=db_file,
        model_path=MODEL_PATH,
        secret_key="unit-test-secret-key-retainops",
        token_ttl_hours=2,
        max_batch_rows=50,
        cors_origins=["http://testserver"],
        auto_seed=True,
    )
    app = create_app(settings)
    with TestClient(app) as c:
        yield c


def auth_headers(client: TestClient, username: str, password: str) -> dict[str, str]:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ==================== 1. UNIT TESTS: SECURITY & MODEL ====================
def test_password_hash_and_verify():
    hashed = hash_password("SangatRahasia!99")
    assert hashed.startswith("pbkdf2_sha256$")
    assert verify_password("SangatRahasia!99", hashed) is True
    assert verify_password("SalahPassword", hashed) is False
    assert verify_password("apa", "format_rusak") is False


def test_access_token_tamper_and_expiry():
    tok = create_access_token(7, "agent1", "agent", "kunci-rahasia", ttl_hours=1)
    decoded = decode_access_token(tok, "kunci-rahasia")
    assert decoded is not None and decoded["sub"] == 7 and decoded["role"] == "agent"
    assert decode_access_token(tok + "x", "kunci-rahasia") is None
    assert decode_access_token(tok, "kunci-salah") is None
    expired = create_access_token(7, "agent1", "agent", "kunci-rahasia", ttl_hours=-1)
    assert decode_access_token(expired, "kunci-rahasia") is None


def test_model_encoding_and_offer_rules():
    m = ChurnModel()
    row = {
        **RISKY_CUSTOMER,
        "TotalCharges": 171.0,
        "gender": "Female",
        "SeniorCitizen": "No",
        "Partner": "No",
        "Dependents": "No",
        "PhoneService": "Yes",
        "MultipleLines": "No",
        "OnlineSecurity": "No",
        "OnlineBackup": "No",
        "DeviceProtection": "No",
        "TechSupport": "No",
        "StreamingTV": "No",
        "StreamingMovies": "No",
        "PaperlessBilling": "Yes",
    }
    vec = m.encode(row)
    assert vec.shape == (1, len(m.feature_names))
    p = m.predict_proba(row)
    assert 0.65 < p <= 1.0
    offer = recommend_offer(row, "Tinggi")
    assert "kontrak 1 tahun" in offer
    assert "Tidak perlu intervensi" in recommend_offer(row, "Rendah")


def test_unknown_category_raises_value_error():
    m = ChurnModel()
    with pytest.raises(ValueError):
        m.encode({"tenure": 1, "MonthlyCharges": 10, "TotalCharges": 10, "gender": "Invalid"})


@pytest.mark.parametrize(
    "prob,expected",
    [(0.0, "Rendah"), (0.349, "Rendah"), (0.35, "Sedang"), (0.649, "Sedang"), (0.65, "Tinggi"), (0.99, "Tinggi")],
)
def test_risk_category_boundaries(prob, expected):
    assert risk_category(prob) == expected


# ==================== 2. INFRASTRUCTURE & AUTHENTICATION ====================
def test_health_and_static_ui(client: TestClient):
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json() == {"status": "ok", "model": "churn_model.pth", "database": "connected"}
    ui = client.get("/")
    assert ui.status_code == 200 and "RETAINOPS" in ui.text
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/style.css").status_code == 200


def test_unauthenticated_requests_rejected(client: TestClient):
    assert client.get("/api/dashboard/summary").status_code == 401
    assert client.post("/api/predict", json=RISKY_CUSTOMER).status_code == 401
    assert client.get("/api/customers").status_code == 401


def test_login_valid_and_invalid_credentials(client: TestClient):
    bad = client.post("/api/auth/login", json={"username": "agent", "password": "wrongpassword"})
    assert bad.status_code == 401
    hdr = auth_headers(client, "agent", "AgentRetensi!2026")
    me = client.get("/api/auth/me", headers=hdr)
    assert me.status_code == 200 and me.json()["role"] == "agent"


# ==================== 3. RBAC & USER MANAGEMENT ====================
def test_rbac_restrictions_for_agent_and_lead(client: TestClient):
    agent_hdr = auth_headers(client, "agent", "AgentRetensi!2026")
    lead_hdr = auth_headers(client, "lead", "LeadRetensi!2026")
    admin_hdr = auth_headers(client, "admin", "AdminRetensi!2026")

    # Agent ditolak mengakses manajemen pengguna, audit log, dan tambah pelanggan
    assert client.get("/api/users", headers=agent_hdr).status_code == 403
    assert client.get("/api/audit-logs", headers=agent_hdr).status_code == 403
    assert (
        client.post(
            "/api/customers",
            headers=agent_hdr,
            json={"customer_code": "CUST-9001", "full_name": "Pelanggan Uji", **RISKY_CUSTOMER},
        ).status_code
        == 403
    )

    # Lead boleh mengakses audit log & tambah pelanggan, tetapi ditolak mengelola user
    assert client.get("/api/audit-logs", headers=lead_hdr).status_code == 200
    assert (
        client.post(
            "/api/customers",
            headers=lead_hdr,
            json={"customer_code": "CUST-9001", "full_name": "Pelanggan Uji", **RISKY_CUSTOMER},
        ).status_code
        == 201
    )
    assert client.get("/api/users", headers=lead_hdr).status_code == 403

    # Admin dapat membuat user baru dan menonaktifkannya
    created = client.post(
        "/api/users",
        headers=admin_hdr,
        json={"username": "agent_baru", "full_name": "Petugas Baru", "role": "agent", "password": "PasswordAman!1"},
    )
    assert created.status_code == 201
    uid = created.json()["id"]

    # Duplikat username ditolak 409
    dup = client.post(
        "/api/users",
        headers=admin_hdr,
        json={"username": "agent_baru", "full_name": "Duplikat", "role": "agent", "password": "PasswordAman!1"},
    )
    assert dup.status_code == 409

    # Admin tidak boleh menonaktifkan dirinya sendiri
    admin_id = client.get("/api/auth/me", headers=admin_hdr).json()["id"]
    assert client.patch(f"/api/users/{admin_id}/status", headers=admin_hdr, json={"is_active": False}).status_code == 409

    # Nonaktifkan user baru -> login harus ditolak 403
    deact = client.patch(f"/api/users/{uid}/status", headers=admin_hdr, json={"is_active": False})
    assert deact.status_code == 200 and deact.json()["is_active"] is False
    blocked = client.post("/api/auth/login", json={"username": "agent_baru", "password": "PasswordAman!1"})
    assert blocked.status_code == 403


# ==================== 4. PREDICTION, BOUNDARIES & VALIDATION ====================
def test_single_prediction_and_total_charges_autofill(client: TestClient):
    hdr = auth_headers(client, "agent", "AgentRetensi!2026")
    risky = client.post("/api/predict", headers=hdr, json=RISKY_CUSTOMER).json()
    loyal = client.post("/api/predict", headers=hdr, json=LOYAL_CUSTOMER).json()
    assert risky["risk_category"] == "Tinggi" and risky["prediction"] == "Yes"
    assert loyal["risk_category"] == "Rendah" and loyal["prediction"] == "No"
    assert len(risky["top_factors"]) == 3 and risky["assessment_id"] is not None

    auto = client.post("/api/predict", headers=hdr, json=BASE_CUSTOMER).json()
    explicit = client.post("/api/predict", headers=hdr, json={**BASE_CUSTOMER, "TotalCharges": 840.0}).json()
    assert auto["churn_probability"] == explicit["churn_probability"]


@pytest.mark.parametrize(
    "bad_payload",
    [
        {**BASE_CUSTOMER, "Contract": "Weekly"},
        {**BASE_CUSTOMER, "tenure": -1},
        {**BASE_CUSTOMER, "tenure": 101},
        {**BASE_CUSTOMER, "MonthlyCharges": -5},
        {**BASE_CUSTOMER, "MonthlyCharges": 501},
        {**BASE_CUSTOMER, "gender": "Unknown"},
        {"MonthlyCharges": 50.0},
        {},
    ],
)
def test_invalid_prediction_payloads_rejected_422(client: TestClient, bad_payload: dict):
    hdr = auth_headers(client, "agent", "AgentRetensi!2026")
    assert client.post("/api/predict", headers=hdr, json=bad_payload).status_code == 422


def test_boundary_values_accepted(client: TestClient):
    hdr = auth_headers(client, "agent", "AgentRetensi!2026")
    assert client.post("/api/predict", headers=hdr, json={"tenure": 0, "MonthlyCharges": 0}).status_code == 200
    assert client.post("/api/predict", headers=hdr, json={"tenure": 100, "MonthlyCharges": 500}).status_code == 200


# ==================== 5. BATCH JSON, CSV IMPORT & EXPORT ====================
def test_batch_json_and_csv_workflow(client: TestClient):
    agent_hdr = auth_headers(client, "agent", "AgentRetensi!2026")
    lead_hdr = auth_headers(client, "lead", "LeadRetensi!2026")

    # JSON Batch sorted desc
    r = client.post("/api/predict/batch", headers=agent_hdr, json=[LOYAL_CUSTOMER, RISKY_CUSTOMER, BASE_CUSTOMER])
    assert r.status_code == 200
    probs = [x["churn_probability"] for x in r.json()]
    assert probs == sorted(probs, reverse=True)
    assert r.json()[0]["index"] == 1

    # Melebihi batas (max_batch_rows=50 pada fixture test)
    assert client.post("/api/predict/batch", headers=agent_hdr, json=[]).status_code == 422
    assert client.post("/api/predict/batch", headers=agent_hdr, json=[BASE_CUSTOMER] * 51).status_code == 422

    # Unduh sample CSV, lalu proses sebagai simulasi (agent) vs simpan direktori (lead)
    sample_csv = client.get("/api/batch/sample.csv", headers=agent_hdr).text
    assert "BATCH-2001" in sample_csv

    sim_csv = client.post(
        "/api/batch/csv", headers=agent_hdr, json={"csv_text": sample_csv, "persist_customers": False}
    )
    assert sim_csv.status_code == 200 and len(sim_csv.json()) == 5

    # Agent dilarang persist_customers=True
    forbidden_csv = client.post(
        "/api/batch/csv", headers=agent_hdr, json={"csv_text": sample_csv, "persist_customers": True}
    )
    assert forbidden_csv.status_code == 403

    # Lead berhasil persist_customers=True
    saved_csv = client.post(
        "/api/batch/csv", headers=lead_hdr, json={"csv_text": sample_csv, "persist_customers": True}
    )
    assert saved_csv.status_code == 200
    found = client.get("/api/customers?q=BATCH-2001", headers=lead_hdr).json()
    assert len(found) == 1 and found[0]["customer_code"] == "BATCH-2001"

    # Ekspor CSV antrean pelanggan
    exported = client.get("/api/customers/export.csv?risk=Tinggi", headers=agent_hdr)
    assert exported.status_code == 200 and "customer_code,full_name" in exported.text


# ==================== 6. RETENTION CASE LIFECYCLE (STATE MACHINE) ====================
def test_retention_case_lifecycle_and_state_rules(client: TestClient):
    agent_hdr = auth_headers(client, "agent", "AgentRetensi!2026")
    lead_hdr = auth_headers(client, "lead", "LeadRetensi!2026")

    # Cari pelanggan seed tanpa kasus aktif
    all_custs = client.get("/api/customers", headers=agent_hdr).json()
    target = next(c for c in all_custs if c["active_case_id"] is None)

    # Buka kasus baru (status awal Open)
    opened = client.post(
        "/api/cases",
        headers=agent_hdr,
        json={"customer_id": target["id"], "note": "Membuka kasus retensi baru untuk pelanggan berisiko."},
    )
    assert opened.status_code == 201
    cid = opened.json()["id"]
    assert opened.json()["status"] == "Open"

    # Duplikasi kasus aktif pada pelanggan yang sama ditolak 409
    dup = client.post(
        "/api/cases",
        headers=agent_hdr,
        json={"customer_id": target["id"], "note": "Percobaan duplikat kasus."},
    )
    assert dup.status_code == 409

    # Lompatan status tidak sah Open -> Retained harus ditolak 409
    bad_jump = client.patch(
        f"/api/cases/{cid}",
        headers=agent_hdr,
        json={"status": "Retained", "note": "Langsung tutup tanpa kontak."},
    )
    assert bad_jump.status_code == 409

    # Transisi sah: Open -> Contacted -> Offer Sent -> Retained
    for next_st in ("Contacted", "Offer Sent", "Retained"):
        step = client.patch(
            f"/api/cases/{cid}",
            headers=agent_hdr,
            json={"status": next_st, "note": f"Progres tindak lanjut menuju {next_st}."},
        )
        assert step.status_code == 200, step.text
        assert step.json()["status"] == next_st

    detail = client.get(f"/api/cases/{cid}", headers=agent_hdr).json()
    assert detail["closed_at"] is not None
    assert len(detail["notes"]) == 4

    # Agent tidak boleh membuka kembali kasus terminal Retained -> Open (409), tetapi Lead boleh (200)
    assert (
        client.patch(f"/api/cases/{cid}", headers=agent_hdr, json={"status": "Open", "note": "Coba buka lagi."}).status_code
        == 409
    )
    reopened = client.patch(
        f"/api/cases/{cid}", headers=lead_hdr, json={"status": "Open", "note": "Dibuka kembali oleh supervisor untuk audit."}
    )
    assert reopened.status_code == 200 and reopened.json()["status"] == "Open"


# ==================== 7. DASHBOARD & MODEL INFO CONSISTENCY ====================
def test_dashboard_summary_and_model_info(client: TestClient):
    hdr = auth_headers(client, "lead", "LeadRetensi!2026")
    summary = client.get("/api/dashboard/summary", headers=hdr).json()
    assert summary["total_customers"] == 30
    assert (
        summary["high_risk_count"] + summary["medium_risk_count"] + summary["low_risk_count"]
        == summary["total_customers"]
    )
    assert summary["mrr_total"] > 0

    info = client.get("/api/model-info", headers=hdr).json()
    assert info["metrics"]["test"]["roc_auc"] > 0.84
    assert info["feature_count"] == 30
