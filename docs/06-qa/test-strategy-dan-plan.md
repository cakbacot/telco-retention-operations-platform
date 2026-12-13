# Strategi dan Rencana Pengujian (Test Strategy & Test Plan)

| Atribut Dokumen | Keterangan |
| :--- | :--- |
| **Produk** | RetainOps — Telco Customer Retention & Churn Operations Platform |
| **Versi Sistem** | `2.0.0` |
| **Kode Dokumen** | `QA-TP-RETAINOPS-01` |
| **Ruang Lingkup** | Backend FastAPI, Model Inferensi PyTorch (`churn_model.pth`), SQLite 3NF, RBAC, State Machine Kasus Retensi, dan SPA Vue.js 3 |
| **Status** | Disetujui & Dieksekusi |

---

## 1. Tujuan Pengujian

Dokumen ini menetapkan strategi, pendekatan berjenjang, lingkungan eksekusi, tata kelola data uji, serta kriteria kelulusan pengujian perangkat lunak **RetainOps**. Secara spesifik, pengujian dirancang untuk memverifikasi lima sasaran mutu:

1. **Kebenaran Prediksi & Aturan Retensi:** Memastikan model PyTorch (`backend/model/churn_model.pth`, 30 fitur hasil transformasi dari 19 atribut pelanggan) menghasilkan probabilitas churn deterministik, pengelompokan ambang risiko (`Rendah < 0.35`, `Sedang 0.35 s.d. < 0.65`, `Tinggi >= 0.65`), perhitungan otomatis `TotalCharges`, tiga faktor kontribusi terbesar, serta rekomendasi penawaran retensi yang akurat (`FR-06`, `FR-07`, `NFR-07`).
2. **Keamanan Kriptografi & Penegakan RBAC:** Memastikan penyimpanan kata sandi menggunakan `PBKDF2-HMAC-SHA256` (200.000 iterasi, salt acak 16-byte), validasi token sesi `HMAC-SHA256` berbatas waktu (`TOKEN_TTL_HOURS`), serta pemisahan hak akses ketat antara peran `agent`, `lead`, dan `admin` di tingkat API maupun antarmuka (`FR-01`, `FR-02`, `FR-14`, `NFR-02`).
3. **Integritas Siklus Kasus & Basis Data Relasional:** Memastikan aturan *state machine* pada `retention_cases` menolak lompatan status tidak sah dan duplikasi kasus aktif (`HTTP 409 Conflict`), menjaga konsistensi relasional 6 tabel SQLite 3NF dengan `PRAGMA foreign_keys = ON` dan `CHECK` constraint, serta merekam setiap perubahan di `case_notes` dan `audit_logs` (`FR-10`..`FR-13`, `NFR-03`, `NFR-06`).
4. **Kepatuhan Antarmuka & Aksesibilitas:** Memastikan seluruh 6 layar ruang kerja pada SPA Vue.js 3 merender data nyata sesuai sistem desain *Swiss (International Typographic Style)*, memenuhi rasio kontras WCAG AA, menyediakan indikator fokus keyboard (`focus-visible`), dan responsif pada resolusi kerja operasional (`NFR-04`, `NFR-05`).
5. **Kinerja Operasional:** Memastikan waktu respons persentil ke-95 (*p95*) prediksi tunggal beserta penulisan transaksi SQLite dan audit log berada di bawah target `< 150 ms` serta agregasi dashboard berada di bawah `< 100 ms` (`NFR-01`).

---

## 2. Ruang Lingkup Pengujian

### 2.1 Fitur dan Komponen yang Diuji (*In-Scope*)

| Area Komponen | Artefak Kode Utama | Cakupan Verifikasi |
| :--- | :--- | :--- |
| **Keamanan & Sesi** | `backend/app/security.py`, `backend/app/main.py` | Hash/verifikasi PBKDF2, tanda tangan HMAC token Bearer, deteksi manipulasi & kedaluwarsa token, status aktif akun, login/logout |
| **Otorisasi Tiga Peran (RBAC)** | `backend/app/main.py`, `backend/app/services.py` | Matriks izin `agent` (*Retention Specialist*), `lead` (*Retention Team Lead*), dan `admin` (*System Administrator*) pada seluruh endpoint |
| **Layanan Model Inferensi** | `backend/app/model_service.py`, `backend/model/churn_model.pth` | Standarisasi numerik, *one-hot encoding* `drop='first'`, `predict_proba`, ekstraksi 3 `top_factors`, batas `risk_category`, `recommend_offer` |
| **Validasi Skema & Batas Nilai** | `backend/app/schemas.py` | Validasi Pydantic v2 untuk rentang `tenure` (`0..100`), `MonthlyCharges` (`0..500`), enumerasi `Literal`, autofill `TotalCharges`, penolakan `HTTP 422` |
| **Batch JSON & Impor/Ekspor CSV** | `backend/app/services.py`, `backend/app/main.py` | Urutan menurun berdasarkan risiko, batas kuota baris (`MAX_BATCH_ROWS`), mode simulasi vs `persist_customers=true`, unduh template & ekspor CSV |
| **State Machine Kasus Retensi** | `backend/app/services.py`, `backend/app/db.py` | Transisi `Open -> Contacted -> Offer Sent -> Retained / Churned`, pencegahan duplikasi kasus aktif, *reopen* kasus terminal khusus supervisor |
| **Dashboard KPI, Audit & Admin** | `backend/app/services.py`, `backend/app/repositories.py` | Agregasi jumlah akun & eksposur MRR per risiko, tingkat keberhasilan retensi, log audit terurut terbaru, pembuatan & penonaktifan akun staf |
| **Antarmuka Web (Vue.js 3 SPA)** | `frontend/index.html`, `frontend/style.css`, `frontend/app.js` | Tata letak Swiss Grid 6 layar, visibilitas tab berbasis peran, alur interaksi *end-to-end*, responsivitas viewport desktop & tablet |

### 2.2 Komponen di Luar Ruang Lingkup (*Out-of-Scope*)

1. **Integrasi Billing & Telephony Eksternal:** RetainOps beroperasi sebagai platform mandiri berbasis basis data SQLite lokal dan pertukaran berkas CSV; integrasi langsung ke gateway SMS/PBX atau ERP penagihan operator tidak termasuk dalam rilis `2.0.0`.
2. **Uji Beban Terdistribusi Multi-Node (*Distributed Stress Test*):** Pengukuran kinerja difokuskan pada latensi eksekusi instans tunggal (*single-node*) untuk beban tim operasional internal, bukan klaster basis data terdistribusi ribuan konkurensi per detik.
3. **Pelatihan Ulang Otomatis (*Online Auto-Retraining*):** Pipeline `backend/train_model.py` diverifikasi secara deterministik pada saat pembangkitan artefak `.pth`, sementara aplikasi produksi menjalankan mode inferensi `eval()` statis (`torch.no_grad()`).

---

## 3. Arsitektur dan Level Pengujian

Strategi pengujian menerapkan pendekatan piramida enam lapis agar cacat tertangkap sedini mungkin pada level unit sebelum diverifikasi secara menyeluruh pada level API dan peramban web.

```mermaid
flowchart TD
    L1["1. Unit Testing (security.py & model_service.py)"] --> L2["2. API & Integration Testing (FastAPI TestClient + SQLite 3NF)"]
    L2 --> L3["3. RBAC Security Testing (Matriks Otorisasi agent / lead / admin)"]
    L3 --> L4["4. State-Machine Workflow Testing (Siklus Kasus Retensi & Conflict 409)"]
    L4 --> L5["5. UI Browser End-to-End Testing (6 Layar Vue.js 3 SPA & Swiss Grid)"]
    L5 --> L6["6. Performance Benchmark (Latensi p50 / p95 Inferensi + Transaksi SQLite)"]
```

### 3.1 Unit Testing
- Menguji fungsi murni secara terisolasi tanpa ketergantungan jaringan HTTP.
- Fokus utama: `hash_password()`, `verify_password()` (termasuk ketahanan terhadap string hash rusak), `create_access_token()`, `decode_access_token()` (uji *tampering* karakter, kunci rahasia berbeda, dan TTL negatif), `ChurnModel.encode()` (dimensi tensor `(1, 30)` dan pelemparan `ValueError` untuk kategori asing), `risk_category()` pada 6 titik batas ambang (`0.0`, `0.349`, `0.35`, `0.649`, `0.65`, `0.99`), serta aturan `recommend_offer()`.

### 3.2 API & Database Integration Testing
- Menggunakan `fastapi.testclient.TestClient` terhadap aplikasi yang dibangun melalui pabrik `create_app(settings)`.
- Memverifikasi kontrak HTTP penuh: deserialisasi JSON, validasi Pydantic v2 (`HTTP 422`), eksekusi query SQLite terparameterisasi di `repositories.py`, pemenuhan `FOREIGN KEY` dan `CHECK` constraint di `db.py`, hingga struktur JSON/CSV pada respons.

### 3.3 RBAC & Security Testing
- Menguji pemisahan hak istimewa tiga peran (`agent`, `lead`, `admin`) menggunakan token Bearer nyata hasil `POST /api/auth/login`.
- Memastikan prinsip *least privilege*:
  - Permintaan tanpa token ditolak `HTTP 401`.
  - Akun yang dinonaktifkan (`is_active = false`) ditolak saat login (`HTTP 403`) maupun saat menggunakan token lama (`HTTP 401`).
  - Peran `agent` ditolak (`HTTP 403`) ketika mencoba menambah pelanggan, menyimpan impor CSV ke direktori (`persist_customers=true`), mengalihkan kasus ke petugas lain, membaca audit log, atau mengelola akun pengguna.
  - Peran `lead` diizinkan mengelola data pelanggan, menyimpan impor CSV, membuka kembali kasus terminal, dan meninjau audit log, tetapi tetap ditolak (`HTTP 403`) pada endpoint manajemen akun `/api/users`.
  - Peran `admin` dicegah menonaktifkan akunnya sendiri (`HTTP 409 Conflict`) demi mencegah penguncian sistem (*self-lockout*).

### 3.4 State-Machine Workflow Testing
- Memverifikasi kepatuhan penuh terhadap graf transisi `ALLOWED_TRANSITIONS` pada `backend/app/services.py`:
  - `Open -> Contacted | Churned`
  - `Contacted -> Offer Sent | Retained | Churned`
  - `Offer Sent -> Retained | Churned | Contacted`
  - `Retained` dan `Churned` sebagai status terminal (hanya dapat dibuka kembali ke `Open` oleh `lead` atau `admin`).
- Menguji skenario negatif seperti pembukaan kasus aktif ganda untuk pelanggan yang sama (`HTTP 409`) dan lompatan langsung `Open -> Retained` (`HTTP 409`).

### 3.5 UI Browser End-to-End & Visual Verification
- Menjalankan server Uvicorn nyata dan menginspeksi seluruh 6 layar (`Login`, `01 Ringkasan`, `02 Antrean Pelanggan`, `03 Kasus Retensi`, `04 Simulasi Skor`, `05 Batch CSV`, `06 Audit & Akun`) pada peramban desktop.
- Memeriksa kesesuaian angka KPI dan distribusi MRR terhadap basis data, alur pembaruan kasus yang langsung tercermin pada tabel log audit, ketiadaan galat konsol JavaScript, serta kepatuhan sistem desain Swiss Grid (*International Orange* `#FF4F00`, sudut tajam `0px`, angka tabular, dan responsivitas navigasi).

### 3.6 Performance Benchmark
- Mengukur waktu eksekusi aktual untuk 100 panggilan berurutan pada operasi kritis yang mencakup inferensi PyTorch sekaligus transaksi tulis SQLite (`churn_assessments` + `audit_logs`), pemrosesan batch 100 pelanggan dalam satu transaksi, serta agregasi metrik dashboard.

---

## 4. Lingkungan Pengujian

Seluruh pengujian otomatis dan verifikasi end-to-end dieksekusi pada spesifikasi lingkungan berikut:

| Komponen Lingkungan | Spesifikasi Aktual |
| :--- | :--- |
| **Sistem Operasi** | Windows 10/11 64-bit (`win32`) |
| **Runtime Bahasa** | `Python 3.12.2` |
| **Kerangka Uji Otomatis** | `pytest 9.2.0` + `FastAPI TestClient` (`httpx`) |
| **Framework Backend & ML** | `FastAPI`, `Pydantic v2`, `Uvicorn`, `PyTorch` (eksekusi CPU, `weights_only=True`) |
| **Mesin Basis Data** | `SQLite 3` (`PRAGMA foreign_keys = ON`, skema ternormalisasi 3NF, 6 tabel) |
| **Artefak Model** | `backend/model/churn_model.pth` (Logistic Regression L-BFGS, `C=1.0`, `class_weight='balanced'`, 30 fitur) |
| **Antarmuka Frontend** | `Vue.js 3` (`frontend/vendor/vue.global.prod.js`, tanpa proses build Node.js) |
| **Viewport Browser Uji** | Desktop lebar `1440x900`, laptop standar `1280x800`, serta inspeksi responsif tablet `768px–1024px` |
| **Pipeline CI** | GitHub Actions (`.github/workflows/ci.yml`, runner `ubuntu-latest`, Python 3.12) |

---

## 5. Pengelolaan dan Isolasi Data Uji

Agar pengujian bersifat deterministik, bebas efek samping antar-kasus uji, dan tidak pernah mengotori basis data operasional `backend/data/retainops.db`, pengelolaan data uji menerapkan tiga mekanisme:

1. **Isolasi Basis Data per Fungsi Uji (`tmp_path`):**
   Fixture `client(tmp_path: Path)` di `backend/tests/test_api.py` membuat berkas SQLite sementara `tmp_path / "test_retainops.db"` yang unik untuk setiap fungsi pengujian. Pengaturan disuntikkan melalui objek `Settings` khusus (`app_env="test"`, `secret_key="unit-test-secret-key-retainops"`, `token_ttl_hours=2`, `max_batch_rows=50`, `auto_seed=True`) ke fungsi `create_app(settings)`.
2. **Data Awal Deterministik (`seed_database`):**
   Saat `TestClient` menginisialisasi konteks *lifespan* FastAPI, seeder otomatis mengisi basis data sementara dengan:
   - **3 akun peran standar:** `admin` (`AdminRetensi!2026`), `lead` (`LeadRetensi!2026`), dan `agent` (`AgentRetensi!2026`).
   - **30 pelanggan sintetis** (`CUST-1001` s.d. `CUST-1030`) yang langsung dinilai oleh model nyata `churn_model.pth` (menghasilkan Total MRR `USD 2191.80/bln`: 15 akun Risiko Tinggi `USD 1240.15`, 4 akun Risiko Sedang `USD 285.50`, dan 11 akun Risiko Rendah `USD 666.15`).
   - **8 kasus retensi contoh** (`RET-2026-0001` s.d. `RET-2026-0008`) yang mewakili seluruh status siklus hidup (`Open`, `Contacted`, `Offer Sent`, `Retained`, `Churned`).
   - **Berkas contoh batch CSV** (`backend/sample_data/sample_batch_customers.csv`, 5 baris: `BATCH-2001` s.d. `BATCH-2005`).
3. **Profil Uji Kanonikal untuk Batas Prediksi:**
   Suite pengujian mendefinisikan tiga profil referensi eksplisit: `BASE_CUSTOMER` (`tenure=12`, `MonthlyCharges=70.0`), `RISKY_CUSTOMER` (`tenure=2`, `MonthlyCharges=85.5`, `Fiber optic`, `Month-to-month`, `Electronic check`), serta `LOYAL_CUSTOMER` (`tenure=60`, `MonthlyCharges=45.2`, `DSL`, `Two year`, `Bank transfer (automatic)` dengan paket keamanan lengkap).

---

## 6. Kriteria Masuk dan Keluar (*Entry & Exit Criteria*)

### 6.1 Kriteria Masuk (*Entry Criteria*)
1. Artefak model `backend/model/churn_model.pth` dan metadata `backend/model/metrics.json` tersedia serta dapat dimuat pada mode CPU dengan `weights_only=True`.
2. Seluruh dependensi Python pada `backend/requirements.txt` terpasang di lingkungan eksekusi (`Python >= 3.10`).
3. Skema DDL SQLite 6 tabel (`users`, `customers`, `churn_assessments`, `retention_cases`, `case_notes`, `audit_logs`) dapat diinisialisasi tanpa galat sintaks maupun pelanggaran referensi kunci asing.
4. Berkas aset statis frontend (`index.html`, `style.css`, `app.js`, `vendor/vue.global.prod.js`) tersedia di direktori `frontend/`.

### 6.2 Kriteria Penangguhan (*Suspension Criteria*)
- Pengujian dihentikan sementara apabila `GET /api/health` gagal mengembalikan status `connected`, artefak `churn_model.pth` korup, atau terjadi kegagalan migrasi skema DDL yang memblokir proses *seeding* awal.

### 6.3 Kriteria Keluar & Kelulusan Rilis (*Exit Criteria*)
1. **100% kelulusan suite otomatis `pytest`** (`27 / 27` item pengujian lulus tanpa *error* atau *skipped*).
2. **100% ketertelusuran kebutuhan:** Seluruh kebutuhan fungsional (`FR-01`..`FR-14`) dan non-fungsional (`NFR-01`..`NFR-08`) terpetakan serta terverifikasi oleh minimal satu kasus uji di `TC-01`..`TC-38`.
3. **Nol cacat kritis/tinggi terbuka:** Tidak ada temuan bug berstatus terbuka dengan tingkat keparahan *Critical* atau *High*; temuan *Low* pada antarmuka telah diperbaiki dan batasan desain telah didokumentasikan secara transparan di `bug-report.md`.
4. **Target latensi terpenuhi:** Waktu respons *p95* `POST /api/predict` `< 150 ms` dan `GET /api/dashboard/summary` `< 100 ms`.
5. **Verifikasi visual 6 layar selesai:** Seluruh layar operasional tervalidasi pada peramban desktop tanpa galat runtime maupun ketidaksesuaian angka KPI.

---

## 7. Jadwal dan Artefak Serah Terima QA

| Artefak QA | Lokasi Berkas | Fungsi Utama |
| :--- | :--- | :--- |
| **Strategi & Rencana Uji** | `docs/06-qa/test-strategy-dan-plan.md` | Pedoman pendekatan, ruang lingkup, lingkungan, dan kriteria kelulusan |
| **Spesifikasi Kasus Uji** | `docs/06-qa/test-case.md` | Rincian 38 kasus uji (`TC-01`..`TC-38`) beserta data uji dan hasil aktual |
| **Matriks Ketertelusuran (RTM)** | `docs/06-qa/requirements-traceability-matrix.md` | Pemetaan dua arah `FR`/`NFR` &harr; `US` &harr; fungsi `pytest` &harr; `TC` |
| **Laporan Temuan & Batasan** | `docs/06-qa/bug-report.md` | Dokumentasi `BUG-01`..`BUG-04` beserta akar masalah dan status penyelesaian |
| **Laporan Eksekusi Uji** | `docs/06-qa/test-execution-report.md` | Bukti hasil eksekusi `pytest`, benchmark latensi, verifikasi UI, dan keputusan rilis |
| **Daftar Periksa UAT** | `docs/06-qa/uat-checklist.md` | Skenario penerimaan pengguna bisnis untuk tiga persona operasional |
