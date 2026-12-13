# UML Sequence Diagram

Dokumen ini menyajikan **4 Sequence Diagram utama** yang memodelkan interaksi antar-komponen waktu-nyata pada **RetainOps — Telco Customer Retention & Churn Operations Platform**, selaras dengan implementasi `frontend/app.js` dan `backend/app/`.

Keterkaitan kebutuhan sistem:
- **Kebutuhan Fungsional**: `FR-01`, `FR-02`, `FR-08`, `FR-10`, `FR-11`, `FR-12`, `FR-13`
- **Kebutuhan Non-Fungsional**: `NFR-02`, `NFR-03`, `NFR-06`, `NFR-07`

---

## 1. Autentikasi Login & Verifikasi RBAC (`FR-01`, `FR-02`)

Diagram berikut memodelkan proses autentikasi kredensial pengguna di `/api/auth/login`, penyimpanan token sesi di `localStorage` browser (`retainops_access_token`), serta verifikasi tanda tangan `HMAC-SHA256`, status aktif pengguna, dan izin peran RBAC pada permintaan API terproteksi berikutnya.

```mermaid
sequenceDiagram
    autonumber
    actor User as "Pengguna (Agent/Lead/Admin)"
    participant SPA as "Vue 3 SPA (app.js)"
    participant API as "FastAPI (main.py)"
    participant Sec as "Security (security.py)"
    participant Repo as "Repositories (repositories.py)"
    participant DB as "SQLite (retainops.db)"

    User->>SPA: Isi username & password, klik Masuk
    SPA->>API: POST /api/auth/login {username, password}
    API->>Repo: get_user_by_username(conn, username)
    Repo->>DB: SELECT * FROM users WHERE username = ?
    DB-->>Repo: sqlite3.Row | None
    Repo-->>API: row

    alt Username tidak ditemukan atau password salah
        API->>Sec: verify_password(password, password_hash)
        Sec-->>API: False
        API->>Repo: log_audit(conn, id, "AUTH_FAILED", "user", username)
        Repo->>DB: INSERT INTO audit_logs (...)
        API-->>SPA: HTTP 401 Unauthorized ("Username atau password tidak sesuai.")
        SPA-->>User: Tampilkan banner galat autentikasi
    else Password cocok tetapi akun nonaktif (is_active == 0)
        API->>Sec: verify_password(password, password_hash)
        Sec-->>API: True
        API->>Repo: log_audit(conn, id, "AUTH_BLOCKED_INACTIVE", "user", username)
        Repo->>DB: INSERT INTO audit_logs (...)
        API-->>SPA: HTTP 403 Forbidden ("Akun telah dinonaktifkan oleh administrator.")
        SPA-->>User: Tampilkan pesan akun dinonaktifkan
    else Kredensial valid dan akun aktif
        API->>Sec: verify_password(password, password_hash)
        Sec-->>API: True
        API->>Sec: create_access_token(id, username, role, secret_key, ttl_hours=12)
        Sec-->>API: token "<payload_b64>.<hmac_sha256_b64>"
        API->>Repo: log_audit(conn, id, "AUTH_LOGIN", "user", username, {role})
        Repo->>DB: INSERT INTO audit_logs (...)
        API-->>SPA: HTTP 200 OK {access_token, token_type: "bearer", user}
        SPA->>SPA: Simpan token ke localStorage & muat ruang kerja
    end

    Note over SPA,DB: Verifikasi Token & Otorisasi Peran pada Endpoint Terproteksi
    SPA->>API: Permintaan API + Header "Authorization: Bearer <token>"
    API->>Sec: decode_access_token(token, secret_key)
    Sec-->>API: payload {sub, usr, role, exp} | None
    alt Token rusak, kedaluwarsa, atau user dinonaktifkan setelah login
        API-->>SPA: HTTP 401 Unauthorized
        SPA->>SPA: logout() & hapus token dari localStorage
    else Token valid, pemeriksaan require_roles(*roles)
        API->>Repo: get_user_by_id(conn, payload["sub"])
        Repo->>DB: SELECT * FROM users WHERE id = ?
        DB-->>API: row (is_active == 1)
        alt role pengguna tidak termasuk dalam roles yang diizinkan
            API-->>SPA: HTTP 403 Forbidden ("Akses ditolak. Peran tidak memiliki izin...")
        else role diizinkan
            API-->>SPA: HTTP 200 / 201 Response Payload
        end
    end
```

---

## 2. Evaluasi & Impor Batch CSV (`FR-08`, `FR-13`)

Diagram berikut menggambarkan alur pemrosesan skor churn massal melalui `POST /api/batch/csv`, termasuk pemeriksaan izin `persist_customers=true` yang dibatasi untuk peran `lead` dan `admin`, normalisasi dan validasi Pydantic per baris, eksekusi inferensi PyTorch dalam satu transaksi SQLite atomik, serta pengurutan hasil dari risiko tertinggi.

```mermaid
sequenceDiagram
    autonumber
    actor User as "Pengguna (Agent / Lead / Admin)"
    participant SPA as "Vue 3 SPA (Tab 05 Batch CSV)"
    participant API as "FastAPI (main.py)"
    participant Svc as "Services (process_csv_batch)"
    participant Model as "ChurnModel (model_service.py)"
    participant Repo as "Repositories (repositories.py)"
    participant DB as "SQLite (retainops.db)"

    User->>SPA: Pilih file CSV & centang opsi persist_customers (opsional)
    SPA->>SPA: FileReader.readAsText(file)
    SPA->>API: POST /api/batch/csv {csv_text, persist_customers}

    API->>API: get_current_user(Authorization)
    alt persist_customers == true DAN user.role == "agent"
        API-->>SPA: HTTP 403 Forbidden ("Hanya Retention Lead atau Admin yang dapat menyimpan...")
        SPA-->>User: Tampilkan banner penolakan izin RBAC
    else Izin peran terpenuhi
        API->>Svc: process_csv_batch(conn, model, user, csv_text, persist_customers, max_rows)
        Svc->>Svc: csv.DictReader(StringIO(csv_text))
        alt Header kosong atau jumlah baris di luar 1..max_rows (500)
            Svc-->>API: HTTPException 422 Unprocessable Entity
            API-->>SPA: HTTP 422 Detail kesalahan baris/header
        else Ukuran CSV valid
            loop Untuk setiap baris idx, raw di dalam CSV
                Svc->>Svc: Bersihkan spasi, konversi SeniorCitizen 0/1 -> No/Yes, TotalCharges kosong -> None
                Svc->>Svc: Validasi skema CustomerInput(**cleaned)
                alt Atribut baris melanggar skema CustomerInput
                    Svc-->>API: HTTPException 422 ("Baris CSV ke-N tidak valid")
                    Note over API,DB: Context manager get_connection melakukan ROLLBACK seluruh transaksi
                    API-->>SPA: HTTP 422 Unprocessable Entity
                else Baris valid
                    Svc->>Svc: score_feature_row(model, feat)
                    Svc->>Model: predict_proba(data) & top_factors(data)
                    Model-->>Svc: probabilitas, 3 faktor utama, kategori risiko & rekomendasi
                    opt persist_customers == true (Lead / Admin)
                        Svc->>Repo: upsert_customer(conn, code, name, snapshot)
                        Repo->>DB: SELECT / INSERT atau UPDATE customers
                        DB-->>Repo: customer_id
                    end
                    Svc->>Repo: insert_assessment(conn, cust_id, user.id, "batch_csv", ...)
                    Repo->>DB: INSERT INTO churn_assessments (...)
                    DB-->>Repo: assessment_id
                end
            end
            Svc->>Repo: log_audit(conn, user.id, "BATCH_CSV_SCORED", "churn_assessment", None, {rows, persisted})
            Repo->>DB: INSERT INTO audit_logs (...)
            Svc->>Svc: Urutkan hasil berdasarkan churn_probability DESC
            Note over API,DB: Context manager melakukan COMMIT transaksi
            Svc-->>API: list[dict] terurut risiko tertinggi
            API-->>SPA: HTTP 200 OK list[BatchItem]
            SPA-->>User: Tampilkan tabel peringkat risiko hasil batch
        end
    end
```

---

## 3. Pembukaan & Transisi Status Kasus Retensi (`FR-10`, `FR-11`, `FR-12`)

Diagram berikut memodelkan siklus pembukaan kasus retensi baru (`POST /api/cases`) dengan pencegahan duplikasi kasus aktif (`HTTP 409`), dilanjutkan dengan pembaruan status tindak lanjut (`PATCH /api/cases/{case_id}`) yang divalidasi terhadap aturan *state machine* `ALLOWED_TRANSITIONS`.

```mermaid
sequenceDiagram
    autonumber
    actor Staff as "Petugas Retensi (Agent / Lead)"
    participant SPA as "Vue 3 SPA (Tab 02 & 03)"
    participant API as "FastAPI (main.py)"
    participant Svc as "Services (services.py)"
    participant Repo as "Repositories (repositories.py)"
    participant DB as "SQLite (retainops.db)"

    Staff->>SPA: Klik "Buka Kasus" pada baris pelanggan berisiko
    SPA->>API: POST /api/cases {customer_id, note}
    API->>Svc: create_retention_case(conn, model, user, customer_id, ...)
    Svc->>DB: SELECT * FROM customers WHERE id = ?
    Svc->>DB: SELECT case_number, status FROM retention_cases WHERE customer_id = ? AND status NOT IN ('Retained','Churned')

    alt Pelanggan sudah memiliki kasus aktif (Open / Contacted / Offer Sent)
        Svc-->>API: HTTPException 409 Conflict ("Pelanggan sudah memiliki kasus aktif...")
        API-->>SPA: HTTP 409 Conflict
        SPA-->>Staff: Tampilkan banner konflik kasus aktif
    else Belum ada kasus aktif
        Svc->>DB: Ambil churn_assessments terakhir (atau hitung skor baru jika belum ada)
        Svc->>Svc: Hitung nomor tiket RET-2026-XXXX, prioritas & penugasan otomatis
        Svc->>DB: INSERT INTO retention_cases (..., status='Open')
        Svc->>DB: INSERT INTO case_notes (case_id, author_id, NULL, 'Open', note)
        Svc->>Repo: log_audit(conn, user.id, "CASE_CREATED", "retention_case", case_number)
        Repo->>DB: INSERT INTO audit_logs (...)
        Svc-->>API: Detail kasus lengkap beserta riwayat notes
        API-->>SPA: HTTP 201 Created RetentionCaseOut
        SPA-->>Staff: Alihkan ke Tab 03 & pilih kasus baru
    end

    Note over Staff,DB: Pembaruan Status Kasus Retensi & Validasi State Machine
    Staff->>SPA: Pilih status tujuan & isi catatan tindak lanjut
    SPA->>API: PATCH /api/cases/{case_id} {status, priority, recommended_offer, note}
    API->>Svc: update_retention_case(conn, user, case_id, ...)
    Svc->>DB: SELECT * FROM retention_cases WHERE id = ?

    alt user.role == "agent" DAN kasus ditugaskan ke petugas lain
        Svc-->>API: HTTPException 403 Forbidden
        API-->>SPA: HTTP 403 Forbidden
    else Lompatan status melanggar ALLOWED_TRANSITIONS (mis. Open -> Retained, atau Agent mencoba Retained -> Open)
        Svc->>Svc: validate_case_transition(old_status, new_status, user.role)
        Svc-->>API: HTTPException 409 Conflict ("Transisi status tidak diizinkan...")
        API-->>SPA: HTTP 409 Conflict
        SPA-->>Staff: Tampilkan pesan pelanggaran transisi status
    else Transisi sah (atau Reopen ke Open oleh Lead/Admin)
        Svc->>Svc: validate_case_transition() lulus; tetapkan closed_at jika terminal
        Svc->>DB: UPDATE retention_cases SET status=?, updated_at=?, closed_at=? WHERE id=?
        Svc->>DB: INSERT INTO case_notes (case_id, author_id, old_status, new_status, note)
        Svc->>Repo: log_audit(conn, user.id, "CASE_UPDATED", "retention_case", case_number)
        Repo->>DB: INSERT INTO audit_logs (...)
        Svc-->>API: RetentionCaseOut terbaru
        API-->>SPA: HTTP 200 OK RetentionCaseOut
        SPA-->>Staff: Perbarui tampilan detail kasus, timeline interaksi & KPI dashboard
    end
```

---

## 4. Startup Aplikasi: Pemuatan Model `.pth`, Inisialisasi DB & Auto-Seed (`NFR-04`, `NFR-07`)

Diagram berikut menjelaskan urutan inisialisasi aplikasi saat server Uvicorn menjalankan `create_app()` di `backend/app/main.py` beserta konteks `lifespan` FastAPI.

```mermaid
sequenceDiagram
    autonumber
    participant Proc as "Uvicorn / Pytest Runner"
    participant Main as "create_app() (main.py)"
    participant Cfg as "Config (config.py)"
    participant Model as "ChurnModel (model_service.py)"
    participant DBMod as "Database (db.py)"
    participant Seed as "Seeder (seed.py)"
    participant FS as "Filesystem (.pth, .db, .csv)"

    Proc->>Main: Panggil create_app(custom_settings=None)
    Main->>Cfg: load_settings() (jika custom_settings kosong)
    Cfg-->>Main: Settings (database_path, model_path, auto_seed, ...)

    Main->>Model: ChurnModel(cfg.model_path)
    Model->>FS: torch.load("churn_model.pth", map_location="cpu", weights_only=True)
    FS-->>Model: Dictionary checkpoint (state_dict, scaler, categories, metrics)
    Model->>Model: Inisialisasi nn.Linear(30, 1), load_state_dict() & linear.eval()
    Model-->>Main: Instance model siap melayani inferensi di memori

    Main->>Main: Daftarkan CORSMiddleware, seluruh route /api/*, dan mount /static
    Main-->>Proc: Instance FastAPI application

    Proc->>Main: Masuk konteks lifespan(application) saat startup
    Main->>DBMod: init_db(cfg.database_path)
    DBMod->>FS: Buat direktori data/ bila belum ada & eksekusi DDL 6 tabel + 5 indeks
    FS-->>DBMod: Skema retainops.db siap

    opt cfg.auto_seed == True
        Main->>Seed: seed_database(cfg.database_path, cfg.model_path, force_reset=False)
        Seed->>FS: SELECT COUNT(*) FROM users
        alt Tabel users sudah berisi data (user_count > 0)
            Seed-->>Main: {"seeded": False, "reason": "already_populated"}
        else Basis data masih kosong (instalasi pertama / container baru)
            Seed->>FS: INSERT 3 akun RBAC (admin, lead, agent) dengan hash PBKDF2
            Seed->>Model: Hitung skor nyata untuk 30 pelanggan sintetis (CUST-1001..CUST-1030)
            Seed->>FS: INSERT 30 customers & 30 churn_assessments (source='seed')
            Seed->>FS: INSERT 8 retention_cases (RET-2026-0001..0008) beserta case_notes
            Seed->>FS: INSERT audit_logs ("SYSTEM_SEEDED")
            Seed->>FS: Tulis sample_data/sample_batch_customers.csv (5 baris contoh)
            Seed-->>Main: {"seeded": True, "customers": 30, "cases": 8}
        end
    end

    Main-->>Proc: yield (Aplikasi siap menerima trafik HTTP di port 8000)
```
