# SDLC & Metodologi Pengembangan RetainOps

Dokumen ini menetapkan kerangka kerja siklus hidup pengembangan perangkat lunak (*Software Development Life Cycle* / SDLC) yang diterapkan pada **RetainOps — Telco Customer Retention & Churn Operations Platform**. Karena sistem menggabungkan pemodelan prediktif *machine learning* (`PyTorch`) dengan aplikasi operasional transaksi berstatus (*FastAPI*, *SQLite 3NF*, *Vue.js 3*), pengembangan dijalankan menggunakan metodologi hibrida **CRISP-DM** (*Cross-Industry Standard Process for Data Mining*) dan **Agile-Scrum**.

---

## 1. Pemilihan Metodologi Hibrida: CRISP-DM + Agile-Scrum

Pengembangan platform operasional berbasis *machine learning* memiliki dua karakteristik pekerjaan yang berbeda:
1. **Eksplorasi & Pemodelan Data (Deterministik-Empiris):** Membutuhkan pemahaman distribusi data historis pelanggan telekomunikasi, pembersihan nilai kosong pada `TotalCharges`, penyeimbangan kelas (*class imbalance*), serta evaluasi metrik pemeringkatan probabilitas (`ROC-AUC` dan `Recall`). Siklus ini paling tepat dikelola menggunakan **CRISP-DM**.
2. **Rekayasa Aplikasi & Alur Kerja Bisnis (Inkremental-Iteratif):** Membutuhkan pembangunan skema relasional 3NF, autentikasi RBAC tiga peran, mesin status (*state machine*) siklus kasus retensi, antarmuka pengguna, serta pengujian regresi otomatis. Siklus ini paling efektif dieksekusi dengan **Agile-Scrum** berbasis *sprint* pendek yang menghasilkan inkremen perangkat lunak teruji.

### Alasan Kesesuaian dengan RetainOps

| Tantangan Rekayasa RetainOps | Peran CRISP-DM | Peran Agile-Scrum |
| :--- | :--- | :--- |
| **Kesenjangan antara eksperimen model dan sistem produksi** | Menetapkan kontrak prapemrosesan fitur (3 numerik + 16 kategorikal menjadi 30 fitur) dan membekukannya ke artefak mandiri `churn_model.pth`. | Mengemas artefak `.pth` ke dalam layanan inferensi `ChurnModel` (`backend/app/model_service.py`) yang bebas dari dependensi runtime `scikit-learn`. |
| **Penyelarasan skor probabilitas dengan tindakan bisnis** | Menentukan ambang batas risiko (`< 0.35` Rendah, `0.35–<0.65` Sedang, `>= 0.65` Tinggi) dan optimasi `Recall` (`78,34%` pada data uji) agar akun berisiko tidak terlewat. | Menerjemahkan skor dan profil pelanggan ke aturan rekomendasi penawaran (`recommend_offer`) serta alur kasus retensi (`Open` &rarr; `Contacted` &rarr; `Offer Sent` &rarr; `Retained` / `Churned`). |
| **Kebutuhan kontrol akses & auditabilitas B2B** | Memastikan setiap prediksi menyimpan *snapshot* atribut masukan dan faktor kontribusi linear (`top_factors_json`). | Mengimplementasikan autentikasi `PBKDF2-HMAC-SHA256`, sesi `HMAC-SHA256`, otorisasi tiga peran (`agent`, `lead`, `admin`), dan pencatatan `audit_logs` di setiap transaksi. |
| **Pengendalian mutu dan pencegahan regresi** | Menjaga reprodusibilitas pelatihan dengan `SEED = 42` dan pencatatan metrik ke `metrics.json` (`NFR-07`). | Menjalankan 27 pengujian otomatis `pytest` di database SQLite sementara (`tmp_path`) pada setiap iterasi dan pipeline GitHub Actions CI (`NFR-08`). |

---

## 2. Alur Fase Pengembangan Terintegrasi

Diagram berikut menggambarkan bagaimana enam fase **CRISP-DM** beririsan dan mengalir langsung ke dalam empat siklus **Sprint Agile-Scrum** hingga deployment operasional.

```mermaid
flowchart TD
    subgraph CRISPDM["Siklus Pemodelan ML (CRISP-DM)"]
        C1["1. Business Understanding (Eksposur MRR & Target Recall)"]
        C2["2. Data Understanding (19 Atribut Pelanggan Telco)"]
        C3["3. Data Preparation (StandardScaler + OneHotEncoder 30 Fitur)"]
        C4["4. Modeling (PyTorch Logistic Regression L-BFGS, C=1.0, Balanced)"]
        C5["5. Evaluation (Test ROC-AUC 0.8418, Recall 78.34%)"]
        C6["6. Artifact Freeze (churn_model.pth + metrics.json)"]
    end

    subgraph SCRUM["Siklus Rekayasa Aplikasi (Agile-Scrum)"]
        S0["Product Backlog (FR-01..FR-14, NFR-01..NFR-08, US-01..US-12)"]
        S1["Sprint 1: Pipeline ML & Layanan Inferensi PyTorch"]
        S2["Sprint 2: Database SQLite 3NF, Keamanan PBKDF2/HMAC & RBAC"]
        S3["Sprint 3: Antrean Risiko, State Machine Kasus & Batch CSV"]
        S4["Sprint 4: UI Swiss Grid Vue 3, 27 Tes Pytest, Docker & CI"]
    end

    subgraph OPS["Operasional & Pemantauan"]
        O1["Rilis Produksi / Kontainer Docker (Port 8000)"]
        O2["Audit Operasional & Evaluasi Ulang Berkala (train_model.py)"]
    end

    C1 --> C2 --> C3 --> C4 --> C5
    C5 -- "Belum Memenuhi Target" --> C3
    C5 -- "Valid" --> C6

    C1 --> S0
    C6 --> S1
    S0 --> S1 --> S2 --> S3 --> S4 --> O1 --> O2
    O2 -- "Pembaruan Data Historis" --> C2
```

---

## 3. Rincian Fase dan Praktik Rekayasa

### Fase A — Perumusan Produk & Analisis Sistem (*Discovery & Analysis*)
- Mengidentifikasi akar permasalahan kehilangan *Monthly Recurring Revenue* (MRR) pada operator telekomunikasi dan keterbatasan kapasitas kontak harian tim retensi.
- Menetapkan tiga persona operasional (*Retention Specialist* `agent`, *Retention Team Lead* `lead`, *System Administrator* `admin`).
- Merumuskan 14 Kebutuhan Fungsional (`FR-01` s.d. `FR-14`) dengan skala prioritas *MoSCoW*, 8 Kebutuhan Non-Fungsional (`NFR-01` s.d. `NFR-08`), serta 12 *User Stories* (`US-01` s.d. `US-12`).

### Fase B — Siklus Data & Pelatihan Model (*CRISP-DM Track*)
- **Pembersihan Data:** Mengonversi `TotalCharges` menjadi numerik (nilai kosong diisi `0`), menghapus `customerID`, memetakan `SeniorCitizen` (`0`/`1` &rarr; `No`/`Yes`), dan memetakan target `Churn` (`No`/`Yes` &rarr; `0`/`1`).
- **Pembagian & Transformasi:** Membagi dataset secara *stratified* 80% data latih (`n = 5.634`) dan 20% data uji (`n = 1.409`) dengan `random_state = 42`. Menerapkan `StandardScaler` pada 3 kolom numerik (`tenure`, `MonthlyCharges`, `TotalCharges`) dan `OneHotEncoder(drop="first")` pada 16 kolom kategorikal sehingga menghasilkan 30 fitur pasca-transformasi.
- **Pelatihan & Pembobotan Kelas:** Melatih model `torch.nn.Linear(30, 1)` menggunakan optimizer `L-BFGS` (`lr=1.0`, `max_iter=500`, `strong_wolfe`), regularisasi L2 setara `C = 1.0`, serta pembobotan sampel `class_weight='balanced'` untuk menekan risiko *false negative* pada pelanggan yang akan berhenti.
- **Serialisasi Mandiri:** Menyimpan `state_dict`, `scaler_mean`, `scaler_scale`, daftar `categories`, `feature_names`, `metrics`, dan `hyperparameters` ke dalam satu berkas `backend/model/churn_model.pth`.

### Fase C — Perancangan Arsitektur & Desain Teknis (*System Design*)
- Merancang skema database relasional SQLite dalam bentuk normal ketiga (**3NF**) yang terdiri atas 6 tabel (`users`, `customers`, `churn_assessments`, `retention_cases`, `case_notes`, `audit_logs`) lengkap dengan `PRAGMA foreign_keys = ON` dan `CHECK` constraints.
- Mendokumentasikan empat keputusan arsitektur kunci dalam format *Architecture Decision Record* (`ADR-0001` s.d. `ADR-0004`).
- Merancang kontrak REST API berbasis Pydantic v2 serta sistem desain antarmuka **Swiss (International Typographic Style)** yang mengutamakan keterbacaan tabel kepadatan tinggi, angka tabular, dan kontras warna berstandar WCAG AA.

### Fase D — Implementasi Iteratif & Pengujian Otomatis (*Scrum Sprints & QA*)
- Menerapkan pola arsitektur berlapis di `backend/app/`: konfigurasi (`config.py`), skema & koneksi DB (`db.py`), kriptografi sesi (`security.py`), inferensi ML (`model_service.py`), repositori SQL terparameterisasi (`repositories.py`), layanan domain & *state machine* (`services.py`), kontrak skema (`schemas.py`), seeder deterministik (`seed.py`), dan *application factory* FastAPI (`main.py`).
- Membangun SPA reaktif di `frontend/` (`index.html`, `style.css`, `app.js`, `vendor/vue.global.prod.js`) yang mencakup 6 modul kerja.
- Memverifikasi seluruh alur bisnis dan batas nilai melalui 27 fungsi pengujian otomatis `pytest` (`backend/tests/test_api.py`) serta pengukuran latensi endpoint.

### Fase E — Kontainerisasi, Otomasi CI & Kesiapan Operasional (*Release & Operations*)
- Menyediakan `Dockerfile` berbasis `python:3.12-slim` dengan instalasi PyTorch CPU ringan, `docker-compose.yml` dengan volume persisten `retainops_data`, serta pipeline `.github/workflows/ci.yml` yang menjalankan suite `pytest` otomatis pada setiap *push* dan *pull request*.

---

## 4. Pemetaan Fase SDLC ke Artefak Konkret di Repositori

Tabel berikut memetakan setiap tahapan SDLC ke berkas nyata di dalam repositori RetainOps untuk memastikan ketertelusuran penuh (*end-to-end traceability*).

| Fase SDLC | Fokus Kegiatan | Artefak Kode & Konfigurasi | Artefak Dokumentasi |
| :--- | :--- | :--- | :--- |
| **1. Inisiasi & Kebutuhan Produk** | Definisi masalah MRR, target KPI bisnis, ruang lingkup fitur, dan profil pengguna | — | `docs/01-product/prd.md`, `docs/01-product/brd-ringkas.md`, `docs/01-product/stakeholder-dan-persona.md` |
| **2. Analisis Sistem** | Spesifikasi `FR-01`..`FR-14`, `NFR-01`..`NFR-08`, *User Stories* `US-01`..`US-12`, Use Case, proses bisnis, dan DFD | — | `docs/02-analysis/kebutuhan-fungsional-nonfungsional.md`, `docs/02-analysis/user-stories-dan-acceptance-criteria.md`, `docs/02-analysis/use-case.md`, `docs/02-analysis/business-process.md`, `docs/02-analysis/dfd.md` |
| **3. Siklus ML (CRISP-DM)** | Prapemrosesan dataset, pelatihan PyTorch L-BFGS, evaluasi metrik, pembekuan checkpoint `.pth` | `backend/train_model.py`, `backend/model/churn_model.pth`, `backend/model/metrics.json`, `backend/app/model_service.py` | `docs/04-sdlc/adr/0001-pytorch-pth-tanpa-sklearn-runtime.md` |
| **4. Desain Arsitektur, Data & UI/UX** | Skema SQLite 3NF, pemodelan UML, kontrak REST API, ADR, dan sistem desain Swiss Grid | `backend/app/db.py`, `backend/app/schemas.py`, `frontend/style.css` | `docs/03-design/erd.md`, `docs/03-design/uml-*.md`, `docs/03-design/api-specification.md`, `docs/03-design/ui-ux/*.md`, `docs/04-sdlc/adr/0001..0004` |
| **5. Implementasi Backend & Frontend** | Layanan domain, keamanan RBAC, *state machine* kasus, batch CSV, seeder data, dan SPA Vue 3 | `backend/app/config.py`, `backend/app/security.py`, `backend/app/repositories.py`, `backend/app/services.py`, `backend/app/seed.py`, `backend/app/main.py`, `frontend/index.html`, `frontend/app.js` | `docs/05-implementation/panduan-instalasi.md`, `docs/05-implementation/panduan-konfigurasi.md`, `docs/05-implementation/panduan-pengguna.md`, `docs/05-implementation/data-migration-seed.md` |
| **6. Pengujian & Jaminan Mutu (QA)** | Unit test, uji integrasi API, validasi RBAC, uji batas input, benchmark latensi, dan UAT | `backend/tests/conftest.py`, `backend/tests/test_api.py` | `docs/06-qa/test-strategy-dan-plan.md`, `docs/06-qa/test-case.md`, `docs/06-qa/requirements-traceability-matrix.md`, `docs/06-qa/bug-report.md`, `docs/06-qa/test-execution-report.md`, `docs/06-qa/uat-checklist.md` |
| **7. Deployment, CI & Pemeliharaan** | Kontainerisasi, orkestrasi volume, pipeline CI GitHub Actions, mitigasi risiko, dan penanganan insiden | `Dockerfile`, `docker-compose.yml`, `.env.example`, `.github/workflows/ci.yml` | `docs/04-sdlc/risk-register.md`, `docs/05-implementation/panduan-deployment.md`, `docs/05-implementation/troubleshooting.md` |

---

## 5. Tata Kelola Kualitas & Kontrol Perubahan

1. **Isolasi Konfigurasi & Lingkungan:** Seluruh parameter sensitif dan operasional (`SECRET_KEY`, `DATABASE_PATH`, `MODEL_PATH`, `TOKEN_TTL_HOURS`, `MAX_BATCH_ROWS`, `CORS_ORIGINS`, `AUTO_SEED`) dikelola melalui `Settings` (`backend/app/config.py`) sehingga kode aplikasi tidak perlu diubah saat berpindah dari mesin pengembang ke lingkungan pengujian maupun kontainer produksi.
2. **Pola *Application Factory*:** Fungsi `create_app(custom_settings)` pada `backend/app/main.py` memungkinkan pembuatan instans aplikasi terisolasi dengan berkas SQLite unik di setiap fungsi pengujian (`tmp_path`), mencegah kebocoran status antar-tes.
3. **Ketertelusuran Persyaratan (*Traceability*):** Setiap item pada *Product Backlog* memiliki kode identifikasi tetap (`FR-*`, `NFR-*`, `US-*`) yang dihubungkan langsung ke skenario pengujian dan matriks ketertelusuran pada folder `docs/06-qa/`.
