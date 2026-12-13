# UML Class Diagram

Dokumen ini memetakan struktur kelas, kontrak data Pydantic v2, modul layanan bisnis, lapisan repositori data, serta utilitas keamanan dan konfigurasi pada paket `backend/app/` di **RetainOps — Telco Customer Retention & Churn Operations Platform**.

Keterkaitan kebutuhan sistem:
- **Kebutuhan Fungsional**: `FR-01` s.d. `FR-14`
- **Kebutuhan Non-Fungsional**: `NFR-06` (Validasi skema ketat Pydantic v2), `NFR-08` (Pemisahan lapisan kode modular)

---

## 1. Arsitektur Lapisan Modul `backend/app/`

Aplikasi menerapkan pemisahan tanggung jawab (*Separation of Concerns*) ke dalam 8 modul terfokus:

1. **`config.py`** — Konfigurasi immutable (`Settings` frozen dataclass) yang membaca *environment variables* dengan nilai bawaan aman untuk pengembangan lokal.
2. **`db.py`** — Definisi DDL SQLite 3NF (`init_db`) dan manajer konteks transaksi (`get_connection`) dengan `commit`/`rollback` otomatis serta penegakan `PRAGMA foreign_keys = ON`.
3. **`security.py`** — Primitif kriptografi tanpa dependensi berat: hashing password `PBKDF2-HMAC-SHA256` (200.000 iterasi) dan pembuatan/verifikasi token sesi `HMAC-SHA256`.
4. **`model_service.py`** — Pembungkus inferensi PyTorch (`ChurnModel`), klasifikasi ambang risiko (`risk_category`), dan mesin aturan rekomendasi retensi (`recommend_offer`).
5. **`schemas.py` & `CsvBatchRequest` (`main.py`)** — Kontrak validasi input dan serialisasi output berbasis `pydantic.BaseModel` v2.
6. **`repositories.py`** — Operasi akses data SQLite terparameterisasi (query pengguna, upsert pelanggan, simpan penilaian, CTE antrean pelanggan terbaru, pencatatan audit).
7. **`services.py`** — Orkestrasi aturan bisnis: *state machine* siklus kasus retensi (`ALLOWED_TRANSITIONS`, `validate_case_transition`), pemrosesan batch CSV, ekspor CSV, dan perhitungan agregasi KPI dashboard.
8. **`main.py`** — *Application factory* FastAPI (`create_app`), *dependency injection* autentikasi & otorisasi RBAC (`get_current_user`, `require_roles`), deklarasi rute REST API, serta penyajian aset statis Vue.js 3.

---

## 2. Diagram Kelas Utama (Mermaid Class Diagram)

```mermaid
classDiagram
    class Settings {
        <<frozen dataclass>>
        +str app_env
        +str app_title
        +Path database_path
        +Path model_path
        +str secret_key
        +int token_ttl_hours
        +int max_batch_rows
        +list~str~ cors_origins
        +bool auto_seed
    }

    class ChurnModel {
        +list~str~ num_cols
        +list~str~ cat_cols
        +list~float~ mean
        +list~float~ scale
        +dict categories
        +list~str~ feature_names
        +dict metrics
        +dict hyperparameters
        +Linear linear
        +__init__(path) None
        +encode(row) Tensor
        +predict_proba(row) float
        +top_factors(row, n) list~dict~
    }

    class LoginRequest {
        +str username
        +str password
    }

    class UserSummary {
        +int id
        +str username
        +str full_name
        +RoleLiteral role
        +bool is_active
        +str created_at
    }

    class LoginResponse {
        +str access_token
        +str token_type
        +UserSummary user
    }

    class UserCreateRequest {
        +str username
        +str full_name
        +RoleLiteral role
        +str password
    }

    class UserStatusUpdate {
        +bool is_active
    }

    class CustomerInput {
        +str gender
        +YesNo SeniorCitizen
        +YesNo Partner
        +YesNo Dependents
        +int tenure
        +YesNo PhoneService
        +str MultipleLines
        +str InternetService
        +YesNoNoInternet OnlineSecurity
        +YesNoNoInternet OnlineBackup
        +YesNoNoInternet DeviceProtection
        +YesNoNoInternet TechSupport
        +YesNoNoInternet StreamingTV
        +YesNoNoInternet StreamingMovies
        +str Contract
        +YesNo PaperlessBilling
        +str PaymentMethod
        +float MonthlyCharges
        +float TotalCharges
    }

    class CustomerUpsertRequest {
        +str customer_code
        +str full_name
    }

    class CsvBatchRequest {
        +str csv_text
        +bool persist_customers
    }

    class Factor {
        +str feature
        +float contribution
        +str effect
    }

    class PredictionOutput {
        +int assessment_id
        +float churn_probability
        +YesNo prediction
        +RiskLiteral risk_category
        +str recommended_offer
        +list~Factor~ top_factors
    }

    class BatchItem {
        +int index
        +str customer_code
        +str full_name
    }

    class CustomerRecord {
        +int id
        +str customer_code
        +str full_name
        +int tenure
        +str contract
        +str internet_service
        +str payment_method
        +float monthly_charges
        +float total_charges
        +float churn_probability
        +str prediction
        +str risk_category
        +list~Factor~ top_factors
        +int active_case_id
        +str active_case_number
        +str active_case_status
    }

    class CaseCreateRequest {
        +int customer_id
        +int assigned_to
        +PriorityLiteral priority
        +str recommended_offer
        +str note
    }

    class CaseUpdateRequest {
        +CaseStatusLiteral status
        +int assigned_to
        +PriorityLiteral priority
        +str recommended_offer
        +str note
    }

    class CaseNoteOut {
        +int id
        +str author_name
        +str status_from
        +str status_to
        +str note
        +str created_at
    }

    class RetentionCaseOut {
        +int id
        +str case_number
        +int customer_id
        +str customer_code
        +str customer_name
        +float monthly_charges
        +str contract
        +int tenure
        +float churn_probability
        +str risk_category
        +int assigned_to
        +str assignee_name
        +CaseStatusLiteral status
        +PriorityLiteral priority
        +str recommended_offer
        +str outcome_notes
        +str opened_at
        +str updated_at
        +str closed_at
        +list~CaseNoteOut~ notes
    }

    class DashboardSummary {
        +int total_customers
        +int high_risk_count
        +int medium_risk_count
        +int low_risk_count
        +float mrr_total
        +float mrr_high_risk
        +float mrr_medium_risk
        +float mrr_low_risk
        +int open_cases_count
        +int retained_cases_count
        +int churned_cases_count
        +float retention_success_rate
        +dict cases_by_status
        +dict high_risk_by_contract
    }

    class AuditLogOut {
        +int id
        +str actor_username
        +str actor_role
        +str action
        +str entity_type
        +str entity_id
        +dict detail
        +str created_at
    }

    class SecurityModule {
        <<module security.py>>
        +int PBKDF2_ITERATIONS
        +hash_password(password, salt) str
        +verify_password(password, stored_hash) bool
        +create_access_token(user_id, username, role, secret_key, ttl_hours) str
        +decode_access_token(token, secret_key) dict
    }

    class ServicesModule {
        <<module services.py>>
        +dict ALLOWED_TRANSITIONS
        +set TERMINAL_STATUSES
        +validate_case_transition(current_status, next_status, actor_role) None
        +score_feature_row(model, row) dict
        +next_case_number(conn) str
        +create_retention_case(conn, model, actor, customer_id, assigned_to, priority, recommended_offer, note) dict
        +update_retention_case(conn, actor, case_id, status, assigned_to, priority, recommended_offer, note) dict
        +list_cases(conn, status, priority) list~dict~
        +get_case_detail(conn, case_id) dict
        +compute_dashboard_summary(conn) dict
        +process_csv_batch(conn, model, actor, csv_text, persist_customers, max_rows) list~dict~
        +export_customers_csv(conn, risk, contract) str
        +list_audit_logs(conn, limit) list~dict~
    }

    class RepositoriesModule {
        <<module repositories.py>>
        +utc_now() str
        +log_audit(conn, actor_id, action, entity_type, entity_id, detail) None
        +get_user_by_username(conn, username) Row
        +get_user_by_id(conn, user_id) Row
        +list_users(conn) list~Row~
        +upsert_customer(conn, code, full_name, row) int
        +insert_assessment(conn, customer_id, assessed_by, source, probability, prediction, risk, top_factors, snapshot) int
        +customer_row_to_feature_dict(c) dict
        +query_customers_with_latest_score(conn, search, risk, contract) list~dict~
    }

    class FastAPIAppFactory {
        <<module main.py>>
        +create_app(custom_settings) FastAPI
        +get_current_user(authorization) dict
        +require_roles(roles) Callable
    }

    CustomerInput <|-- CustomerUpsertRequest
    PredictionOutput <|-- BatchItem
    LoginResponse *-- UserSummary
    PredictionOutput *-- Factor
    CustomerRecord *-- Factor
    RetentionCaseOut *-- CaseNoteOut

    FastAPIAppFactory ..> Settings : uses
    FastAPIAppFactory ..> ChurnModel : instantiates
    FastAPIAppFactory ..> SecurityModule : delegates auth
    FastAPIAppFactory ..> ServicesModule : invokes business rules
    FastAPIAppFactory ..> RepositoriesModule : queries & audits
    ServicesModule ..> ChurnModel : runs inference
    ServicesModule ..> RepositoriesModule : persists & reads
    ServicesModule ..> CustomerInput : validates CSV rows
```

---

## 3. Spesifikasi Kelas & Modul Inti

### 3.1 Konfigurasi & Infrastruktur (`config.py`, `db.py`, `security.py`)

| Kelas / Modul | Atribut / Fungsi Kunci | Tanggung Jawab Teknis |
| :--- | :--- | :--- |
| `Settings` (`config.py`) | `load_settings()`, `_resolve_path(raw)` | Memuat variabel lingkungan (`APP_ENV`, `APP_TITLE`, `DATABASE_PATH`, `MODEL_PATH`, `SECRET_KEY`, `TOKEN_TTL_HOURS`, `MAX_BATCH_ROWS`, `CORS_ORIGINS`, `AUTO_SEED`) menjadi objek konfigurasi *immutable* (`frozen=True`). Memungkinkan injeksi pengaturan terisolasi pada pengujian `pytest` (`tmp_path`). |
| `db.py` | `DDL`, `init_db(db_path)`, `get_connection(db_path)` | Menginisialisasi ke-6 tabel SQLite beserta constraint `CHECK` dan 5 indeks. Menyediakan *context manager* koneksi dengan `sqlite3.Row`, `PRAGMA foreign_keys = ON`, `conn.commit()` saat sukses, dan `conn.rollback()` saat terjadi pengecualian. |
| `security.py` | `hash_password`, `verify_password`, `create_access_token`, `decode_access_token` | Mengamankan password dengan `hashlib.pbkdf2_hmac("sha256", ...)` sebanyak `200_000` iterasi + salt acak 16-byte (`secrets.token_hex(16)`). Menandatangani dan memvalidasi Bearer token berformat `<base64url_payload>.<base64url_hmac_sha256>` menggunakan perbandingan waktu-konstan `hmac.compare_digest`. |

### 3.2 Mesin Inferensi & Rekomendasi (`model_service.py`)

| Komponen | Metode / Fungsi | Perilaku & Aturan Domain |
| :--- | :--- | :--- |
| `ChurnModel` | `__init__(path)` | Memuat checkpoint `churn_model.pth` ke CPU (`weights_only=True`), membangun `torch.nn.Linear(30, 1)`, memuat `state_dict`, dan mengaktifkan mode evaluasi `self.linear.eval()`. |
| `ChurnModel` | `encode(row)` | Menormalisasi 3 fitur numerik `(val - mean) / scale` dan melakukan *one-hot encoding* (`drop='first'`) atas 16 atribut kategorikal menjadi tensor `(1, 30)` bertipe `float32`. Memicu `ValueError` jika ditemukan kategori asing. |
| `ChurnModel` | `predict_proba(row)` | Menghitung probabilitas churn `float` (`0.0`–`1.0`) melalui `torch.sigmoid(self.linear(self.encode(row)))` di dalam blok `torch.no_grad()`. |
| `ChurnModel` | `top_factors(row, n=3)` | Menghitung vektor kontribusi linear `self.linear.weight[0] * x`, mengurutkan berdasarkan nilai mutlak tertinggi, dan mengembalikan 3 faktor utama beserta arah efek (`"meningkatkan risiko"` bila kontribusi `> 0`, `"menurunkan risiko"` bila `<= 0`). |
| `risk_category(probability)` | Fungsi murni | Memetakan skor ke `"Rendah"` (`< 0.35`), `"Sedang"` (`0.35 <= p < 0.65`), atau `"Tinggi"` (`>= 0.65`). |
| `recommend_offer(row, risk)` | Fungsi aturan bisnis | Jika `risk == "Rendah"`, mengembalikan saran komunikasi berkala tanpa diskon. Untuk risiko `Sedang`/`Tinggi`, menggabungkan maksimal 2 intervensi paling relevan: konversi kontrak 1 tahun diskon 15% (jika `Month-to-month`), bundel Tech Support & Online Security gratis 3 bulan (jika `Fiber optic` tanpa `TechSupport`), insentif kredit USD 10 migrasi Auto-Debit (jika `Electronic check`), atau evaluasi kualitas layanan & kuota. |

### 3.3 Hierarki Skema Validasi Pydantic v2 (`schemas.py` & `main.py`)

- **Pewarisan (`Inheritance`)**:
  - `CustomerUpsertRequest` mewarisi ke-19 atribut fitur dari `CustomerInput` (lengkap dengan batasan `tenure: 0..100`, `MonthlyCharges: 0..500`, `TotalCharges: >= 0 | None`, serta tipe `Literal` ketat untuk setiap atribut kategorikal), lalu menambahkan `customer_code` (`pattern=r"^[A-Z0-9-]+$"`, 3–24 karakter) dan `full_name` (2–80 karakter).
  - `BatchItem` mewarisi seluruh atribut hasil prediksi dari `PredictionOutput` (`assessment_id`, `churn_probability`, `prediction`, `risk_category`, `recommended_offer`, `top_factors`), lalu menambahkan `index`, `customer_code`, dan `full_name` untuk pelacakan urutan baris batch.
- **Komposisi (`Composition`)**:
  - `LoginResponse` membungkus `access_token`, `token_type` (`"bearer"`), dan objek `UserSummary`.
  - `PredictionOutput` dan `CustomerRecord` menyertakan daftar `list[Factor]`.
  - `RetentionCaseOut` menyertakan daftar kronologis `list[CaseNoteOut]`.

### 3.4 Lapisan Layanan Bisnis & Repositori (`services.py`, `repositories.py`)

- **`services.py`** mengenkapsulasi seluruh invariansi bisnis agar lapisan HTTP di `main.py` tetap tipis:
  - `score_feature_row()` mengisi otomatis `TotalCharges = round(tenure * MonthlyCharges, 2)` apabila bernilai `None` (`FR-06`).
  - `validate_case_transition()` menegakkan *state machine* `ALLOWED_TRANSITIONS` serta hak eksklusif `lead`/`admin` untuk membuka kembali kasus terminal ke `Open` (`FR-11`, `FR-12`).
  - `create_retention_case()` menolak pembukaan kasus ganda pada pelanggan yang masih memiliki kasus aktif dengan `HTTPException(409)` (`FR-10`) dan menugaskan kasus otomatis ke `agent` pembuatnya bila `assigned_to` kosong.
  - `update_retention_case()` membatasi `agent` agar hanya dapat memperbarui kasus miliknya sendiri atau yang belum ditugaskan, serta melarang pengalihan kasus ke petugas lain (`HTTPException(403)`).
  - `process_csv_batch()` menormalisasi representasi `SeniorCitizen` (`"0"`/`"1"` &rarr; `"No"`/`"Yes"`) dan `TotalCharges` kosong, memvalidasi tiap baris dengan `CustomerInput`, menyimpan pelanggan secara opsional (`persist_customers=True`), serta mengurutkan hasil dari probabilitas churn tertinggi (`FR-08`).
- **`repositories.py`** mengisolasi seluruh perintah SQL menggunakan *parameterized queries* (`?`) untuk mencegah *SQL Injection* (`NFR-02`) dan menyediakan query gabungan CTE `query_customers_with_latest_score()` untuk menyusun antrean prioritas pelanggan secara efisien.
