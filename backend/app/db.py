"""Manajemen koneksi dan skema database SQLite (3NF, foreign keys aktif)."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

DDL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'lead', 'agent')),
    password_hash TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_code TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    gender TEXT NOT NULL CHECK (gender IN ('Female', 'Male')),
    senior_citizen TEXT NOT NULL CHECK (senior_citizen IN ('Yes', 'No')),
    partner TEXT NOT NULL CHECK (partner IN ('Yes', 'No')),
    dependents TEXT NOT NULL CHECK (dependents IN ('Yes', 'No')),
    tenure INTEGER NOT NULL CHECK (tenure >= 0 AND tenure <= 100),
    phone_service TEXT NOT NULL CHECK (phone_service IN ('Yes', 'No')),
    multiple_lines TEXT NOT NULL CHECK (multiple_lines IN ('Yes', 'No', 'No phone service')),
    internet_service TEXT NOT NULL CHECK (internet_service IN ('DSL', 'Fiber optic', 'No')),
    online_security TEXT NOT NULL CHECK (online_security IN ('Yes', 'No', 'No internet service')),
    online_backup TEXT NOT NULL CHECK (online_backup IN ('Yes', 'No', 'No internet service')),
    device_protection TEXT NOT NULL CHECK (device_protection IN ('Yes', 'No', 'No internet service')),
    tech_support TEXT NOT NULL CHECK (tech_support IN ('Yes', 'No', 'No internet service')),
    streaming_tv TEXT NOT NULL CHECK (streaming_tv IN ('Yes', 'No', 'No internet service')),
    streaming_movies TEXT NOT NULL CHECK (streaming_movies IN ('Yes', 'No', 'No internet service')),
    contract TEXT NOT NULL CHECK (contract IN ('Month-to-month', 'One year', 'Two year')),
    paperless_billing TEXT NOT NULL CHECK (paperless_billing IN ('Yes', 'No')),
    payment_method TEXT NOT NULL CHECK (payment_method IN (
        'Electronic check', 'Mailed check', 'Bank transfer (automatic)', 'Credit card (automatic)'
    )),
    monthly_charges REAL NOT NULL CHECK (monthly_charges >= 0 AND monthly_charges <= 500),
    total_charges REAL NOT NULL CHECK (total_charges >= 0),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS churn_assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER REFERENCES customers(id) ON DELETE SET NULL,
    assessed_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    source TEXT NOT NULL CHECK (source IN ('manual', 'customer_eval', 'batch_json', 'batch_csv', 'seed')),
    churn_probability REAL NOT NULL CHECK (churn_probability >= 0 AND churn_probability <= 1),
    prediction TEXT NOT NULL CHECK (prediction IN ('Yes', 'No')),
    risk_category TEXT NOT NULL CHECK (risk_category IN ('Rendah', 'Sedang', 'Tinggi')),
    top_factors_json TEXT NOT NULL,
    input_snapshot_json TEXT NOT NULL,
    assessed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS retention_cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_number TEXT NOT NULL UNIQUE,
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    latest_assessment_id INTEGER REFERENCES churn_assessments(id) ON DELETE SET NULL,
    assigned_to INTEGER REFERENCES users(id) ON DELETE SET NULL,
    status TEXT NOT NULL CHECK (status IN ('Open', 'Contacted', 'Offer Sent', 'Retained', 'Churned')),
    priority TEXT NOT NULL CHECK (priority IN ('Low', 'Medium', 'High')),
    recommended_offer TEXT NOT NULL,
    outcome_notes TEXT NOT NULL DEFAULT '',
    opened_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    closed_at TEXT
);

CREATE TABLE IF NOT EXISTS case_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER NOT NULL REFERENCES retention_cases(id) ON DELETE CASCADE,
    author_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    status_from TEXT,
    status_to TEXT,
    note TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT,
    detail_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_assessments_customer ON churn_assessments(customer_id, id DESC);
CREATE INDEX IF NOT EXISTS idx_assessments_risk ON churn_assessments(risk_category, churn_probability DESC);
CREATE INDEX IF NOT EXISTS idx_cases_status ON retention_cases(status, priority);
CREATE INDEX IF NOT EXISTS idx_cases_customer ON retention_cases(customer_id);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_logs(id DESC);
"""


def init_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.executescript(DDL)


@contextmanager
def get_connection(db_path: Path) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
