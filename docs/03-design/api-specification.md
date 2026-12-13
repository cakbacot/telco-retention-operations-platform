# Spesifikasi REST API RetainOps

Dokumen ini merupakan kontrak resmi seluruh endpoint REST API pada `backend/app/main.py` (FastAPI `2.0.0`). Spesifikasi interaktif OpenAPI/Swagger juga tersedia langsung pada `/docs` saat server berjalan.

- **Base URL (Lokal):** `http://127.0.0.1:8000`
- **Format Pertukaran Data:** `application/json` (dan `text/csv` untuk unduh/ekspor)
- **Skema Autentikasi:** `Authorization: Bearer <access_token>` (token HMAC-SHA256 dari `POST /api/auth/login`)

---

## 1. Matriks Endpoint & Otorisasi Peran (RBAC)

| Method | Endpoint | Publik | `agent` | `lead` | `admin` | Deskripsi |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `GET` | `/api/health` | Ya | Ya | Ya | Ya | Status kesehatan server, model `.pth`, dan koneksi SQLite |
| `POST` | `/api/auth/login` | Ya | Ya | Ya | Ya | Autentikasi kredensial dan penerbitan Bearer token |
| `GET` | `/api/auth/me` | Tidak | Ya | Ya | Ya | Profil pengguna sesi aktif |
| `GET` | `/api/model-info` | Tidak | Ya | Ya | Ya | Metrik evaluasi, hyperparameter, dan ambang risiko model |
| `GET` | `/api/dashboard/summary` | Tidak | Ya | Ya | Ya | Agregasi KPI pelanggan, eksposur MRR, dan status kasus |
| `POST` | `/api/predict` | Tidak | Ya | Ya | Ya | Simulasi skor churn pelanggan tunggal |
| `POST` | `/api/predict/batch` | Tidak | Ya | Ya | Ya | Evaluasi batch JSON (1–500 item), terurut risiko tertinggi |
| `POST` | `/api/batch/csv` | Tidak | Simulasi* | Ya | Ya | Evaluasi batch CSV (*`persist_customers=true` khusus `lead`/`admin`) |
| `GET` | `/api/batch/sample.csv` | Tidak | Ya | Ya | Ya | Unduh template contoh CSV 5 baris |
| `GET` | `/api/customers` | Tidak | Ya | Ya | Ya | Antrean pelanggan terurut skor churn (mendukung `q`, `risk`, `contract`) |
| `GET` | `/api/customers/export.csv` | Tidak | Ya | Ya | Ya | Ekspor antrean pelanggan terfilter ke berkas CSV |
| `POST` | `/api/customers` | Tidak | Tidak (403) | Ya | Ya | Registrasi / pembaruan pelanggan + skor otomatis |
| `POST` | `/api/customers/{id}/assess` | Tidak | Ya | Ya | Ya | Hitung ulang skor churn untuk pelanggan tertentu |
| `GET` | `/api/cases` | Tidak | Ya | Ya | Ya | Daftar kasus retensi (mendukung filter `status`, `priority`) |
| `GET` | `/api/cases/{id}` | Tidak | Ya | Ya | Ya | Detail kasus beserta linimasa `notes` |
| `POST` | `/api/cases` | Tidak | Ya* | Ya | Ya | Buka kasus retensi baru (*`agent` hanya dapat menugaskan ke diri sendiri) |
| `PATCH` | `/api/cases/{id}` | Tidak | Milik/Kosong* | Ya | Ya | Perbarui status/penawaran/catatan (*`reopen` terminal & alih petugas khusus `lead`/`admin`) |
| `GET` | `/api/users/assignees` | Tidak | Ya | Ya | Ya | Daftar petugas aktif untuk dropdown penugasan |
| `GET` | `/api/audit-logs` | Tidak | Tidak (403) | Ya | Ya | Jejak audit aktivitas operasional (`limit` 1–300) |
| `GET` | `/api/users` | Tidak | Tidak (403) | Tidak (403) | Ya | Daftar seluruh akun staf |
| `POST` | `/api/users` | Tidak | Tidak (403) | Tidak (403) | Ya | Tambah akun staf baru |
| `PATCH` | `/api/users/{id}/status` | Tidak | Tidak (403) | Tidak (403) | Ya | Aktifkan / nonaktifkan akun staf (tidak bisa diri sendiri) |

---

## 2. Contoh Kontrak Endpoint Inti

### 2.1 `POST /api/auth/login`
**Request (`200 OK`):**
```json
{
  "username": "lead",
  "password": "LeadRetensi!2026"
}
```
**Response (`200 OK`):**
```json
{
  "access_token": "eyJzdWIiOjIsInVzciI6ImxlYWQiLCJyb2xlIjoibGVhZCIsImV4cCI6MTc5NzAwMDAwMH0.signature",
  "token_type": "bearer",
  "user": {
    "id": 2,
    "username": "lead",
    "full_name": "Nadia Kusuma (Retention Lead)",
    "role": "lead",
    "is_active": true,
    "created_at": "2026-12-11T14:46:40Z"
  }
}
```

### 2.2 `POST /api/predict`
**Request:**
```json
{
  "tenure": 2,
  "MonthlyCharges": 85.5,
  "InternetService": "Fiber optic",
  "Contract": "Month-to-month",
  "PaymentMethod": "Electronic check"
}
```
*(Field lain opsional dengan nilai default skema `CustomerInput`; bila `TotalCharges` tidak dikirim, sistem menghitung `tenure * MonthlyCharges`.)*

**Response (`200 OK`):**
```json
{
  "assessment_id": 31,
  "churn_probability": 0.8162,
  "prediction": "Yes",
  "risk_category": "Tinggi",
  "recommended_offer": "Konversi ke kontrak 1 tahun dengan diskon tagihan 15% + Bundel Tech Support & Online Security gratis 3 bulan",
  "top_factors": [
    {"feature": "tenure", "contribution": 1.437, "effect": "meningkatkan risiko"},
    {"feature": "InternetService_Fiber optic", "contribution": 1.25, "effect": "meningkatkan risiko"},
    {"feature": "TotalCharges", "contribution": -0.451, "effect": "menurunkan risiko"}
  ]
}
```

### 2.3 `POST /api/batch/csv`
**Request:**
```json
{
  "csv_text": "customer_code,full_name,gender,SeniorCitizen,Partner,Dependents,tenure,PhoneService,MultipleLines,InternetService,OnlineSecurity,OnlineBackup,DeviceProtection,TechSupport,StreamingTV,StreamingMovies,Contract,PaperlessBilling,PaymentMethod,MonthlyCharges,TotalCharges\nBATCH-2001,Prasetyo Adi,Male,No,No,No,2,Yes,No,Fiber optic,No,No,No,No,Yes,No,Month-to-month,Yes,Electronic check,82.40,164.80",
  "persist_customers": true
}
```
**Response (`200 OK`):** Array `BatchItem[]` terurut menurun menurut `churn_probability`.

### 2.4 `PATCH /api/cases/{case_id}`
**Request:**
```json
{
  "status": "Contacted",
  "priority": "High",
  "recommended_offer": "Konversi ke kontrak 1 tahun dengan diskon tagihan 15%",
  "note": "Pelanggan dihubungi melalui telepon untuk penjadwalan evaluasi paket."
}
```
**Response (`200 OK`):** Objek `RetentionCaseOut` lengkap dengan array `notes` yang telah bertambah 1 entri.

---

## 3. Konvensi Kode Status & Format Galat

Seluruh respons galat menggunakan struktur standar FastAPI `{"detail": "..."}`:

| Kode HTTP | Arti | Contoh Penyebab di RetainOps |
| :---: | :--- | :--- |
| `200` | OK | Permintaan baca/prediksi/pembaruan berhasil |
| `201` | Created | Pelanggan, kasus retensi, atau pengguna baru berhasil dibuat |
| `401` | Unauthorized | Header Bearer token kosong, rusak, kedaluwarsa, atau login salah |
| `403` | Forbidden | Peran tidak memiliki hak akses (mis. `agent` memanggil `/api/users` atau `persist_customers=true`), atau akun nonaktif |
| `404` | Not Found | ID pelanggan, kasus retensi, atau pengguna tidak ditemukan |
| `409` | Conflict | Duplikasi kasus aktif, transisi status melanggar *state machine* (`Open` -> `Retained`), duplikasi username, atau admin menonaktifkan diri sendiri |
| `422` | Unprocessable Entity | Validasi Pydantic gagal (`tenure` di luar 0–100, nilai kategori tidak valid, baris CSV kosong/rusak, atau melebihi `MAX_BATCH_ROWS`) |
