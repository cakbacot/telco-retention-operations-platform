# Entity-Relationship Diagram (ERD), Normalisasi & Kamus Data

Dokumen ini mendefinisikan arsitektur penyimpanan data persisten pada **RetainOps — Telco Customer Retention & Churn Operations Platform**, yang mencakup basis data relasional SQLite (`backend/data/retainops.db`) sebagaimana dideklarasikan dalam `backend/app/db.py`, serta struktur artefak model inferensi PyTorch (`backend/model/churn_model.pth`).

Keterkaitan kebutuhan sistem:
- **Kebutuhan Fungsional**: `FR-01` s.d. `FR-14`
- **Kebutuhan Non-Fungsional**: `NFR-02` (Keamanan hash & parameterisasi SQL), `NFR-03` (Integritas Data 3NF, `FOREIGN KEY` & `CHECK` aktif), `NFR-07` (Reprodusibilitas artefak `.pth`)

---

## 1. Diagram Relasi Entitas (Mermaid ERD)

Skema relasional RetainOps terdiri atas **6 tabel inti** dengan penegakan integritas referensial `PRAGMA foreign_keys = ON;` pada setiap pembukaan koneksi di `get_connection()`.

```mermaid
erDiagram
    users ||--o{ churn_assessments : "menilai (assessed_by)"
    users ||--o{ retention_cases : "ditugaskan (assigned_to)"
    users ||--o{ case_notes : "mencatat (author_id)"
    users ||--o{ audit_logs : "menjalankan (actor_id)"
    customers ||--o{ churn_assessments : "dievaluasi (customer_id)"
    customers ||--o{ retention_cases : "memiliki kasus (customer_id)"
    churn_assessments ||--o{ retention_cases : "merujuk skor (latest_assessment_id)"
    retention_cases ||--o{ case_notes : "memiliki riwayat (case_id)"

    users {
        INTEGER id PK "AUTOINCREMENT"
        TEXT username UK "NOT NULL, UNIQUE"
        TEXT full_name "NOT NULL"
        TEXT role "NOT NULL, CHECK admin/lead/agent"
        TEXT password_hash "NOT NULL, PBKDF2-HMAC-SHA256"
        INTEGER is_active "NOT NULL, DEFAULT 1, CHECK 0/1"
        TEXT created_at "NOT NULL, ISO-8601 UTC"
    }

    customers {
        INTEGER id PK "AUTOINCREMENT"
        TEXT customer_code UK "NOT NULL, UNIQUE"
        TEXT full_name "NOT NULL"
        TEXT gender "NOT NULL, CHECK Female/Male"
        TEXT senior_citizen "NOT NULL, CHECK Yes/No"
        TEXT partner "NOT NULL, CHECK Yes/No"
        TEXT dependents "NOT NULL, CHECK Yes/No"
        INTEGER tenure "NOT NULL, CHECK 0..100"
        TEXT phone_service "NOT NULL, CHECK Yes/No"
        TEXT multiple_lines "NOT NULL, CHECK Yes/No/No phone service"
        TEXT internet_service "NOT NULL, CHECK DSL/Fiber optic/No"
        TEXT online_security "NOT NULL, CHECK Yes/No/No internet service"
        TEXT online_backup "NOT NULL, CHECK Yes/No/No internet service"
        TEXT device_protection "NOT NULL, CHECK Yes/No/No internet service"
        TEXT tech_support "NOT NULL, CHECK Yes/No/No internet service"
        TEXT streaming_tv "NOT NULL, CHECK Yes/No/No internet service"
        TEXT streaming_movies "NOT NULL, CHECK Yes/No/No internet service"
        TEXT contract "NOT NULL, CHECK Month-to-month/One year/Two year"
        TEXT paperless_billing "NOT NULL, CHECK Yes/No"
        TEXT payment_method "NOT NULL, CHECK 4 metode"
        REAL monthly_charges "NOT NULL, CHECK 0..500"
        REAL total_charges "NOT NULL, CHECK >= 0"
        TEXT created_at "NOT NULL, ISO-8601 UTC"
        TEXT updated_at "NOT NULL, ISO-8601 UTC"
    }

    churn_assessments {
        INTEGER id PK "AUTOINCREMENT"
        INTEGER customer_id FK "NULLABLE, ON DELETE SET NULL"
        INTEGER assessed_by FK "NULLABLE, ON DELETE SET NULL"
        TEXT source "NOT NULL, CHECK 5 sumber"
        REAL churn_probability "NOT NULL, CHECK 0..1"
        TEXT prediction "NOT NULL, CHECK Yes/No"
        TEXT risk_category "NOT NULL, CHECK Rendah/Sedang/Tinggi"
        TEXT top_factors_json "NOT NULL, JSON Array"
        TEXT input_snapshot_json "NOT NULL, JSON Object"
        TEXT assessed_at "NOT NULL, ISO-8601 UTC"
    }

    retention_cases {
        INTEGER id PK "AUTOINCREMENT"
        TEXT case_number UK "NOT NULL, UNIQUE (RET-2026-XXXX)"
        INTEGER customer_id FK "NOT NULL, ON DELETE CASCADE"
        INTEGER latest_assessment_id FK "NULLABLE, ON DELETE SET NULL"
        INTEGER assigned_to FK "NULLABLE, ON DELETE SET NULL"
        TEXT status "NOT NULL, CHECK 5 status"
        TEXT priority "NOT NULL, CHECK Low/Medium/High"
        TEXT recommended_offer "NOT NULL"
        TEXT outcome_notes "NOT NULL, DEFAULT empty"
        TEXT opened_at "NOT NULL, ISO-8601 UTC"
        TEXT updated_at "NOT NULL, ISO-8601 UTC"
        TEXT closed_at "NULLABLE, ISO-8601 UTC"
    }

    case_notes {
        INTEGER id PK "AUTOINCREMENT"
        INTEGER case_id FK "NOT NULL, ON DELETE CASCADE"
        INTEGER author_id FK "NULLABLE, ON DELETE SET NULL"
        TEXT status_from "NULLABLE"
        TEXT status_to "NULLABLE"
        TEXT note "NOT NULL"
        TEXT created_at "NOT NULL, ISO-8601 UTC"
    }

    audit_logs {
        INTEGER id PK "AUTOINCREMENT"
        INTEGER actor_id FK "NULLABLE, ON DELETE SET NULL"
        TEXT action "NOT NULL"
        TEXT entity_type "NOT NULL"
        TEXT entity_id "NULLABLE"
        TEXT detail_json "NOT NULL, JSON Object"
        TEXT created_at "NOT NULL, ISO-8601 UTC"
    }
```

---

## 2. Penjelasan Relasi, Kardinalitas & Kebijakan Referensial

| Relasi Antar-Tabel | Kardinalitas | Kunci Tamu (*Foreign Key*) | Kebijakan `ON DELETE` | Rasionalitas Operasional |
| :--- | :--- | :--- | :--- | :--- |
| `users` &rarr; `churn_assessments` | `1 : 0..N` | `churn_assessments.assessed_by` | `ON DELETE SET NULL` | Riwayat perhitungan skor tetap tersimpan sebagai catatan analitik meskipun akun staf dihapus di masa depan. |
| `customers` &rarr; `churn_assessments` | `0..1 : 0..N` | `churn_assessments.customer_id` | `ON DELETE SET NULL` | Mendukung dua skenario: penilaian pelanggan terdaftar (`customer_id` terisi) maupun simulasi ad-hoc/batch tanpa simpan (`customer_id IS NULL`). |
| `customers` &rarr; `retention_cases` | `1 : 0..N` | `retention_cases.customer_id` | `ON DELETE CASCADE` | Kasus retensi terikat penuh pada entitas pelanggan terdaftar. Satu pelanggan dapat memiliki riwayat beberapa kasus sepanjang masa langganan, namun logika aplikasi (`services.create_retention_case`) membatasi maksimal **1 kasus aktif** (non-terminal) pada satu waktu (`FR-10`). |
| `churn_assessments` &rarr; `retention_cases` | `0..1 : 0..N` | `retention_cases.latest_assessment_id` | `ON DELETE SET NULL` | Mengikat kasus pada snapshot skor churn yang memicu pembukaan intervensi retensi tanpa merusak integritas kasus apabila log penilaian lama diarsipkan. |
| `users` &rarr; `retention_cases` | `0..1 : 0..N` | `retention_cases.assigned_to` | `ON DELETE SET NULL` | Kasus dapat berstatus belum ditugaskan (`assigned_to IS NULL`, misalnya pada antrean shift pagi `RET-2026-0006`) atau dialihkan antar-petugas (`FR-12`). |
| `retention_cases` &rarr; `case_notes` | `1 : 1..N` | `case_notes.case_id` | `ON DELETE CASCADE` | Setiap pembukaan dan pembaruan kasus wajib menulis minimal satu baris catatan kronologis di `case_notes` (`FR-11`). Penghapusan kasus menghapus seluruh catatan anaknya. |
| `users` &rarr; `case_notes` | `0..1 : 0..N` | `case_notes.author_id` | `ON DELETE SET NULL` | Menyimpan identitas penulis catatan tindak lanjut; apabila `author_id` bernilai `NULL`, query menggunakan `COALESCE(u.full_name, 'Sistem')`. |
| `users` &rarr; `audit_logs` | `0..1 : 0..N` | `audit_logs.actor_id` | `ON DELETE SET NULL` | Percobaan login gagal dengan username tidak dikenal mencatat `actor_id = NULL` namun tetap merekam jejak `AUTH_FAILED` (`FR-13`). |

---

## 3. Analisis Normalisasi (1NF &rarr; 2NF &rarr; 3NF)

Perancangan skema basis data RetainOps menerapkan normalisasi hingga **Third Normal Form (3NF)** sesuai `NFR-03` untuk mencegah anomali pembaruan (*update anomaly*), penyisipan (*insert anomaly*), dan penghapusan (*delete anomaly*).

### 3.1 First Normal Form (1NF) — Atomisitas & Kunci Primer
- Setiap tabel memiliki kunci primer tunggal bertipe `INTEGER PRIMARY KEY AUTOINCREMENT` (`id`).
- Tidak ada kelompok kolom berulang (*repeating groups*) seperti `note_1`, `note_2`, `note_3` pada tabel `retention_cases`; seluruh riwayat interaksi dipisahkan ke tabel anak `case_notes`.
- Tidak ada penyimpanan banyak skor pada kolom pelanggan; setiap eksekusi evaluasi direkam sebagai baris mandiri di `churn_assessments`.
- Dua kolom berakhiran `_json` (`top_factors_json`, `input_snapshot_json`, serta `detail_json` pada `audit_logs`) merupakan *immutable audit payload* (artefak bukti keadaan input pada detik evaluasi) yang tidak pernah dimutasi sebagian dan tidak dijadikan kunci relasi.

### 3.2 Second Normal Form (2NF) — Eliminasi Ketergantungan Parsial
- Seluruh tabel menggunakan kunci primer kolom tunggal (`id`), sehingga tidak ada atribut non-kunci yang bergantung secara parsial pada sebagian kunci komposit.
- Atribut profil pelanggan (`full_name`, `contract`, `monthly_charges`, `tenure`) hanya disimpan di tabel `customers` dan **tidak diduplikasi** ke tabel `retention_cases`. Saat antarmuka membutuhkan informasi pelanggan pada daftar kasus, `services.list_cases()` menggabungkannya melalui `INNER JOIN customers c ON c.id = rc.customer_id`.

### 3.3 Third Normal Form (3NF) — Eliminasi Ketergantungan Transitif
- Pada tabel `retention_cases`, nama lengkap petugas (`assignee_name`) dan peran petugas tidak disimpan di dalam baris kasus karena bergantung secara transitif melalui `assigned_to -> users.id -> users.full_name`. Nama petugas diambil secara dinamis melalui `LEFT JOIN users u ON u.id = rc.assigned_to`.
- Demikian pula pada `churn_assessments` dan `retention_cases`, skor probabilitas churn (`churn_probability`) dan kategori risiko (`risk_category`) tidak disalin ulang ke tabel `customers` maupun `retention_cases`. Tabel `retention_cases` hanya memegang referensi `latest_assessment_id`, sedangkan antrean pelanggan mengambil evaluasi terbaru melalui *Common Table Expression* (`WITH latest_assess AS (...)`) di `repositories.query_customers_with_latest_score()`.
- Pada `audit_logs`, `actor_username` dan `actor_role` tidak disimpan redundan apabila akun terdaftar, melainkan ditarik melalui `LEFT JOIN users u ON u.id = a.actor_id`.

---

## 4. Kamus Data Lengkap

### 4.1 Tabel `users`
Menyimpan kredensial staf internal dan peran kontrol akses berbasis peran (`FR-01`, `FR-02`, `FR-14`).

| Kolom | Tipe SQLite | Nullable | Default | Constraint & Validasi | Deskripsi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `NOT NULL` | Auto | `PRIMARY KEY AUTOINCREMENT` | Identitas unik internal pengguna. |
| `username` | `TEXT` | `NOT NULL` | — | `UNIQUE` | Nama akun login unik (pola Pydantic `^[a-zA-Z0-9_.-]+$`, 3–40 karakter). |
| `full_name` | `TEXT` | `NOT NULL` | — | — | Nama lengkap staf beserta jabatan tampilan. |
| `role` | `TEXT` | `NOT NULL` | — | `CHECK (role IN ('admin', 'lead', 'agent'))` | Peran otorisasi RBAC pengguna. |
| `password_hash` | `TEXT` | `NOT NULL` | — | Format `pbkdf2_sha256$200000$<salt>$<dk>` | Hash password `PBKDF2-HMAC-SHA256` dengan 200.000 iterasi dan salt 16-byte. |
| `is_active` | `INTEGER` | `NOT NULL` | `1` | `CHECK (is_active IN (0, 1))` | Status aktif akun (`1` = aktif, `0` = dinonaktifkan). |
| `created_at` | `TEXT` | `NOT NULL` | — | Format `YYYY-MM-DDTHH:MM:SSZ` | Waktu pembuatan akun dalam UTC. |

### 4.2 Tabel `customers`
Menyimpan direktori pelanggan telekomunikasi beserta 19 atribut fitur model prediksi churn (`FR-04`, `FR-05`, `FR-08`).

| Kolom | Tipe SQLite | Nullable | Default | Constraint & Validasi | Deskripsi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `NOT NULL` | Auto | `PRIMARY KEY AUTOINCREMENT` | Kunci primer internal pelanggan. |
| `customer_code` | `TEXT` | `NOT NULL` | — | `UNIQUE` | Kode bisnis pelanggan (contoh: `CUST-1001`, `BATCH-2001`). |
| `full_name` | `TEXT` | `NOT NULL` | — | — | Nama lengkap pelanggan. |
| `gender` | `TEXT` | `NOT NULL` | — | `CHECK (gender IN ('Female', 'Male'))` | Jenis kelamin pelanggan. |
| `senior_citizen` | `TEXT` | `NOT NULL` | — | `CHECK (senior_citizen IN ('Yes', 'No'))` | Indikator pelanggan lanjut usia (konversi `0/1` &rarr; `No/Yes`). |
| `partner` | `TEXT` | `NOT NULL` | — | `CHECK (partner IN ('Yes', 'No'))` | Status kepemilikan pasangan. |
| `dependents` | `TEXT` | `NOT NULL` | — | `CHECK (dependents IN ('Yes', 'No'))` | Status tanggungan keluarga. |
| `tenure` | `INTEGER` | `NOT NULL` | — | `CHECK (tenure >= 0 AND tenure <= 100)` | Lama berlangganan dalam satuan bulan (`0` s.d. `100`). |
| `phone_service` | `TEXT` | `NOT NULL` | — | `CHECK (phone_service IN ('Yes', 'No'))` | Kepemilikan layanan telepon rumah. |
| `multiple_lines` | `TEXT` | `NOT NULL` | — | `CHECK (multiple_lines IN ('Yes', 'No', 'No phone service'))` | Kepemilikan saluran telepon ganda. |
| `internet_service` | `TEXT` | `NOT NULL` | — | `CHECK (internet_service IN ('DSL', 'Fiber optic', 'No'))` | Jenis layanan internet utama. |
| `online_security` | `TEXT` | `NOT NULL` | — | `CHECK (online_security IN ('Yes', 'No', 'No internet service'))` | Layanan tambahan keamanan siber. |
| `online_backup` | `TEXT` | `NOT NULL` | — | `CHECK (online_backup IN ('Yes', 'No', 'No internet service'))` | Layanan tambahan pencadangan awan. |
| `device_protection` | `TEXT` | `NOT NULL` | — | `CHECK (device_protection IN ('Yes', 'No', 'No internet service'))` | Layanan tambahan perlindungan perangkat. |
| `tech_support` | `TEXT` | `NOT NULL` | — | `CHECK (tech_support IN ('Yes', 'No', 'No internet service'))` | Layanan tambahan dukungan teknis prioritas. |
| `streaming_tv` | `TEXT` | `NOT NULL` | — | `CHECK (streaming_tv IN ('Yes', 'No', 'No internet service'))` | Layanan streaming televisi. |
| `streaming_movies` | `TEXT` | `NOT NULL` | — | `CHECK (streaming_movies IN ('Yes', 'No', 'No internet service'))` | Layanan streaming film. |
| `contract` | `TEXT` | `NOT NULL` | — | `CHECK (contract IN ('Month-to-month', 'One year', 'Two year'))` | Skema durasi kontrak berlangganan. |
| `paperless_billing` | `TEXT` | `NOT NULL` | — | `CHECK (paperless_billing IN ('Yes', 'No'))` | Tagihan elektronik tanpa kertas. |
| `payment_method` | `TEXT` | `NOT NULL` | — | `CHECK (payment_method IN ('Electronic check', 'Mailed check', 'Bank transfer (automatic)', 'Credit card (automatic)'))` | Metode pembayaran tagihan bulanan. |
| `monthly_charges` | `REAL` | `NOT NULL` | — | `CHECK (monthly_charges >= 0 AND monthly_charges <= 500)` | Nilai tagihan bulanan (MRR) dalam USD (`0.00` s.d. `500.00`). |
| `total_charges` | `REAL` | `NOT NULL` | — | `CHECK (total_charges >= 0)` | Akumulasi tagihan historis dalam USD. |
| `created_at` | `TEXT` | `NOT NULL` | — | ISO-8601 UTC | Waktu pencatatan awal pelanggan. |
| `updated_at` | `TEXT` | `NOT NULL` | — | ISO-8601 UTC | Waktu pembaruan profil terakhir. |

### 4.3 Tabel `churn_assessments`
Merekam setiap eksekusi inferensi model PyTorch, baik dari simulasi, evaluasi ulang profil, batch JSON/CSV, maupun seeding awal (`FR-06`, `FR-07`, `FR-08`).

| Kolom | Tipe SQLite | Nullable | Default | Constraint & Validasi | Deskripsi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `NOT NULL` | Auto | `PRIMARY KEY AUTOINCREMENT` | Identitas unik hasil penilaian churn. |
| `customer_id` | `INTEGER` | `NULL` | `NULL` | `REFERENCES customers(id) ON DELETE SET NULL` | Referensi ke pelanggan terdaftar (`NULL` untuk simulasi tanpa simpan). |
| `assessed_by` | `INTEGER` | `NULL` | `NULL` | `REFERENCES users(id) ON DELETE SET NULL` | Akun pengguna yang memicu penilaian. |
| `source` | `TEXT` | `NOT NULL` | — | `CHECK (source IN ('manual', 'customer_eval', 'batch_json', 'batch_csv', 'seed'))` | Kanal asal pemicu inferensi model. |
| `churn_probability` | `REAL` | `NOT NULL` | — | `CHECK (churn_probability >= 0 AND churn_probability <= 1)` | Probabilitas berhenti berlangganan dibulatkan 4 desimal (`0.0000`–`1.0000`). |
| `prediction` | `TEXT` | `NOT NULL` | — | `CHECK (prediction IN ('Yes', 'No'))` | Prediksi kelas biner dengan ambang `0.50` (`>= 0.50` &rarr; `Yes`). |
| `risk_category` | `TEXT` | `NOT NULL` | — | `CHECK (risk_category IN ('Rendah', 'Sedang', 'Tinggi'))` | Segmentasi risiko: `<0.35` Rendah, `0.35..<0.65` Sedang, `>=0.65` Tinggi. |
| `top_factors_json` | `TEXT` | `NOT NULL` | — | JSON Array (3 objek `Factor`) | Serialisasi JSON 3 fitur dengan kontribusi linear absolut terbesar. |
| `input_snapshot_json` | `TEXT` | `NOT NULL` | — | JSON Object (19 fitur) | Salinan utuh 19 atribut input pada saat penilaian dijalankan. |
| `assessed_at` | `TEXT` | `NOT NULL` | — | ISO-8601 UTC | Waktu penilaian dieksekusi. |

### 4.4 Tabel `retention_cases`
Mengelola siklus hidup tindak lanjut intervensi retensi pelanggan berisiko (`FR-10`, `FR-11`, `FR-12`).

| Kolom | Tipe SQLite | Nullable | Default | Constraint & Validasi | Deskripsi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `NOT NULL` | Auto | `PRIMARY KEY AUTOINCREMENT` | Identitas internal kasus retensi. |
| `case_number` | `TEXT` | `NOT NULL` | — | `UNIQUE` | Nomor tiket bisnis berurutan (format `RET-2026-0001`). |
| `customer_id` | `INTEGER` | `NOT NULL` | — | `REFERENCES customers(id) ON DELETE CASCADE` | Pelanggan sasaran intervensi retensi. |
| `latest_assessment_id` | `INTEGER` | `NULL` | `NULL` | `REFERENCES churn_assessments(id) ON DELETE SET NULL` | Penilaian skor yang mendasari kasus retensi. |
| `assigned_to` | `INTEGER` | `NULL` | `NULL` | `REFERENCES users(id) ON DELETE SET NULL` | Petugas yang bertanggung jawab menangani kasus. |
| `status` | `TEXT` | `NOT NULL` | — | `CHECK (status IN ('Open', 'Contacted', 'Offer Sent', 'Retained', 'Churned'))` | Status terkini sesuai aturan *state machine* kasus retensi. |
| `priority` | `TEXT` | `NOT NULL` | — | `CHECK (priority IN ('Low', 'Medium', 'High'))` | Tingkat urgensi penanganan kasus. |
| `recommended_offer` | `TEXT` | `NOT NULL` | — | — | Rekomendasi atau paket penawaran retensi yang diterapkan. |
| `outcome_notes` | `TEXT` | `NOT NULL` | `''` | — | Ringkasan catatan tindak lanjut terakhir pada kasus. |
| `opened_at` | `TEXT` | `NOT NULL` | — | ISO-8601 UTC | Waktu kasus pertama kali dibuka. |
| `updated_at` | `TEXT` | `NOT NULL` | — | ISO-8601 UTC | Waktu pembaruan terakhir kasus. |
| `closed_at` | `TEXT` | `NULL` | `NULL` | ISO-8601 UTC | Waktu kasus mencapai status terminal (`Retained`/`Churned`); dikosongkan kembali (`NULL`) apabila di-*reopen* ke `Open`. |

### 4.5 Tabel `case_notes`
Menyimpan buku besar kronologis setiap perubahan status dan kontak dengan pelanggan pada suatu kasus (`FR-11`).

| Kolom | Tipe SQLite | Nullable | Default | Constraint & Validasi | Deskripsi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `NOT NULL` | Auto | `PRIMARY KEY AUTOINCREMENT` | Identitas unik entri catatan kasus. |
| `case_id` | `INTEGER` | `NOT NULL` | — | `REFERENCES retention_cases(id) ON DELETE CASCADE` | Referensi ke kasus induk. |
| `author_id` | `INTEGER` | `NULL` | `NULL` | `REFERENCES users(id) ON DELETE SET NULL` | Staf yang menulis catatan interaksi. |
| `status_from` | `TEXT` | `NULL` | `NULL` | — | Status sebelum perubahan (`NULL` saat kasus baru dibuka). |
| `status_to` | `TEXT` | `NULL` | `NULL` | — | Status sesudah perubahan (misalnya `'Open'`, `'Contacted'`). |
| `note` | `TEXT` | `NOT NULL` | — | Panjang 3–500 karakter di lapisan API | Uraian hasil kontak, keluhan pelanggan, atau keputusan akhir. |
| `created_at` | `TEXT` | `NOT NULL` | — | ISO-8601 UTC | Waktu pencatatan riwayat interaksi. |

### 4.6 Tabel `audit_logs`
Menyimpan jejak audit operasional lintas modul untuk pengawasan kepatuhan dan keamanan (`FR-13`).

| Kolom | Tipe SQLite | Nullable | Default | Constraint & Validasi | Deskripsi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `NOT NULL` | Auto | `PRIMARY KEY AUTOINCREMENT` | Nomor urut log audit. |
| `actor_id` | `INTEGER` | `NULL` | `NULL` | `REFERENCES users(id) ON DELETE SET NULL` | Identitas pengguna pelaku aksi (`NULL` jika gagal login akun asing). |
| `action` | `TEXT` | `NOT NULL` | — | Kode aksi terstandar | Jenis kejadian (`AUTH_LOGIN`, `AUTH_FAILED`, `AUTH_BLOCKED_INACTIVE`, `PREDICT_SINGLE`, `PREDICT_BATCH_JSON`, `BATCH_CSV_SCORED`, `EXPORT_CSV`, `CUSTOMER_UPSERTED`, `CUSTOMER_REASSESSED`, `CASE_CREATED`, `CASE_UPDATED`, `USER_CREATED`, `USER_STATUS_UPDATED`, `SYSTEM_SEEDED`). |
| `entity_type` | `TEXT` | `NOT NULL` | — | — | Kategori entitas sasaran (`user`, `customer`, `churn_assessment`, `retention_case`, `system`). |
| `entity_id` | `TEXT` | `NULL` | `NULL` | — | Identitas bisnis entitas sasaran (misalnya `CUST-1001`, `RET-2026-0001`, `username`). |
| `detail_json` | `TEXT` | `NOT NULL` | — | JSON Object | Metadata tambahan kejadian dalam format JSON terstruktur. |
| `created_at` | `TEXT` | `NOT NULL` | — | ISO-8601 UTC | Waktu peristiwa terekam. |

---

## 5. Daftar Indeks Basis Data

Selain indeks otomatis pada kolom `PRIMARY KEY` dan `UNIQUE` (`users.username`, `customers.customer_code`, `retention_cases.case_number`), `backend/app/db.py` mendefinisikan **5 indeks eksplisit** untuk menjaga latensi query di bawah target `NFR-01`:

| Nama Indeks | Tabel Target | Definisi Kolom | Tujuan Optimasi Query |
| :--- | :--- | :--- | :--- |
| `idx_assessments_customer` | `churn_assessments` | `(customer_id, id DESC)` | Mempercepat pencarian `MAX(id)` per `customer_id` pada CTE `latest_assess` dan pengambilan penilaian terakhir saat membuka kasus. |
| `idx_assessments_risk` | `churn_assessments` | `(risk_category, churn_probability DESC)` | Mempercepat penyaringan segmen risiko (`Tinggi`/`Sedang`/`Rendah`) beserta pengurutan probabilitas tertinggi. |
| `idx_cases_status` | `retention_cases` | `(status, priority)` | Mempercepat filter antrean kasus retensi berdasarkan status siklus dan prioritas serta agregasi `GROUP BY status` di dashboard. |
| `idx_cases_customer` | `retention_cases` | `(customer_id)` | Mempercepat pengecekan pencegahan duplikasi kasus aktif pada pelanggan yang sama (`status NOT IN ('Retained', 'Churned')`). |
| `idx_audit_created` | `audit_logs` | `(id DESC)` | Mempercepat pengambilan log audit terbaru dengan klausa `ORDER BY a.id DESC LIMIT ?`. |

---

## 6. Struktur Internal Artefak Checkpoint `churn_model.pth`

Untuk menghilangkan ketergantungan runtime terhadap `scikit-learn` dan menjamin konsistensi pra-pemrosesan antara pelatihan (`backend/train_model.py`) dan inferensi produksi (`backend/app/model_service.py`), artefak `backend/model/churn_model.pth` disimpan sebagai *self-contained dictionary* yang dimuat aman menggunakan `torch.load(path, map_location="cpu", weights_only=True)` (`NFR-07`).

| Kunci Dictionary | Tipe Data | Dimensi / Isi Aktual | Fungsi pada Saat Inferensi (`ChurnModel`) |
| :--- | :--- | :--- | :--- |
| `state_dict` | `dict[str, torch.Tensor]` | `weight`: `(1, 30)`, `bias`: `(1,)` | Bobot dan bias lapisan tunggal `torch.nn.Linear(30, 1)` hasil optimasi L-BFGS (`C=1.0`, `class_weight='balanced'`). |
| `num_cols` | `list[str]` | `['tenure', 'MonthlyCharges', 'TotalCharges']` (3 kolom) | Urutan fitur numerik yang dinormalisasi menggunakan Z-score `(x - mean) / scale`. |
| `cat_cols` | `list[str]` | 16 atribut kategorikal (`gender`, `SeniorCitizen`, `Partner`, `Dependents`, `PhoneService`, `MultipleLines`, `InternetService`, `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies`, `Contract`, `PaperlessBilling`, `PaymentMethod`) | Urutan atribut kategorikal yang dikodekan dengan aturan *One-Hot Encoding* `drop='first'`. |
| `scaler_mean` | `list[float]` | Panjang `3` | Nilai rata-rata populasi data latih (`n=5.634`) untuk masing-masing kolom di `num_cols`. |
| `scaler_scale` | `list[float]` | Panjang `3` | Simpangan baku populasi data latih untuk masing-masing kolom di `num_cols`. |
| `categories` | `dict[str, list[str]]` | 16 entri daftar kategori terurut | Kamus nilai kategori sah per kolom; kategori indeks `0` menjadi referensi (`drop='first'`), sedangkan indeks `1..k-1` menjadi fitur biner `0.0` atau `1.0`. Nilai di luar daftar memicu `ValueError`. |
| `feature_names` | `list[str]` | Panjang `30` (`3` numerik `num__*` + `27` one-hot `cat__*`) | Nama kanonikal ke-30 fitur pasca-transformasi; digunakan oleh `top_factors()` (dengan memotong awalan `num__`/`cat__`) untuk menghasilkan 3 faktor penjelas kontribusi linear `weight[0] * x`. |
| `metrics` | `dict[str, dict]` | `train` (`roc_auc: 0.8492`, `recall: 0.8067`, `precision: 0.5230`, `accuracy: 0.7535`, `f1: 0.6346`) & `test` (`roc_auc: 0.8418`, `recall: 0.7834`, `precision: 0.5043`, `accuracy: 0.7381`, `f1: 0.6136`) | Metrik validasi historis yang diekspos langsung melalui endpoint `GET /api/model-info`. |
| `hyperparameters` | `dict[str, Any]` | `{"C": 1.0, "class_weight": "balanced", "optimizer": "LBFGS", "seed": 42}` | Dokumentasi parameter pelatihan deterministik yang tertanam menyatu bersama bobot model. |
