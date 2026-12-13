# Roadmap Produk & Perencanaan Sprint RetainOps

Dokumen ini memuat *Product Backlog* kanonikal, pembagian eksekusi ke dalam **4 Sprint**, kriteria penyelesaian (*Definition of Done*), serta peta jalan pengembangan pasca-rilis untuk **RetainOps — Telco Customer Retention & Churn Operations Platform**.

---

## 1. Ringkasan Eksekusi 4 Sprint

Pengembangan RetainOps dibagi menjadi empat *sprint* berurutan dengan fokus inkremen vertikal yang jelas—dimulai dari pembekuan artefak model *machine learning*, fondasi penyimpanan 3NF dan keamanan RBAC, logika operasional antrean & siklus kasus retensi, hingga penyempurnaan antarmuka Swiss Grid, pengujian otomatis, dan kontainerisasi.

```mermaid
flowchart LR
    SP1["Sprint 1: Pipeline ML & Artefak .pth (FR-06, FR-07, NFR-07)"]
    SP2["Sprint 2: SQLite 3NF, Keamanan PBKDF2/HMAC & RBAC (FR-01, FR-02, FR-13, FR-14, NFR-02, NFR-03)"]
    SP3["Sprint 3: Antrean Risiko, State Machine Kasus & Batch CSV (FR-03..FR-05, FR-08..FR-12, NFR-06)"]
    SP4["Sprint 4: UI Swiss Grid Vue 3, 27 Tes Pytest, Docker & Dokumentasi (NFR-01, NFR-04, NFR-05, NFR-08)"]

    SP1 --> SP2 --> SP3 --> SP4
```

---

## 2. Product Backlog Kanonikal

Tabel berikut memetakan seluruh *User Stories* (`US-01` s.d. `US-12`) terhadap Kebutuhan Fungsional (`FR-01` s.d. `FR-14`), prioritas *MoSCoW*, serta target *Sprint* penyelesaiannya.

| ID Story | Deskripsi User Story | Peran Utama | Terkait FR / NFR | Prioritas MoSCoW | Target Sprint | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **US-01** | Masuk ke sistem sesuai peran kerja menggunakan kredensial terverifikasi | `agent`, `lead`, `admin` | `FR-01`, `FR-02`, `NFR-02` | Must | Sprint 2 | Selesai |
| **US-02** | Memantau eksposur MRR berisiko dan tingkat keberhasilan retensi di dashboard | `agent`, `lead`, `admin` | `FR-03`, `NFR-01`, `NFR-05` | Must | Sprint 3 & 4 | Selesai |
| **US-03** | Mencari dan memfilter antrean prioritas pelanggan berisiko tinggi | `agent`, `lead`, `admin` | `FR-04`, `NFR-03` | Must | Sprint 3 | Selesai |
| **US-04** | Menambahkan atau memperbarui profil pelanggan di direktori beserta penilaian ulang skor | `lead`, `admin` | `FR-05`, `FR-02`, `NFR-06` | Should | Sprint 3 | Selesai |
| **US-05** | Menjalankan simulasi skor churn tunggal beserta faktor penjelas & rekomendasi aksi | `agent`, `lead`, `admin` | `FR-06`, `FR-07`, `NFR-01`, `NFR-07` | Must | Sprint 1 & 4 | Selesai |
| **US-06** | Mengunggah berkas CSV pelanggan untuk pemeringkatan risiko massal | `agent`, `lead`, `admin` | `FR-08`, `FR-02`, `NFR-06` | Should | Sprint 3 | Selesai |
| **US-07** | Mengekspor daftar antrean risiko pelanggan ke CSV untuk pelaporan | `agent`, `lead`, `admin` | `FR-09`, `FR-13` | Should | Sprint 3 | Selesai |
| **US-08** | Membuka kasus retensi baru langsung dari antrean pelanggan berisiko | `agent`, `lead`, `admin` | `FR-10`, `NFR-03`, `NFR-06` | Must | Sprint 3 | Selesai |
| **US-09** | Memperbarui status tindak lanjut kasus dan mencatat hasil kontak pelanggan | `agent`, `lead`, `admin` | `FR-11`, `NFR-06` | Must | Sprint 3 | Selesai |
| **US-10** | Menugaskan petugas dan membuka kembali kasus yang telah ditutup | `lead`, `admin` | `FR-12`, `FR-02`, `NFR-06` | Should | Sprint 3 | Selesai |
| **US-11** | Meninjau log audit aktivitas sistem | `lead`, `admin` | `FR-13`, `FR-02` | Should | Sprint 2 & 4 | Selesai |
| **US-12** | Mengelola pembuatan dan status aktif akun staf | `admin` | `FR-14`, `FR-02`, `NFR-02` | Could | Sprint 2 & 4 | Selesai |

---

## 3. Rincian Perencanaan & Hasil Setiap Sprint

### Sprint 1 — Pipeline Machine Learning & Layanan Inferensi Mandiri `.pth`

- **Tujuan Sprint (*Sprint Goal*):** Menghasilkan pipeline pelatihan model churn yang deterministik serta layanan inferensi PyTorch mandiri tanpa ketergantungan runtime `scikit-learn`.
- **Cakupan Kebutuhan:** `FR-06`, `FR-07`, `NFR-07`, fondasi `US-05`.
- **Rincian Deliverable Teknis:**
  1. Implementasi `backend/train_model.py`: pembersihan `TotalCharges`, *stratified split* 80/20 (`SEED = 42`), `StandardScaler` (3 fitur numerik) + `OneHotEncoder(drop="first")` (16 fitur kategorikal &rarr; total 30 fitur), pelatihan `torch.nn.Linear(30, 1)` dengan optimizer `L-BFGS` (`C = 1.0`, `class_weight='balanced'`).
  2. Pembekuan artefak `backend/model/churn_model.pth` dan pencatatan hasil evaluasi `backend/model/metrics.json` (Data Uji `n = 1.409`: `ROC-AUC 0.8418`, `Recall 0.7834`, `Precision 0.5043`, `Accuracy 0.7381`, `F1 0.6136`).
  3. Implementasi `backend/app/model_service.py`: kelas `ChurnModel` (`encode`, `predict_proba`, `top_factors` berbasis perkalian bobot linear dengan vektor ternormalisasi), fungsi klasifikasi `risk_category` (`< 0.35` Rendah, `0.35–<0.65` Sedang, `>= 0.65` Tinggi), dan mesin aturan bisnis `recommend_offer`.
  4. Dokumentasi keputusan arsitektur `ADR-0001`.

### Sprint 2 — Skema SQLite 3NF, Keamanan Kriptografi & Kontrol Akses RBAC

- **Tujuan Sprint (*Sprint Goal*):** Membangun fondasi persistensi data relasional yang terjaga integritasnya serta lapisan autentikasi dan otorisasi tiga peran staf.
- **Cakupan Kebutuhan:** `FR-01`, `FR-02`, `FR-13`, `FR-14`, `NFR-02`, `NFR-03`, `US-01`, `US-11`, `US-12`.
- **Rincian Deliverable Teknis:**
  1. Implementasi `backend/app/config.py` untuk pemuatan parameter lingkungan (`Settings`) dengan nilai default aman untuk localhost.
  2. Implementasi DDL SQLite 3NF pada `backend/app/db.py` mencakup 6 tabel (`users`, `customers`, `churn_assessments`, `retention_cases`, `case_notes`, `audit_logs`), 5 indeks performa, `PRAGMA foreign_keys = ON`, dan `CHECK` constraints ketat.
  3. Implementasi `backend/app/security.py`: hash password `PBKDF2-HMAC-SHA256` (`200.000` iterasi, salt acak 16-byte `secrets.token_hex`), verifikasi konstan-waktu `hmac.compare_digest`, serta pembuatan/validasi Bearer token bertanda tangan `HMAC-SHA256` dengan kedaluwarsa `TOKEN_TTL_HOURS`.
  4. Implementasi endpoint autentikasi (`/api/auth/login`, `/api/auth/me`), manajemen staf khusus `admin` (`GET /api/users`, `POST /api/users`, `PATCH /api/users/{user_id}/status` dengan proteksi HTTP `409` agar administrator tidak menonaktifkan akunnya sendiri), dan pembacaan log audit (`GET /api/audit-logs`).
  5. Dokumentasi keputusan arsitektur `ADR-0002` dan `ADR-0003`.

### Sprint 3 — Antrean Pelanggan, Siklus Kasus Retensi (*State Machine*) & Batch CSV

- **Tujuan Sprint (*Sprint Goal*):** Menghadirkan seluruh alur operasional inti tim retensi: pemantauan KPI eksposur MRR, antrean prioritas pelanggan, pengelolaan siklus kasus retensi, pemrosesan batch JSON/CSV, dan seeder data realistis.
- **Cakupan Kebutuhan:** `FR-03`, `FR-04`, `FR-05`, `FR-08`, `FR-09`, `FR-10`, `FR-11`, `FR-12`, `NFR-06`, `US-02`, `US-03`, `US-04`, `US-06`, `US-07`, `US-08`, `US-09`, `US-10`.
- **Rincian Deliverable Teknis:**
  1. Implementasi kontrak validasi Pydantic v2 pada `backend/app/schemas.py` (rentang `tenure` `0..100`, `MonthlyCharges` `0..500`, validasi literal kategori, perhitungan otomatis `TotalCharges = tenure * MonthlyCharges` bila dikosongkan).
  2. Implementasi lapisan repositori `backend/app/repositories.py` termasuk query CTE `query_customers_with_latest_score` yang menggabungkan profil pelanggan, penilaian churn terakhir, dan status kasus terbaru terurut probabilitas tertinggi.
  3. Implementasi `backend/app/services.py`:
     - Mesin status `validate_case_transition` (`Open` &rarr; `Contacted` | `Churned`; `Contacted` &rarr; `Offer Sent` | `Retained` | `Churned`; `Offer Sent` &rarr; `Retained` | `Churned` | `Contacted`; status terminal hanya dapat dibuka kembali ke `Open` oleh `lead` atau `admin`).
     - Pencegahan duplikasi kasus aktif pada pelanggan yang sama (HTTP `409 Conflict`) dan pembatasan kepemilikan kasus untuk peran `agent` (HTTP `403 Forbidden`).
     - Pemrosesan batch JSON (`/api/predict/batch`) dan CSV (`/api/batch/csv`) hingga `MAX_BATCH_ROWS` dengan pembedaan mode simulasi (`persist_customers=false`) vs simpan ke direktori (`persist_customers=true`, khusus `lead`/`admin`).
     - Ekspor antrean terfilter (`/api/customers/export.csv`), unduh template (`/api/batch/sample.csv`), dan agregasi dashboard (`/api/dashboard/summary`).
  4. Implementasi `backend/app/seed.py`: pembangkitan deterministik 3 akun RBAC demo, 30 pelanggan sintetis (`CUST-1001` s.d. `CUST-1030`, total MRR `USD 2191.80/bln`), 8 kasus retensi (`RET-2026-0001` s.d. `RET-2026-0008`), dan berkas `sample_batch_customers.csv` (5 baris).

### Sprint 4 — Antarmuka Swiss Grid Vue 3, Pengujian Otomatis, Kontainerisasi & Dokumentasi

- **Tujuan Sprint (*Sprint Goal*):** Menyelesaikan antarmuka kerja 6 modul berstandar Swiss Design System, memvalidasi kualitas kode dan latensi melalui pengujian otomatis, serta menyiapkan paket deployment Docker, CI, dan dokumentasi lengkap.
- **Cakupan Kebutuhan:** `NFR-01`, `NFR-04`, `NFR-05`, `NFR-08`, penyelesaian UI untuk `US-01` s.d. `US-12`.
- **Rincian Deliverable Teknis:**
  1. Implementasi SPA Vue 3 tanpa langkah build Node.js (`frontend/index.html`, `frontend/style.css`, `frontend/app.js`, `frontend/vendor/vue.global.prod.js`) dengan sistem desain **Swiss Typographic Grid** (permukaan `#FFFFFF` & `#F7F7F8`, garis struktur `1px`, sudut tajam, angka tabular, aksen *International Orange* `#FF4F00` kontras WCAG AA ~5,6:1, dan indikator fokus keyboard `focus-visible`).
  2. Perbaikan temuan UI selama inspeksi responsif: penyederhanaan placeholder `TotalCharges` menjadi `"otomatis"` (`BUG-01`) dan tata letak `flex-wrap` bilah navigasi tablet pada `@media (max-width: 1024px)` (`BUG-02`).
  3. Penyusunan suite pengujian otomatis `backend/tests/test_api.py` (**27 / 27 lulus 100%** dalam ~42,45 detik) dan verifikasi benchmark latensi (`POST /api/predict` p95 `95,70 ms < 150 ms`; `GET /api/dashboard/summary` rata-rata `10,58 ms < 100 ms`).
  4. Penyiapan `Dockerfile`, `docker-compose.yml` (volume `retainops_data`), `.github/workflows/ci.yml`, `ADR-0004`, serta paket dokumentasi rekayasa lintas peran di `docs/`.

---

## 4. Definition of Done (DoD)

Sebuah item *backlog* atau *Sprint* hanya dinyatakan **Selesai (Done)** apabila memenuhi seluruh kriteria berikut:

1. **Kesesuaian Spesifikasi & Validasi Input:** Seluruh endpoint yang terlibat memvalidasi masukan menggunakan skema Pydantic v2 dan mengembalikan kode status HTTP semantik yang tepat (`200`/`201` sukses, `401` belum terautentikasi, `403` peran tidak berwenang, `404` entitas tidak ditemukan, `409` konflik aturan bisnis/*state machine*, `422` kegagalan validasi skema).
2. **Kepatuhan RBAC & Jejak Audit:** Setiap aksi tulis atau ekspor data memverifikasi peran pengguna aktif (`agent`, `lead`, atau `admin`) dan menulis catatan transaksi ke tabel `audit_logs`.
3. **Integritas Skema Database:** Seluruh kueri SQL ditulis secara terparameterisasi (`?`) di atas koneksi SQLite dengan `PRAGMA foreign_keys = ON` tanpa pelanggaran batasan `CHECK` maupun `UNIQUE`.
4. **Kualitas Antarmuka & Aksesibilitas:** Tampilan mematuhi pedoman Swiss Grid (`border-radius: 0`, angka tabular `.num`, tanpa dependensi CDN eksternal), responsif pada layar desktop hingga mobile, serta memiliki rasio kontras teks minimal WCAG AA.
5. **Kelulusan Uji Otomatis & Performa:** Seluruh 27 pengujian pada `pytest` lulus tanpa galat di lingkungan terisolasi (`tmp_path`) dan latensi eksekusi lokal memenuhi target `NFR-01`.
6. **Sinkronisasi Dokumentasi:** Perubahan perilaku sistem tercermin secara akurat pada dokumen spesifikasi API, panduan implementasi, dan matriks ketertelusuran QA tanpa menyisakan *placeholder*.

---

## 5. Peta Jalan Pengembangan Pasca-Rilis (Future Roadmap)

Setelah rilis fondasi operasional v2.0.0 selesai pada Sprint 4, pengembangan lanjutan diprioritaskan ke dalam tiga fase evolusi:

| Horizon Rilis | Fokus Kapabilitas | Nilai Bisnis & Teknis |
| :--- | :--- | :--- |
| **Fase Berikutnya (v2.1)** | Konektor Sinkronisasi Tagihan Terjadwal (*Billing Webhook / Nightly Batch*) | Mengotomatiskan pembaruan `tenure`, `MonthlyCharges`, dan `TotalCharges` harian dari sistem *billing* inti tanpa unggah CSV manual oleh *Team Lead*. |
| **Jangka Menengah (v2.2)** | Pemantauan *Data Drift* & Kalibrasi Ambang Penawaran | Melacak pergeseran distribusi fitur bulanan (*Population Stability Index*) terhadap data latih awal untuk memberi peringatan dini kapan `train_model.py` perlu dijalankan ulang. |
| **Skala Enterprise (v3.0)** | Migrasi Adapter Database ke PostgreSQL & SSO Korporat | Mengganti lapisan koneksi SQLite di `db.py` dan `repositories.py` ke PostgreSQL untuk mendukung konkurensi tulis puluhan kantor cabang secara simultan beserta integrasi OIDC/SAML. |
