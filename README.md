# RetainOps — Telco Customer Retention & Churn Operations Platform

Platform operasional web untuk memprioritaskan intervensi retensi pelanggan telekomunikasi berbasis model **PyTorch (`churn_model.pth`)**, manajemen siklus kasus retensi berstatus (*state-machine*), kontrol akses tiga peran (**RBAC**), serta jejak audit penuh di atas **FastAPI**, **SQLite**, dan **Vue.js 3**.

![Python 3.12](https://img.shields.io/badge/Python-3.12-111315?style=flat-square)
![FastAPI](https://img.shields.io/badge/FastAPI-REST_API-009688?style=flat-square)
![PyTorch](https://img.shields.io/badge/PyTorch-.pth_Inference-FF4F00?style=flat-square)
![Vue 3](https://img.shields.io/badge/Vue.js-3.5-111315?style=flat-square)
![SQLite](https://img.shields.io/badge/SQLite-3NF_Schema-4A505C?style=flat-square)
![Tests](https://img.shields.io/badge/Pytest-27_Passed-0B6938?style=flat-square)
![License: MIT](https://img.shields.io/badge/License-MIT-111315?style=flat-square)

---

## Masalah Bisnis & Solusi

Operator telekomunikasi menghadapi kehilangan pendapatan berulang (*Monthly Recurring Revenue* / MRR) akibat pelanggan berhenti berlangganan (*churn*), sementara tim retensi memiliki kapasitas kontak harian terbatas dan sering terlambat mengidentifikasi pelanggan berisiko tinggi.

**RetainOps** mengubah model klasifikasi churn dari sekadar eksperimen notebook menjadi sistem kerja operasional terpadu:
1. **Kuantifikasi Eksposur Pendapatan:** Menghitung probabilitas churn per pelanggan sekaligus memetakan total MRR yang terekspos pada segmen risiko Tinggi, Sedang, dan Rendah.
2. **Transparansi Faktor & Rekomendasi Penawaran:** Menampilkan 3 kontribusi fitur paling berpengaruh serta rekomendasi paket intervensi (konversi kontrak tahunan, bundel *Tech Support*, atau insentif *Auto-Debit*).
3. **Alur Kerja Kasus Retensi Teraudit:** Mengawal tindak lanjut pelanggan melalui siklus status yang divalidasi ketat (`Open` &rarr; `Contacted` &rarr; `Offer Sent` &rarr; `Retained` / `Churned`) dengan kontrol hak akses berbasis peran dan pencatatan log audit.

---

## Fitur Utama

- **Autentikasi & 3 Peran RBAC:** Hak akses terpisah untuk *Retention Specialist* (`agent`), *Retention Team Lead* (`lead`), dan *System Administrator* (`admin`) menggunakan hash password `PBKDF2-HMAC-SHA256` (200.000 iterasi) dan token sesi bertanda tangan `HMAC-SHA256`.
- **Dashboard Eksekutif & Strip Eksposur MRR:** Pemantauan KPI langsung meliputi jumlah akun risiko tinggi, eksposur MRR bulanan, tingkat keberhasilan retensi, distribusi kasus, dan metrik validasi model (`ROC-AUC 0.8418`, `Recall 78.34%`).
- **Direktori & Antrean Prioritas Pelanggan:** Pencarian kode/nama, filter segmen risiko dan jenis kontrak, pengurutan otomatis dari skor risiko tertinggi, registrasi pelanggan baru, serta ekspor antrean ke CSV.
- **Manajemen Siklus Kasus Retensi:** Tampilan *master-detail* dengan validasi *state machine* (mencegah lompatan status tidak sah atau duplikasi kasus aktif), penugasan petugas, dan linimasa riwayat catatan interaksi.
- **Simulasi Skor Tunggal & Pemrosesan Batch CSV:** Evaluasi skenario *what-if* untuk 19 atribut pelanggan maupun unggah massal hingga 500 baris CSV sekaligus (mode simulasi atau simpan ke direktori).
- **Log Audit & Manajemen Staf:** Pencatatan otomatis aktivitas login, prediksi, impor/ekspor CSV, perubahan kasus, serta aktivasi/penonaktifan akun pengguna.

---

## Tampilan Antarmuka

Antarmuka dirancang mengikuti sistem desain **Swiss Typographic Grid** (permukaan putih `#FFFFFF` & netral `#F7F7F8`, garis struktur `1px`, angka tabular, dan aksen tunggal *International Orange* `#FF4F00` berstandar kontras WCAG AA).

### 1. Halaman Autentikasi & Akun Demo
![Halaman Login RetainOps](docs/assets/01-login.png)

### 2. Dashboard Ringkasan KPI & Distribusi Eksposur MRR
![Dashboard Operasional RetainOps](docs/assets/02-dashboard.png)

### 3. Antrean Prioritas Risiko Pelanggan
![Antrean Pelanggan RetainOps](docs/assets/03-customer-queue.png)

### 4. Manajemen Siklus Kasus Retensi (Master-Detail)
![Kasus Retensi RetainOps](docs/assets/04-retention-cases.png)

---

## Tech Stack & Alasan Pemilihan

| Lapisan | Teknologi | Alasan Pemilihan |
| :--- | :--- | :--- |
| **Machine Learning** | PyTorch (`churn_model.pth`) | Menyimpan bobot linear, parameter `StandardScaler`, dan kategori `OneHotEncoder` dalam satu artefak `.pth` sehingga runtime produksi bebas dari dependensi `scikit-learn`. |
| **Backend & API** | FastAPI + Pydantic v2 + Uvicorn | Validasi skema input ketat (HTTP `422`), dokumentasi OpenAPI otomatis (`/docs`), dan struktur *app factory* yang bersih untuk pengujian terisolasi. |
| **Database** | SQLite (Skema 3NF, 6 Tabel) | Relasional penuh dengan `FOREIGN KEY` dan `CHECK` constraints tanpa beban instalasi server DB eksternal saat evaluasi lokal atau kontainer. |
| **Frontend** | Vue.js 3 + Swiss Grid CSS | Reaktif dan modular tanpa langkah *build* Node.js/bundler, menjamin proyek langsung berjalan di mesin mana pun hanya dengan Python atau Docker. |
| **QA & DevOps** | Pytest + Docker + GitHub Actions | 27 pengujian otomatis terisolasi (`tmp_path`), kontainerisasi satu perintah, dan pipeline CI pada setiap *push* / *pull request*. |

---

## Arsitektur Sistem

```mermaid
flowchart LR
    subgraph Client["Presentation Layer (Browser)"]
        UI["Vue.js 3 SPA (Swiss Grid UI)"]
    end

    subgraph Server["Application Layer (FastAPI)"]
        AUTH["Security & RBAC Guard (PBKDF2 + HMAC Token)"]
        SVC["Domain Services (Case State Machine, CSV Batch, KPI)"]
        INF["ChurnModel Service (Manual Scaling + OHE + PyTorch)"]
        REPO["SQLite Repository Layer (Parameterized SQL)"]
    end

    subgraph Storage["Data & Artifact Layer"]
        DB[("SQLite 3NF (6 Tabel)")]
        PTH[["churn_model.pth"]]
    end

    UI -- "REST JSON / Bearer Token" --> AUTH
    AUTH --> SVC
    SVC --> INF
    SVC --> REPO
    INF --> PTH
    REPO --> DB
```

Seluruh artefak analisis, desain, SDLC, panduan implementasi, dan pengujian terdokumentasi lengkap pada **[Indeks Dokumentasi (`docs/00-index.md`)](docs/00-index.md)**.

---

## Cara Menjalankan di Localhost

### Opsi A — Python Lokal (Direkomendasikan untuk Evaluasi Cepat)

1. **Prasyarat:** Python `3.10+` (teruji pada Python `3.12`). Tidak membutuhkan Node.js atau server database terpisah.
2. **Instalasi dependensi:**
   ```bash
   cd backend
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS / Linux:
   # source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. **(Opsional) Konfigurasi & Seed Ulang Database:**
   Salin `.env.example` menjadi `.env` bila ingin menyesuaikan variabel lingkungan. Saat server pertama kali dijalankan dengan `AUTO_SEED=true` (default), database SQLite `backend/data/retainops.db` otomatis dibuat dan diisi 3 akun staf, 30 pelanggan sintetis terskor, dan 8 kasus retensi. Untuk mereset data kapan saja:
   ```bash
   python -m app.seed
   ```
4. **Jalankan server:**
   ```bash
   python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
5. **Akses aplikasi:**
   - Aplikasi Web: `http://127.0.0.1:8000`
   - Swagger OpenAPI: `http://127.0.0.1:8000/docs`

### Opsi B — Docker / Docker Compose

```bash
docker compose up --build
```

### Akun Demo (Lingkungan Lokal)

Halaman login menyediakan tombol **Isi Cepat Akun Demo**, atau masuk manual dengan kredensial berikut:

| Peran | Username | Password | Hak Akses Utama |
| :--- | :--- | :--- | :--- |
| **Retention Specialist** | `agent` | `AgentRetensi!2026` | Dashboard, antrean risiko, simulasi skor, CSV mode simulasi, kelola kasus milik sendiri |
| **Retention Team Lead** | `lead` | `LeadRetensi!2026` | Semua akses `agent` + tambah pelanggan, simpan impor CSV, alihkan/buka ulang kasus, log audit |
| **System Administrator** | `admin` | `AdminRetensi!2026` | Akses penuh seluruh modul + pembuatan & penonaktifan akun staf |

---

## Menjalankan Pengujian Otomatis

```bash
cd backend
python -m pytest -v
```

Suite pengujian (`27 passed`) menjalankan database SQLite sementara per fungsi uji untuk memverifikasi hash password, token sesi, inferensi model `.pth`, pembatasan RBAC (`401`/`403`), validasi batas input (`422`), alur CSV batch, serta aturan transisi status kasus retensi (`409`).

---

## Struktur Folder

```text
.
├── backend/
│   ├── app/
│   │   ├── config.py          # Konfigurasi environment variable
│   │   ├── db.py              # Skema DDL SQLite 3NF (6 tabel) & koneksi
│   │   ├── security.py        # Hash PBKDF2-HMAC-SHA256 & token sesi HMAC
│   │   ├── model_service.py   # Inferensi PyTorch (.pth) & aturan rekomendasi retensi
│   │   ├── repositories.py    # Query SQLite terparameterisasi
│   │   ├── services.py        # State machine kasus, pemrosesan CSV, agregasi KPI
│   │   ├── schemas.py         # Kontrak validasi Pydantic v2
│   │   ├── seed.py            # CLI seed data realistis & generator template CSV
│   │   └── main.py            # App factory FastAPI & endpoint RBAC
│   ├── model/                 # Artefak churn_model.pth & metrics.json
│   ├── sample_data/           # File contoh sample_batch_customers.csv
│   ├── tests/                 # 27 pengujian unit & integrasi (pytest)
│   ├── train_model.py         # Pipeline pelatihan ulang model PyTorch
│   └── requirements.txt
├── frontend/
│   ├── index.html             # Struktur SPA 6 modul operasional
│   ├── style.css              # Design system Swiss Grid + International Orange
│   ├── app.js                 # State & integrasi REST API (Vue 3 Composition API)
│   └── vendor/                # Runtime lokal Vue 3 (tanpa ketergantungan CDN)
├── docs/
│   ├── 00-index.md            # Peta navigasi dokumentasi berdasarkan peran
│   ├── 01-product/            # PRD, BRD Ringkas, Stakeholder & Persona
│   ├── 02-analysis/           # FR/NFR (MoSCoW), User Stories, Use Case, BPMN/Flow, DFD
│   ├── 03-design/             # ERD 3NF, UML (Class, Sequence, Activity, State, Deployment), API, UI/UX
│   ├── 04-sdlc/               # Metodologi SDLC, Roadmap & Sprint, Risk Register, 4 ADR
│   ├── 05-implementation/     # Panduan Instalasi, Konfigurasi, Deployment, Pengguna, Seed, Troubleshooting
│   ├── 06-qa/                 # Test Plan, 38 Test Case, RTM, Bug Report, Test Execution Report, UAT
│   ├── assets/                # Screenshot aplikasi hasil eksekusi nyata
│   └── CHANGELOG_PERBAIKAN.md
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── .github/workflows/ci.yml
└── LICENSE
```

---

## Peran yang Ditunjukkan

Repositori ini dirancang untuk mendemonstrasikan kompetensi lintas fungsi secara nyata dan saling tertelusur:

| Peran | Kompetensi & Artefak Kunci di Repositori |
| :--- | :--- |
| **System Analyst** | Perumusan [PRD](docs/01-product/prd.md), [BRD & KPI](docs/01-product/brd-ringkas.md), [Persona](docs/01-product/stakeholder-dan-persona.md), spesifikasi [FR/NFR MoSCoW](docs/02-analysis/kebutuhan-fungsional-nonfungsional.md), [User Stories Given/When/Then](docs/02-analysis/user-stories-dan-acceptance-criteria.md), [Use Case](docs/02-analysis/use-case.md), [Proses Bisnis As-Is vs To-Be](docs/02-analysis/business-process.md), [DFD Level 0–2](docs/02-analysis/dfd.md), [ERD 3NF & Kamus Data](docs/03-design/erd.md), paket lengkap [Diagram UML](docs/03-design/uml-class-diagram.md), [Spesifikasi REST API](docs/03-design/api-specification.md), serta [SDLC & ADR](docs/04-sdlc/sdlc-dan-metodologi.md). |
| **Software Implementor** | Arsitektur berlapis (`config` &rarr; `db` &rarr; `repositories` &rarr; `services` &rarr; `main`), integrasi model `.pth`, autentikasi RBAC, desain antarmuka [Swiss Design System](docs/03-design/ui-ux/design-system.md), kontainerisasi Docker, serta dokumentasi operasional lengkap: [Instalasi](docs/05-implementation/panduan-instalasi.md), [Konfigurasi](docs/05-implementation/panduan-konfigurasi.md), [Deployment](docs/05-implementation/panduan-deployment.md), [Panduan Pengguna](docs/05-implementation/panduan-pengguna.md), [Migrasi & Seed Data](docs/05-implementation/data-migration-seed.md), dan [Troubleshooting](docs/05-implementation/troubleshooting.md). |
| **Quality Assurance (QA)** | Penyusunan [Test Strategy & Plan](docs/06-qa/test-strategy-dan-plan.md), [38 Test Case Terstruktur](docs/06-qa/test-case.md) (positif, negatif, boundary, RBAC, state machine), [Requirements Traceability Matrix](docs/06-qa/requirements-traceability-matrix.md), [Bug Report](docs/06-qa/bug-report.md), [Test Execution Report](docs/06-qa/test-execution-report.md) berbasis eksekusi `pytest` & benchmark latensi nyata, serta [UAT Checklist](docs/06-qa/uat-checklist.md). |

---

## Roadmap Pengembangan Lanjutan

- Integrasi penjadwalan sinkronisasi tagihan harian otomatis dari sistem *billing* eksternal melalui *webhook* terautentikasi.
- Pemantauan *data drift* distribusi fitur bulanan untuk memberi sinyal kebutuhan *retraining* model.
- Dukungan migrasi skema ke PostgreSQL untuk skenario konkurensi multi-cabang skala besar.

---

## Lisensi

Didistribusikan di bawah lisensi **MIT** — lihat berkas [LICENSE](LICENSE). Pelatihan model menggunakan dataset publik *IBM Telco Customer Churn* sesuai ketentuan lisensi penyedia data; seluruh profil pelanggan di database aplikasi merupakan data sintetis untuk keperluan demonstrasi.
