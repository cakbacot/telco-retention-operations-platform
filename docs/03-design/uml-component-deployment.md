# UML Component & Deployment Diagram

Dokumen ini memetakan arsitektur komponen perangkat lunak internal serta topologi deployment **RetainOps — Telco Customer Retention & Churn Operations Platform** pada tiga lingkungan eksekusi nyata: **Localhost Python Runtime**, **Docker & Docker Compose**, dan **GitHub Actions Continuous Integration (CI)**.

Keterkaitan kebutuhan sistem:
- **Kebutuhan Non-Fungsional**: `NFR-01` (Performa latensi lokal), `NFR-04` (Portabilitas tanpa Node.js build & dukungan Docker Compose), `NFR-07` (Artefak mandiri `.pth`), `NFR-08` (Modularitas lapisan kode & uji otomatis CI)

---

## 1. Diagram Komponen Perangkat Lunak (Component Diagram)

RetainOps dirancang sebagai *modular monolith* yang menyajikan antarmuka SPA Vue.js 3 dan REST API dari satu proses ASGI FastAPI, sehingga menghilangkan kerumitan *cross-origin deployment* maupun ketergantungan *bundler* Node.js saat dijalankan secara lokal atau di dalam kontainer.

```mermaid
flowchart TB
    subgraph ClientTier["Lapisan Klien (Web Browser)"]
        HTML["index.html + style.css (Swiss Typographic Grid UI)"]
        VueLib["vendor/vue.global.prod.js (Vue.js 3 Runtime Lokal)"]
        AppJS["app.js (State Reaktif, Fetch Client & Filter RBAC)"]
        LocalStore[("Browser localStorage: retainops_access_token")]
        HTML --> AppJS
        VueLib --> AppJS
        AppJS <--> LocalStore
    end

    subgraph BackendTier["Lapisan Aplikasi Backend (FastAPI — backend/app/)"]
        MainAPI["main.py (create_app Factory, StaticFiles & REST Endpoints)"]
        AuthDep["Auth & RBAC Dependencies (get_current_user, require_roles)"]
        SecMod["security.py (PBKDF2-HMAC-SHA256 & HMAC-SHA256 Token)"]
        SchemasMod["schemas.py (Kontrak Validasi Pydantic v2)"]
        SvcMod["services.py (State Machine Kasus, CSV Batch & KPI Aggregator)"]
        ModelMod["model_service.py (ChurnModel, risk_category & recommend_offer)"]
        RepoMod["repositories.py (Parameterized SQL & CTE Risk Queue)"]
        DBMod["db.py (DDL 3NF, Foreign Keys & Transaction Context Manager)"]
        SeedMod["seed.py (Seeder Deterministik 3 User, 30 Pelanggan, 8 Kasus)"]
        CfgMod["config.py (Settings Frozen Dataclass)"]

        MainAPI --> CfgMod
        MainAPI --> AuthDep
        MainAPI --> SchemasMod
        MainAPI --> SvcMod
        MainAPI --> RepoMod
        MainAPI --> SeedMod
        AuthDep --> SecMod
        AuthDep --> RepoMod
        SvcMod --> ModelMod
        SvcMod --> RepoMod
        SvcMod --> SchemasMod
        SeedMod --> ModelMod
        SeedMod --> RepoMod
        SeedMod --> SecMod
        RepoMod --> DBMod
    end

    subgraph StorageTier["Lapisan Penyimpanan & Artefak Persisten"]
        PthFile[("backend/model/churn_model.pth (PyTorch Linear + Scaler + OHE)")]
        MetricsFile[("backend/model/metrics.json (Metrik Evaluasi Train/Test)")]
        SQLiteDB[("backend/data/retainops.db (SQLite 3NF — 6 Tabel, 5 Indeks)")]
        SampleCSV[("backend/sample_data/sample_batch_customers.csv")]
    end

    subgraph OfflineTraining["Pipeline Pelatihan Offline"]
        TrainPy["backend/train_model.py (L-BFGS, C=1.0, seed=42)"]
        TrainPy --> PthFile
        TrainPy --> MetricsFile
    end

    HTML <-- "GET / & GET /static/*" --> MainAPI
    AppJS <-- "JSON / CSV over HTTP (/api/*)" --> MainAPI
    ModelMod <-- "torch.load(weights_only=True)" --> PthFile
    DBMod <--> SQLiteDB
    SeedMod --> SampleCSV
    MainAPI --> SampleCSV
```

---

## 2. Tanggung Jawab Antarmuka Tiap Komponen

| Komponen | Lokasi Berkas | Antarmuka yang Disediakan | Ketergantungan Utama |
| :--- | :--- | :--- | :--- |
| **Vue 3 SPA Frontend** | `frontend/index.html`, `frontend/app.js`, `frontend/style.css` | 6 tampilan operasional responsif berbasis Swiss Grid, penyimpanan token sesi, pembungkus HTTP `apiFetch()`, unduh Blob CSV. | `frontend/vendor/vue.global.prod.js` (disajikan lokal tanpa CDN eksternal). |
| **API & Static Host** | `backend/app/main.py` | 18 endpoint `/api/*`, `GET /` (`FileResponse`), `/static` (`StaticFiles`), manajemen siklus hidup `lifespan`. | `FastAPI`, `CORSMiddleware`, seluruh modul internal `app.*`. |
| **Security & RBAC** | `backend/app/security.py`, `main.py` | Hashing password `PBKDF2` (200.000 iterasi), tanda tangan token `HMAC-SHA256`, guard `get_current_user` & `require_roles`. | Pustaka standar Python (`hashlib`, `hmac`, `secrets`, `base64`, `time`). |
| **Business Services** | `backend/app/services.py` | Mesin transisi kasus retensi, pemrosesan batch CSV atomik, ekspor CSV terfilter, kalkulasi ringkasan KPI & eksposur MRR. | `model_service.py`, `repositories.py`, `schemas.py`. |
| **PyTorch Inference Engine** | `backend/app/model_service.py` | Pemuatan artefak `.pth` ke CPU, standardisasi numerik, *one-hot encoding*, prediksi probabilitas sigmoid, ekstraksi 3 faktor linear terbesar, aturan rekomendasi penawaran. | `torch` (CPU wheel), `backend/model/churn_model.pth`. |
| **SQLite Repository & DB** | `backend/app/repositories.py`, `backend/app/db.py` | Transaksi koneksi SQLite dengan `PRAGMA foreign_keys = ON`, query CTE skor pelanggan terbaru, pencatatan `audit_logs`. | Pustaka standar Python `sqlite3`, berkas `backend/data/retainops.db`. |

---

## 3. Diagram Topologi Deployment (Deployment Diagram)

RetainOps mendukung tiga target eksekusi yang konsisten tanpa perubahan kode sumber (`NFR-04`):

```mermaid
flowchart LR
    subgraph DevHost["1. Lingkungan Localhost (Windows / Linux / macOS)"]
        Browser1["Browser Pengguna (http://127.0.0.1:8000)"]
        subgraph PyVenv["Python 3.10+ Virtual Environment"]
            UviLocal["uvicorn app.main:app --port 8000"]
            LocalDB[("backend/data/retainops.db")]
            LocalModel[("backend/model/churn_model.pth")]
            UviLocal <--> LocalDB
            UviLocal --> LocalModel
        end
        Browser1 <-- "HTTP Port 8000" --> UviLocal
    end

    subgraph DockerHost["2. Lingkungan Kontainer (Docker Compose)"]
        Browser2["Browser Jaringan / Host (Port 8000)"]
        subgraph Container["Container: retainops-app (python:3.12-slim)"]
            UviDocker["uvicorn app.main:app --host 0.0.0.0 --port 8000"]
            ImgModel[("/srv/backend/model/churn_model.pth")]
            ImgFrontend["/srv/frontend/*"]
            UviDocker --> ImgModel
            UviDocker --> ImgFrontend
        end
        DockerVol[("Named Volume: retainops_data (/srv/backend/data/retainops.db)")]
        Browser2 <-- "Port Mapping 8000:8000" --> UviDocker
        UviDocker <--> DockerVol
    end

    subgraph GitHubCI["3. Lingkungan GitHub Actions CI (.github/workflows/ci.yml)"]
        Runner["Runner: ubuntu-latest (Python 3.12 + pip cache)"]
        PytestSuite["pytest -q (27 Test Cases via FastAPI TestClient)"]
        TmpSQLite[("Isolated tmp_path/test_retainops.db per Test")]
        Runner --> PytestSuite
        PytestSuite <--> TmpSQLite
    end
```

---

## 4. Spesifikasi Konfigurasi Lingkungan Deployment

### 4.1 Eksekusi Localhost Python (`NFR-04`)
- **Prasyarat**: Python `3.10+` (diuji penuh pada Python `3.12`) dengan paket `fastapi`, `uvicorn`, `pydantic`, dan `torch` (CPU). Tidak memerlukan instalasi Node.js, npm, ataupun server basis data terpisah.
- **Direktori Kerja**: `portofolio/backend`
- **Perintah Menjalankan**:
  ```bash
  python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
  ```
- **Perilaku Startup**: Membuat `backend/data/retainops.db` secara otomatis dan mengisi data awal (`AUTO_SEED=true`) bila tabel `users` masih kosong.

### 4.2 Kontainerisasi Docker & Docker Compose (`Dockerfile`, `docker-compose.yml`)
- **Base Image**: `python:3.12-slim` dengan instalasi PyTorch khusus CPU (`--index-url https://download.pytorch.org/whl/cpu`) agar ukuran image tetap ramping dan efisien tanpa pustaka CUDA.
- **Struktur Direktori Kontainer**:
  - `/srv/backend` (`WORKDIR` aktif tempat Uvicorn dijalankan)
  - `/srv/frontend` (aset SPA yang dimuat melalui `FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"`)
  - `/srv/backend/model/churn_model.pth` (artefak model tertanam di dalam image)
- **Persistensi Data**: Volume bernama **`retainops_data`** dipasang ke `/srv/backend/data`, memastikan basis data SQLite `retainops.db` (beserta akun baru, pelanggan hasil impor CSV, kasus retensi, dan log audit) tetap utuh melewati siklus `docker compose restart` maupun pembuatan ulang kontainer (`restart: unless-stopped`).
- **Variabel Lingkungan Produksi (`docker-compose.yml`)**:
  - `APP_ENV=production`
  - `DATABASE_PATH=/srv/backend/data/retainops.db`
  - `MODEL_PATH=/srv/backend/model/churn_model.pth`
  - `SECRET_KEY` (wajib diganti dengan string heksadesimal acak kriptografis pada server produksi)
  - `TOKEN_TTL_HOURS="12"`
  - `AUTO_SEED="true"`

### 4.3 Pipeline Continuous Integration (`.github/workflows/ci.yml`)
- **Pemicu (*Triggers*)**: Setiap `push` ke cabang `main` dan seluruh `pull_request`.
- **Lingkungan Eksekusi**: `ubuntu-latest` menggunakan `actions/checkout@v4` dan `actions/setup-python@v5` (`python-version: "3.12"`, dengan *pip cache* berbasis `backend/requirements.txt`).
- **Isolasi Pengujian**: Menjalankan `python -m pytest -q` di direktori `backend`. Setiap fungsi uji pada `tests/test_api.py` menerima fixture `tmp_path` untuk membangun berkas `test_retainops.db` tersendiri melalui `create_app(settings)`, sehingga ke-27 pengujian berjalan deterministik (100% lulus) tanpa saling mencemari state basis data.
