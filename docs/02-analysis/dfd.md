# Data Flow Diagram (DFD Level 0, Level 1, dan Level 2)

Dokumen ini memetakan aliran data di dalam **RetainOps** dari tingkat konteks hingga rincian proses penilaian skor dan manajemen kasus retensi.

---

## 1. DFD Level 0 — Diagram Konteks

```mermaid
flowchart LR
    AGENT["Retention Specialist (agent)"]
    LEAD["Retention Team Lead (lead)"]
    ADMIN["System Administrator (admin)"]
    SYS(("0.0 Sistem RetainOps"))

    AGENT -- "Kredensial, Filter Antrean, Input Simulasi, Pembaruan Kasus" --> SYS
    SYS -- "Token Sesi, Dashboard KPI, Skor & Faktor, Daftar Kasus, CSV Ekspor" --> AGENT

    LEAD -- "Kredensial, Profil Pelanggan, Batch CSV, Penugasan & Reopen Kasus" --> SYS
    SYS -- "Hasil Pemeringkatan Batch, Dashboard MRR, Log Audit Operasional" --> LEAD

    ADMIN -- "Kredensial, Data Akun Staf, Perubahan Status Pengguna" --> SYS
    SYS -- "Daftar Staf, Log Audit Lengkap, Status Kesehatan Layanan" --> ADMIN
```

---

## 2. DFD Level 1 — Dekomposisi Proses Utama

Penyimpanan data (`Data Store`) yang digunakan sesuai skema aktual SQLite dan berkas artefak model:
- `D1: users`
- `D2: customers`
- `D3: churn_assessments`
- `D4: retention_cases`
- `D5: case_notes`
- `D6: audit_logs`
- `M1: churn_model.pth`

```mermaid
flowchart TB
    EXT_U["Pengguna (agent / lead / admin)"]

    P1(("1.0 Autentikasi & Otorisasi RBAC"))
    P2(("2.0 Manajemen Direktori & Impor CSV"))
    P3(("3.0 Inferensi Risiko Churn & Rekomendasi"))
    P4(("4.0 Manajemen Siklus Kasus Retensi"))
    P5(("5.0 Agregasi Dashboard KPI & Ekspor"))
    P6(("6.0 Pencatatan Audit & Manajemen Akun"))

    D1[("D1: users")]
    D2[("D2: customers")]
    D3[("D3: churn_assessments")]
    D4[("D4: retention_cases")]
    D5[("D5: case_notes")]
    D6[("D6: audit_logs")]
    M1[["M1: churn_model.pth"]]

    EXT_U -- "Username, Password, Bearer Token" --> P1
    P1 <--> D1
    P1 -- "Log Login/Gagal" --> D6
    P1 -- "Konteks Peran Valid" --> P2
    P1 -- "Konteks Peran Valid" --> P3
    P1 -- "Konteks Peran Valid" --> P4
    P1 -- "Konteks Peran Valid" --> P5
    P1 -- "Konteks Peran Valid" --> P6

    EXT_U -- "Form Pelanggan / Batch CSV" --> P2
    P2 -- "Upsert Profil" --> D2
    P2 -- "Atribut 19 Fitur" --> P3

    EXT_U -- "Input Simulasi / Batch JSON" --> P3
    M1 -- "Bobot, Scaler, Kategori OHE" --> P3
    P3 -- "Simpan Skor & Faktor" --> D3
    P3 -- "Probabilitas, Risiko, Penawaran" --> EXT_U

    EXT_U -- "Buka / Perbarui Kasus & Catatan" --> P4
    D2 -- "Data Pelanggan" --> P4
    D3 -- "Skor Terakhir" --> P4
    P4 <--> D4
    P4 -- "Tambah Riwayat" --> D5
    P4 -- "Log Perubahan Kasus" --> D6

    D2 -- "Profil & MRR" --> P5
    D3 -- "Skor Terbaru" --> P5
    D4 -- "Status Kasus" --> P5
    P5 -- "KPI Dashboard & Ekspor CSV" --> EXT_U

    EXT_U -- "Kelola Staf / Baca Audit" --> P6
    P6 <--> D1
    P6 <--> D6
```

---

## 3. DFD Level 2 — Dekomposisi Proses 3.0 (Inferensi Risiko Churn)

```mermaid
flowchart LR
    IN["Payload 19 Atribut Pelanggan"] --> P31(("3.1 Validasi Skema Pydantic & Autofill TotalCharges"))
    P31 -- "Input Valid" --> P32(("3.2 StandardScaler & OneHotEncoding Manual"))
    M1[["M1: churn_model.pth"]] -- "Mean, Scale, Daftar Kategori" --> P32
    P32 -- "Tensor 30 Fitur" --> P33(("3.3 Inferensi Linear + Sigmoid & Kontribusi Fitur"))
    M1 -- "state_dict (Weight & Bias)" --> P33
    P33 -- "Probabilitas & Top 3 Faktor" --> P34(("3.4 Klasifikasi Risiko & Aturan Penawaran Retensi"))
    P34 -- "Simpan Asesmen" --> D3[("D3: churn_assessments")]
    P34 -- "Catat Audit" --> D6[("D6: audit_logs")]
    P34 -- "Response JSON / Urutan Batch" --> OUT["Antarmuka / Klien API"]
```

---

## 4. Kamus Arus Data Ringkas

| Nama Arus Data | Sumber | Tujuan | Struktur Ringkas |
| :--- | :--- | :--- | :--- |
| `Kredensial Masuk` | Pengguna | `1.0 Autentikasi` | `username`, `password` |
| `Token Sesi` | `1.0 Autentikasi` | Pengguna | `access_token` (HMAC-SHA256), `token_type`, `user` |
| `Atribut 19 Fitur` | Pengguna / `2.0` | `3.0 Inferensi` | Demografi (4), Layanan (9), Akun & Tagihan (6) |
| `Hasil Evaluasi Risiko` | `3.0 Inferensi` | `D3` & Pengguna | `assessment_id`, `churn_probability`, `prediction`, `risk_category`, `recommended_offer`, `top_factors[3]` |
| `Pembaruan Kasus` | Pengguna | `4.0 Kasus Retensi` | `status`, `priority`, `assigned_to`, `recommended_offer`, `note` |
| `Ringkasan KPI` | `5.0 Dashboard` | Pengguna | `total_customers`, `high/medium/low_risk_count`, `mrr_*`, `retention_success_rate`, `cases_by_status` |
