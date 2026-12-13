"""Seeder deterministik untuk data demo realistis (pengguna RBAC, pelanggan sintetis, skor model nyata, kasus retensi)."""
import csv
from pathlib import Path

from .config import load_settings
from .db import get_connection, init_db
from .model_service import ChurnModel
from .repositories import insert_assessment, log_audit, upsert_customer, utc_now
from .security import hash_password
from .services import score_feature_row

DEMO_USERS = [
    ("admin", "Raka Pratama (System Admin)", "admin", "AdminRetensi!2026"),
    ("lead", "Nadia Kusuma (Retention Lead)", "lead", "LeadRetensi!2026"),
    ("agent", "Bima Saputra (Retention Specialist)", "agent", "AgentRetensi!2026"),
]

# Profil pelanggan sintetis (data dummy realistis mencakup segmen risiko Tinggi, Sedang, dan Rendah)
SYNTHETIC_CUSTOMERS = [
    ("CUST-1001", "Hendra Wijaya", "Male", "No", "No", "No", 1, "Yes", "No", "Fiber optic", "No", "No", "No", "No", "Yes", "Yes", "Month-to-month", "Yes", "Electronic check", 98.50),
    ("CUST-1002", "Siti Rahmawati", "Female", "Yes", "No", "No", 2, "Yes", "Yes", "Fiber optic", "No", "No", "No", "No", "Yes", "No", "Month-to-month", "Yes", "Electronic check", 89.20),
    ("CUST-1003", "Dimas Kurniawan", "Male", "No", "No", "No", 3, "Yes", "No", "Fiber optic", "No", "No", "No", "No", "No", "Yes", "Month-to-month", "Yes", "Electronic check", 84.75),
    ("CUST-1004", "Ayu Lestari", "Female", "No", "Yes", "No", 2, "Yes", "Yes", "Fiber optic", "No", "Yes", "No", "No", "Yes", "Yes", "Month-to-month", "Yes", "Electronic check", 101.40),
    ("CUST-1005", "Fajar Nugroho", "Male", "Yes", "No", "No", 4, "Yes", "No", "Fiber optic", "No", "No", "No", "No", "No", "No", "Month-to-month", "Yes", "Mailed check", 74.10),
    ("CUST-1006", "Rina Permata", "Female", "No", "No", "No", 5, "Yes", "Yes", "Fiber optic", "No", "No", "Yes", "No", "Yes", "No", "Month-to-month", "Yes", "Electronic check", 91.60),
    ("CUST-1007", "Taufik Hidayat", "Male", "No", "No", "No", 1, "Yes", "No", "DSL", "No", "No", "No", "No", "No", "No", "Month-to-month", "Yes", "Electronic check", 49.85),
    ("CUST-1008", "Maya Sari", "Female", "Yes", "Yes", "No", 6, "Yes", "Yes", "Fiber optic", "No", "No", "No", "No", "Yes", "Yes", "Month-to-month", "Yes", "Electronic check", 96.30),
    ("CUST-1009", "Arif Budiman", "Male", "No", "No", "No", 8, "Yes", "No", "Fiber optic", "No", "Yes", "No", "No", "No", "Yes", "Month-to-month", "Yes", "Bank transfer (automatic)", 85.00),
    ("CUST-1010", "Dewi Anggraini", "Female", "No", "Yes", "No", 11, "Yes", "Yes", "Fiber optic", "Yes", "No", "No", "No", "Yes", "No", "Month-to-month", "Yes", "Electronic check", 88.40),
    ("CUST-1011", "Reza Maulana", "Male", "No", "No", "No", 14, "Yes", "No", "Fiber optic", "No", "No", "Yes", "Yes", "No", "No", "Month-to-month", "Yes", "Credit card (automatic)", 79.90),
    ("CUST-1012", "Larasati Putri", "Female", "No", "Yes", "Yes", 16, "Yes", "No", "DSL", "No", "Yes", "No", "No", "Yes", "No", "Month-to-month", "Yes", "Electronic check", 61.25),
    ("CUST-1013", "Bagus Santoso", "Male", "No", "No", "No", 9, "No", "No phone service", "DSL", "No", "No", "No", "No", "Yes", "Yes", "Month-to-month", "Yes", "Electronic check", 45.30),
    ("CUST-1014", "Kartika Chandra", "Female", "Yes", "No", "No", 7, "Yes", "No", "Fiber optic", "No", "No", "No", "No", "No", "No", "Month-to-month", "Yes", "Electronic check", 71.50),
    ("CUST-1015", "Yusuf Hakim", "Male", "No", "Yes", "No", 19, "Yes", "Yes", "Fiber optic", "Yes", "Yes", "No", "No", "Yes", "Yes", "One year", "Yes", "Electronic check", 104.20),
    ("CUST-1016", "Intan Maharani", "Female", "No", "No", "No", 22, "Yes", "No", "Fiber optic", "No", "Yes", "Yes", "No", "No", "Yes", "One year", "Yes", "Bank transfer (automatic)", 89.75),
    ("CUST-1017", "wahyu Setiawan", "Male", "No", "Yes", "Yes", 25, "Yes", "No", "DSL", "Yes", "No", "No", "Yes", "No", "No", "One year", "No", "Mailed check", 56.40),
    ("CUST-1018", "Novi Handayani", "Female", "No", "Yes", "No", 18, "Yes", "No", "DSL", "No", "Yes", "Yes", "No", "No", "No", "One year", "Yes", "Credit card (automatic)", 55.80),
    ("CUST-1019", "Galih Prakoso", "Male", "No", "No", "No", 12, "Yes", "Yes", "Fiber optic", "Yes", "No", "No", "Yes", "No", "No", "One year", "No", "Bank transfer (automatic)", 84.10),
    ("CUST-1020", "Citra Oktaviani", "Female", "No", "Yes", "Yes", 32, "Yes", "Yes", "Fiber optic", "Yes", "Yes", "Yes", "Yes", "Yes", "No", "One year", "Yes", "Credit card (automatic)", 102.60),
    ("CUST-1021", "Agus Salim", "Male", "No", "Yes", "Yes", 48, "Yes", "Yes", "DSL", "Yes", "Yes", "Yes", "Yes", "No", "No", "Two year", "No", "Bank transfer (automatic)", 69.80),
    ("CUST-1022", "Ratna Ningsih", "Female", "No", "Yes", "Yes", 62, "Yes", "No", "DSL", "Yes", "Yes", "No", "Yes", "No", "No", "Two year", "No", "Credit card (automatic)", 59.50),
    ("CUST-1023", "Bambang Sutrisno", "Male", "Yes", "Yes", "No", 55, "Yes", "Yes", "Fiber optic", "Yes", "Yes", "Yes", "Yes", "Yes", "Yes", "Two year", "No", "Bank transfer (automatic)", 112.40),
    ("CUST-1024", "Fitriani Zahra", "Female", "No", "Yes", "Yes", 70, "Yes", "No", "No", "No internet service", "No internet service", "No internet service", "No internet service", "No internet service", "No internet service", "Two year", "No", "Bank transfer (automatic)", 20.15),
    ("CUST-1025", "Dedi Kurnia", "Male", "No", "Yes", "Yes", 41, "Yes", "No", "No", "No internet service", "No internet service", "No internet service", "No internet service", "No internet service", "No internet service", "Two year", "No", "Credit card (automatic)", 19.90),
    ("CUST-1026", "Melati Puspa", "Female", "No", "Yes", "No", 36, "Yes", "No", "DSL", "Yes", "No", "Yes", "Yes", "No", "No", "Two year", "No", "Bank transfer (automatic)", 60.20),
    ("CUST-1027", "Irfan Syahputra", "Male", "No", "No", "No", 28, "Yes", "No", "No", "No internet service", "No internet service", "No internet service", "No internet service", "No internet service", "No internet service", "One year", "No", "Mailed check", 20.50),
    ("CUST-1028", "Siska Amelia", "Female", "No", "Yes", "Yes", 66, "Yes", "Yes", "DSL", "Yes", "Yes", "Yes", "Yes", "Yes", "Yes", "Two year", "No", "Credit card (automatic)", 88.90),
    ("CUST-1029", "Rizky Ramadhan", "Male", "No", "No", "No", 3, "Yes", "No", "Fiber optic", "No", "No", "No", "No", "Yes", "No", "Month-to-month", "Yes", "Electronic check", 80.15),
    ("CUST-1030", "Anisa Rahma", "Female", "No", "No", "No", 15, "Yes", "No", "DSL", "Yes", "No", "No", "No", "No", "No", "Month-to-month", "Yes", "Mailed check", 50.40),
]


def _tuple_to_dict(t: tuple) -> dict:
    return {
        "gender": t[2],
        "SeniorCitizen": t[3],
        "Partner": t[4],
        "Dependents": t[5],
        "tenure": t[6],
        "PhoneService": t[7],
        "MultipleLines": t[8],
        "InternetService": t[9],
        "OnlineSecurity": t[10],
        "OnlineBackup": t[11],
        "DeviceProtection": t[12],
        "TechSupport": t[13],
        "StreamingTV": t[14],
        "StreamingMovies": t[15],
        "Contract": t[16],
        "PaperlessBilling": t[17],
        "PaymentMethod": t[18],
        "MonthlyCharges": t[19],
        "TotalCharges": round(t[6] * t[19], 2),
    }


def seed_database(db_path: Path, model_path: Path, force_reset: bool = False) -> dict:
    if force_reset and db_path.exists():
        db_path.unlink()
    init_db(db_path)
    model = ChurnModel(model_path)

    with get_connection(db_path) as conn:
        user_count = conn.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()["cnt"]
        if user_count > 0:
            return {"seeded": False, "reason": "already_populated"}

        now = utc_now()
        user_ids: dict[str, int] = {}
        for uname, fname, role, pwd in DEMO_USERS:
            cur = conn.execute(
                "INSERT INTO users (username, full_name, role, password_hash, is_active, created_at) VALUES (?, ?, ?, ?, 1, ?)",
                (uname, fname, role, hash_password(pwd), now),
            )
            user_ids[role] = int(cur.lastrowid)

        cust_records: list[tuple[int, str, dict]] = []
        for item in SYNTHETIC_CUSTOMERS:
            code, fname = item[0], item[1][:1].upper() + item[1][1:]
            feat = _tuple_to_dict(item)
            cid = upsert_customer(conn, code, fname, feat)
            scored = score_feature_row(model, feat)
            aid = insert_assessment(
                conn,
                cid,
                user_ids["admin"],
                "seed",
                scored["churn_probability"],
                scored["prediction"],
                scored["risk_category"],
                scored["top_factors"],
                scored["snapshot"],
            )
            cust_records.append((cid, code, {**scored, "assess_id": aid}))

        # Buat kasus retensi contoh di berbagai tahap siklus hidup (Open, Contacted, Offer Sent, Retained, Churned)
        sample_cases = [
            (0, "Open", "High", user_ids["agent"], ["Kasus otomatis dibuka karena skor risiko sangat tinggi pada bulan pertama."]),
            (1, "Contacted", "High", user_ids["agent"], [
                "Kasus dibuka untuk tindak lanjut prioritas.",
                "Pelanggan dihubungi via telepon; mengeluhkan tarif bulanan Fiber optic.",
            ]),
            (2, "Offer Sent", "High", user_ids["agent"], [
                "Kasus dibuka dari antrean risiko tinggi.",
                "Pelanggan merespons WhatsApp tim retensi.",
                "Dikirim penawaran kontrak 1 tahun diskon 15% + gratis Tech Support 3 bulan.",
            ]),
            (3, "Retained", "High", user_ids["lead"], [
                "Kasus eskalasi tagihan di atas USD 100.",
                "Diskusi penyesuaian paket dengan pelanggan.",
                "Proposal diskon loyalitas 15% dikirimkan.",
                "Pelanggan menyetujui migrasi ke kontrak 1 tahun dan batal berhenti.",
            ]),
            (4, "Churned", "High", user_ids["agent"], [
                "Kasus dibuka untuk pelanggan senior tenure 4 bulan.",
                "Pelanggan dihubungi namun sudah berpindah domisili di luar jangkauan jaringan.",
            ]),
            (5, "Open", "High", None, ["Menunggu penugasan petugas retensi shift pagi."]),
            (7, "Offer Sent", "High", user_ids["lead"], [
                "Evaluasi akun keluarga berbiaya tinggi.",
                "Kontak awal berhasil dilakukan.",
                "Penawaran bundel keamanan & potongan auto-debit dikirim via email.",
            ]),
            (8, "Retained", "Medium", user_ids["agent"], [
                "Tindak lanjut preventif segmen risiko sedang.",
                "Pelanggan dihubungi untuk evaluasi kualitas koneksi.",
                "Pelanggan puas setelah aktivasi bonus Tech Support.",
            ]),
        ]

        seq = 1
        for idx, final_status, prio, assignee, notes in sample_cases:
            cid, code, info = cust_records[idx]
            cnum = f"RET-2026-{seq:04d}"
            seq += 1
            closed = now if final_status in {"Retained", "Churned"} else None
            cur = conn.execute(
                """
                INSERT INTO retention_cases (
                    case_number, customer_id, latest_assessment_id, assigned_to, status,
                    priority, recommended_offer, outcome_notes, opened_at, updated_at, closed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (cnum, cid, info["assess_id"], assignee, final_status, prio, info["recommended_offer"], notes[-1], now, now, closed),
            )
            case_id = int(cur.lastrowid)
            chain = ["Open", "Contacted", "Offer Sent", final_status]
            steps = chain[: len(notes)]
            prev = None
            for st, nt in zip(steps, notes):
                conn.execute(
                    "INSERT INTO case_notes (case_id, author_id, status_from, status_to, note, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (case_id, assignee or user_ids["lead"], prev, st, nt, now),
                )
                prev = st

        log_audit(
            conn,
            user_ids["admin"],
            "SYSTEM_SEEDED",
            "system",
            "init",
            {"users": len(DEMO_USERS), "customers": len(SYNTHETIC_CUSTOMERS), "cases": len(sample_cases)},
        )

    _write_sample_csv(model_path.parent.parent / "sample_data" / "sample_batch_customers.csv")
    return {"seeded": True, "customers": len(SYNTHETIC_CUSTOMERS), "cases": len(sample_cases)}


def _write_sample_csv(csv_path: Path) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    headers = [
        "customer_code", "full_name", "gender", "SeniorCitizen", "Partner", "Dependents",
        "tenure", "PhoneService", "MultipleLines", "InternetService", "OnlineSecurity",
        "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies",
        "Contract", "PaperlessBilling", "PaymentMethod", "MonthlyCharges", "TotalCharges",
    ]
    sample_rows = [
        ["BATCH-2001", "Prasetyo Adi", "Male", "No", "No", "No", 2, "Yes", "No", "Fiber optic", "No", "No", "No", "No", "Yes", "No", "Month-to-month", "Yes", "Electronic check", 82.40, 164.80],
        ["BATCH-2002", "Nadia Putri", "Female", "No", "Yes", "Yes", 52, "Yes", "Yes", "DSL", "Yes", "Yes", "Yes", "Yes", "No", "No", "Two year", "No", "Bank transfer (automatic)", 64.15, 3335.80],
        ["BATCH-2003", "Hadi Kusumo", "Male", "Yes", "No", "No", 5, "Yes", "Yes", "Fiber optic", "No", "No", "No", "No", "Yes", "Yes", "Month-to-month", "Yes", "Electronic check", 95.10, 475.50],
        ["BATCH-2004", "Yuniar Sari", "Female", "No", "Yes", "No", 20, "Yes", "No", "DSL", "Yes", "No", "No", "Yes", "No", "No", "One year", "No", "Credit card (automatic)", 54.90, 1098.00],
        ["BATCH-2005", "Rendy Pratama", "Male", "No", "No", "No", 1, "Yes", "No", "Fiber optic", "No", "No", "No", "No", "No", "No", "Month-to-month", "Yes", "Electronic check", 70.25, 70.25],
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(sample_rows)


if __name__ == "__main__":
    cfg = load_settings()
    res = seed_database(cfg.database_path, cfg.model_path, force_reset=True)
    print("Seed selesai:", res)
