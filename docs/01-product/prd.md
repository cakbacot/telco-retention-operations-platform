# Product Requirements Document (PRD) — RetainOps

| Atribut Dokumen | Keterangan |
| :--- | :--- |
| **Nama Produk** | RetainOps — Telco Customer Retention & Churn Operations Platform |
| **Versi Aplikasi** | `2.0.0` |
| **Status Dokumen** | Final / Rilis Operasional |
| **Pemilik Produk** | Divisi Customer Retention & Revenue Operations |
| **Target Pengguna** | Retention Specialist (`agent`), Retention Team Lead (`lead`), System Administrator (`admin`) |
| **Dokumen Terkait** | [BRD Ringkas](brd-ringkas.md), [Stakeholder & Persona](stakeholder-dan-persona.md), [Kebutuhan Fungsional & Non-Fungsional](../02-analysis/kebutuhan-fungsional-nonfungsional.md) |

---

## 1. Latar Belakang Produk

Operator layanan telekomunikasi menghadapi tekanan kompetisi tarif dan kemudahan perpindahan penyedia layanan (*switching*), terutama pada pelanggan berkontrak bulanan (*Month-to-month*) dan pengguna layanan *Fiber optic* tanpa paket dukungan teknis tambahan. Kehilangan pelanggan aktif tidak hanya memangkas *Monthly Recurring Revenue* (MRR) secara langsung, tetapi juga meningkatkan beban biaya akuisisi pelanggan baru (*Customer Acquisition Cost*) untuk menggantikan pendapatan yang hilang.

Sebelum hadirnya **RetainOps**, tim retensi bekerja secara terpisah dari hasil pemodelan prediktif. Skor risiko berhenti berlangganan (*churn*) umumnya berhenti di tingkat laporan statis atau kalkulator tunggal tanpa keterkaitan dengan antrean kerja harian, riwayat kontak pelanggan, maupun kendali otorisasi operasional. **RetainOps** menjembatani kesenjangan tersebut sebagai ruang kerja web internal (*internal operational platform*) yang menyatukan inferensi model *Machine Learning* PyTorch (`churn_model.pth`), antrean prioritas risiko pelanggan, mesin status (*state machine*) tindak lanjut kasus retensi, serta jejak audit terpusat di atas basis data relasional SQLite 3NF.

---

## 2. Pernyataan Masalah

1. **Penanganan Retensi Bersifat Reaktif:** Petugas retensi baru melakukan intervensi ketika pelanggan sudah menghubungi layanan pelanggan untuk memutus langganan, di mana peluang mempertahankan pelanggan sudah sangat rendah.
2. **Ketiadaan Prioritas Berbasis Eksposur Pendapatan:** Tanpa pengurutan probabilitas churn dan visibilitas nilai tagihan bulanan (`MonthlyCharges`), waktu kerja agen habis pada akun berisiko rendah sementara akun bernilai tinggi terlewatkan.
3. **Prediksi Tanpa Transparansi & Panduan Tindakan:** Angka probabilitas mentah sulit diterjemahkan oleh petugas lapangan apabila tidak disertai faktor pendorong utama (*top contributing factors*) dan rekomendasi penawaran retensi yang konsisten.
4. **Tindak Lanjut Kasus Tidak Terstandar & Rawan Duplikasi:** Pencatatan via lembar sebar manual berisiko menimbulkan dua agen menghubungi pelanggan yang sama, lompatan status kasus tanpa bukti kontak, serta hilangnya jejak perubahan bagi supervisor.
5. **Ketiadaan Pemisahan Wewenang Operasional:** Operasi sensitif seperti perubahan data induk pelanggan, penyimpanan impor massal CSV, pengalihan penugasan kasus, pembukaan ulang kasus tertutup, dan penonaktifan akun staf membutuhkan pembatasan akses berbasis peran (*Role-Based Access Control* / RBAC).

---

## 3. Visi, Tujuan Produk & Target Keberhasilan Terukur

### 3.1 Visi Produk
Menyediakan satu platform operasional retensi yang ringan, transparan, dan teraudit agar tim retensi telekomunikasi dapat mendeteksi pelanggan berisiko tinggi lebih dini, mengeksekusi penawaran yang tepat sasaran, dan melindungi pendapatan berulang bulanan (MRR).

### 3.2 Tujuan & Indikator Keberhasilan (*Success Metrics*)

| Dimensi | Indikator Keberhasilan | Target Terukur | Realisasi Aktual Sistem |
| :--- | :--- | :--- | :--- |
| **Deteksi Model ML** | Recall kelas Churn pada data uji (`n=1.409`) | `>= 75,00%` | **`78,34%`** (ROC-AUC **`0,8418`**) |
| **Daya Pisah Risiko** | Konsistensi ROC-AUC antara data latih (`n=5.634`) & uji | Selisih `< 0,02` | Latih `0,8492` vs Uji `0,8418` (selisih `0,0074`) |
| **Responsivitas Sistem** | Latensi p95 prediksi tunggal (`POST /api/predict` + DB + audit) | `< 150 ms` | **`95,70 ms`** (rata-rata `73,13 ms`, median `75,70 ms`) |
| **Throughput Batch** | Pemrosesan batch 100 pelanggan (`POST /api/predict/batch`) | `< 500 ms` | **`89,37 ms`** (`~0,89 ms`/pelanggan) |
| **Agregasi Eksekutif** | Waktu muat ringkasan KPI (`GET /api/dashboard/summary`) | `< 100 ms` | **`10,58 ms`** |
| **Integritas Proses** | Tingkat pencegahan kasus aktif ganda & lompatan status ilegal | `100%` ditolak (`HTTP 409`) | Terverifikasi otomatis melalui suite `pytest` (**27/27 lulus**) |
| **Keterbacaan UI** | Rasio kontras aksen & teks utama pada sistem desain Swiss Grid | Memenuhi WCAG AA (`>= 4,5:1`) | `#111315` di atas `#FF4F00` mencapai **`~5,6:1`** |

---

## 4. Ringkasan Persona Pengguna

Rincian lengkap tersedia pada dokumen [Stakeholder & Persona Pengguna](stakeholder-dan-persona.md). Secara ringkas, RetainOps melayani tiga peran operasional:

1. **Bima Saputra — Retention Specialist (`agent`):** Petugas operasional harian yang memantau antrean risiko pelanggan, menjalankan simulasi perubahan skema kontrak/pembayaran saat bernegosiasi, membuka kasus retensi baru untuk ditangani sendiri, mencatat hasil kontak, dan mengekspor daftar antrean terfilter ke CSV.
2. **Nadia Kusuma — Retention Team Lead (`lead`):** Supervisor tim retensi yang memantau eksposur MRR berisiko di dashboard, mengimpor dan menyimpan data pelanggan baru via batch CSV (`persist_customers=true`), menugaskan atau mengalihkan kasus antar-agen, membuka kembali (*reopen*) kasus berstatus terminal (`Retained`/`Churned` ke `Open`), serta memeriksa log audit operasional.
3. **Raka Pratama — System Administrator (`admin`):** Pengelola tata kelola akses dan keandalan platform yang memiliki seluruh wewenang operasional ditambah manajemen akun staf (`GET /api/users`, `POST /api/users`, `PATCH /api/users/{id}/status`) dengan pengaman anti-kunci-diri (*self-lockout protection*).

---

## 5. Ruang Lingkup Produk (*Scope*)

### 5.1 Masuk Ruang Lingkup (*In-Scope*)
- Autentikasi sesi berbasis *Bearer token* bertanda tangan `HMAC-SHA256` dan penyimpanan kredensial dengan `PBKDF2-HMAC-SHA256` (`200.000` iterasi).
- Kontrol akses berbasis tiga peran (`agent`, `lead`, `admin`) di sisi API backend maupun visibilitas komponen antarmuka Vue.js 3.
- Dashboard eksekutif & operasional yang menghitung distribusi pelanggan per segmen risiko (`Rendah`, `Sedang`, `Tinggi`), eksposur MRR dalam USD, tingkat keberhasilan retensi, distribusi status kasus, serta tabel metrik validasi model.
- Direktori dan antrean prioritas pelanggan yang terurut otomatis berdasarkan probabilitas churn tertinggi, dilengkapi pencarian kode/nama, filter kategori risiko, filter jenis kontrak, registrasi/pembaruan profil pelanggan (`upsert`), penilaian ulang skor (`reassess`), dan ekspor CSV.
- Layanan inferensi model PyTorch `churn_model.pth` (Logistic Regression L-BFGS, 30 fitur hasil transformasi `StandardScaler` + `OneHotEncoder(drop='first')` dari 19 atribut pelanggan) untuk simulasi tunggal, batch JSON, dan batch CSV hingga batas `MAX_BATCH_ROWS` (default `500` baris).
- Penjelasan prediksi tingkat pelanggan berupa 3 faktor kontribusi terbesar (`bobot linear x nilai ternormalisasi`) beserta aturan bisnis rekomendasi penawaran retensi.
- Manajemen siklus hidup kasus retensi (`Open`, `Contacted`, `Offer Sent`, `Retained`, `Churned`) dengan validasi *state machine*, pencegahan duplikasi kasus aktif per pelanggan, dan lini masa riwayat catatan interaksi (`case_notes`).
- Pencatatan otomatis seluruh kejadian penting ke tabel `audit_logs` dan antarmuka peninjauan log audit serta administrasi pengguna.
- Kemudahan deployment di `localhost` murni berbasis Python (tanpa langkah *build* Node.js) maupun menggunakan kontainer `Docker` dan `Docker Compose`.

### 5.2 Di Luar Ruang Lingkup (*Out-of-Scope*)
- Integrasi pengiriman pesan keluar otomatis (*outbound telephony/SIP*, gateway SMS, WhatsApp Business API, atau SMTP email otomatis) — komunikasi dilakukan melalui kanal kerja eksisting dan hasilnya dicatat di RetainOps.
- Eksekusi perubahan tagihan langsung ke sistem *Core Billing / BSS* operator telekomunikasi (penyesuaian paket dan diskon dieksekusi di sistem billing utama setelah pelanggan menyetujui penawaran).
- Pelatihan ulang model otomatis secara daring (*online continual learning* di runtime produksi) — pembaruan bobot model dilakukan secara terkontrol melalui pipeline offline `backend/train_model.py` untuk menjaga determinisme dan validasi metrik sebelum rilis.
- Manajemen kata sandi mandiri berbasis email (*self-service forgot password*) dan federasi *Single Sign-On* (SAML/OIDC eksternal) — pengelolaan siklus akun staf dikendalikan terpusat oleh peran `admin`.

---

## 6. Daftar Fitur Utama & Prioritas MoSCoW

Seluruh kebutuhan fungsional menggunakan pengenal kanonikal `FR-01` hingga `FR-14` agar tertelusur langsung ke dokumen analisis, desain API, dan matriks pengujian QA:

| ID | Prioritas MoSCoW | Fitur / Kemampuan Produk | Endpoint Utama | Peran Diizinkan |
| :--- | :---: | :--- | :--- | :--- |
| **FR-01** | **Must** | Autentikasi sesi pengguna (login Bearer token & validasi status aktif) | `POST /api/auth/login`, `GET /api/auth/me` | `agent`, `lead`, `admin` |
| **FR-02** | **Must** | Otorisasi berbasis tiga peran RBAC (`agent`, `lead`, `admin`) | Middleware `get_current_user` & `require_roles` | `agent`, `lead`, `admin` |
| **FR-03** | **Must** | Dashboard ringkasan KPI & distribusi eksposur MRR per segmen risiko | `GET /api/dashboard/summary`, `GET /api/model-info` | `agent`, `lead`, `admin` |
| **FR-04** | **Must** | Direktori & antrean pelanggan terurut probabilitas churn tertinggi dengan pencarian dan filter | `GET /api/customers` | `agent`, `lead`, `admin` |
| **FR-05** | **Should** | Registrasi & pembaruan profil pelanggan beserta penilaian ulang skor | `POST /api/customers`, `POST /api/customers/{id}/assess` | `lead`, `admin` (`assess`: semua peran) |
| **FR-06** | **Must** | Evaluasi skor churn pelanggan tunggal dengan perhitungan `TotalCharges` otomatis bila kosong | `POST /api/predict` | `agent`, `lead`, `admin` |
| **FR-07** | **Must** | Klasifikasi kategori risiko (`Rendah`/`Sedang`/`Tinggi`), 3 faktor penjelas, dan rekomendasi penawaran retensi | `POST /api/predict`, `POST /api/predict/batch`, `POST /api/batch/csv` | `agent`, `lead`, `admin` |
| **FR-08** | **Should** | Pemrosesan skor massal melalui JSON batch & unggah CSV (mode simulasi maupun simpan ke direktori) | `POST /api/predict/batch`, `POST /api/batch/csv` | Simulasi: semua peran; Persist CSV: `lead`, `admin` |
| **FR-09** | **Should** | Ekspor antrean pelanggan terfilter ke berkas CSV & unduh template CSV contoh | `GET /api/customers/export.csv`, `GET /api/batch/sample.csv` | `agent`, `lead`, `admin` |
| **FR-10** | **Must** | Pembukaan kasus retensi pelanggan dengan pencegahan duplikasi kasus aktif | `POST /api/cases` | `agent`, `lead`, `admin` |
| **FR-11** | **Must** | Pembaruan siklus status kasus retensi sesuai aturan *state machine* dan pencatatan riwayat interaksi (`case_notes`) | `GET /api/cases`, `GET /api/cases/{id}`, `PATCH /api/cases/{id}` | `agent` (milik sendiri/kosong), `lead`, `admin` |
| **FR-12** | **Should** | Penugasan petugas kasus & pembukaan kembali (*reopen*) kasus terminal oleh supervisor | `PATCH /api/cases/{id}`, `GET /api/users/assignees` | `lead`, `admin` |
| **FR-13** | **Should** | Pencatatan dan peninjauan jejak audit operasional (`audit_logs`) | `GET /api/audit-logs` | `lead`, `admin` |
| **FR-14** | **Could** | Manajemen akun staf (lihat daftar, tambah akun baru, aktifkan/nonaktifkan akun) | `GET /api/users`, `POST /api/users`, `PATCH /api/users/{id}/status` | `admin` |

---

## 7. Aturan Bisnis Inti Produk

1. **Segmentasi Ambang Risiko Churn:**
   - **Rendah:** Probabilitas churn `< 0,35` (`< 35,0%`).
   - **Sedang:** Probabilitas churn `>= 0,35` dan `< 0,65` (`35,0%` s.d. `< 65,0%`).
   - **Tinggi:** Probabilitas churn `>= 0,65` (`>= 65,0%`).
   - Prediksi biner `Yes` ditetapkan pada probabilitas `>= 0,50`, dan `No` pada `< 0,50`.
2. **Aturan Rekomendasi Penawaran Retensi (`recommend_offer`):**
   - Apabila kategori risiko `Rendah`, sistem merekomendasikan: *"Tidak perlu intervensi diskon; pertahankan komunikasi berkala."*
   - Apabila risiko `Sedang` atau `Tinggi`, sistem mengevaluasi kombinasi profil pelanggan dan menggabungkan maksimal 2 intervensi paling relevan:
     - Kontrak `Month-to-month`: *"Konversi ke kontrak 1 tahun dengan diskon tagihan 15%"*
     - Layanan `Fiber optic` tanpa `TechSupport` (`No`): *"Bundel Tech Support & Online Security gratis 3 bulan"*
     - Metode pembayaran `Electronic check`: *"Insentif kredit USD 10 untuk migrasi ke Auto-Debit"*
     - Profil lainnya: *"Panggilan evaluasi kualitas layanan & penyesuaian paket kuota"*
3. **Mesin Status Kasus Retensi (`validate_case_transition`):**
   - `Open` hanya dapat berpindah ke `Contacted` atau `Churned`.
   - `Contacted` dapat berpindah ke `Offer Sent`, `Retained`, atau `Churned`.
   - `Offer Sent` dapat berpindah ke `Retained`, `Churned`, atau kembali ke `Contacted`.
   - `Retained` dan `Churned` bersifat terminal bagi `agent`; hanya `lead` atau `admin` yang berwenang membuka kembali kasus terminal menjadi `Open`.

---

## 8. Asumsi, Batasan, dan Dependensi

### 8.1 Asumsi
- Struktur atribut pelanggan mengikuti standar 19 fitur layanan telekomunikasi (demografi, tenure, layanan telepon/internet/add-on, jenis kontrak, penagihan tanpa kertas, metode pembayaran, tagihan bulanan, dan total tagihan).
- Satuan nilai finansial tagihan pelanggan dicatat secara konsisten dalam mata uang USD sesuai skema model yang dilatih.
- Aplikasi dijalankan pada jaringan internal perusahaan atau lingkungan kerja terproteksi dengan browser modern yang mendukung ES6+.

### 8.2 Batasan Teknis & Operasional (*Constraints*)
- **Tanpa Runtime Node.js:** Antarmuka frontend wajib berjalan menggunakan bundel lokal `frontend/vendor/vue.global.prod.js` yang disajikan langsung oleh FastAPI agar instalasi dan pemeliharaan di lingkungan internal bebas dari rantai dependensi `npm` / *bundler*.
- **Inferensi CPU Mandiri:** Runtime produksi hanya memuat artefak `churn_model.pth` menggunakan PyTorch CPU tanpa ketergantungan runtime `scikit-learn` (parameter normalisasi `scaler_mean`, `scaler_scale`, dan daftar kategori `OneHotEncoder` disematkan langsung di dalam checkpoint `.pth`).
- **Kapasitas Pemrosesan Sinkron:** Permintaan batch dibatasi oleh parameter konfigurasi `MAX_BATCH_ROWS` (default `500` baris per unggahan) untuk menjaga waktu respons HTTP tetap deterministik dan mencegah penguncian tulis (*write lock*) berkepanjangan pada SQLite.
- **Trade-off Recall vs Precision (`BUG-04`):** Konfigurasi `class_weight='balanced'` dipilih secara sengaja untuk memaksimalkan *Recall* kelas churn (`78,34%`), dengan konsekuensi *Precision* berada pada `50,43%`. Dalam operasi retensi, biaya memeriksa akun yang berpotensi bertahan jauh lebih kecil dibandingkan kehilangan pelanggan bernilai tinggi tanpa intervensi.

### 8.3 Dependensi Utama
- **Runtime Backend:** Python `3.10+` (diuji pada Python `3.12` di Docker dan GitHub Actions CI), `FastAPI`, `Uvicorn`, `Pydantic v2`, `PyTorch` (CPU), serta pustaka standar `sqlite3`, `hashlib`, `hmac`, `csv`.
- **Artefak Data & Model:** Berkas checkpoint `backend/model/churn_model.pth`, ringkasan evaluasi `backend/model/metrics.json`, dan skrip inisialisasi data awal `backend/app/seed.py`.

---

## 9. Rencana Rilis Bertahap (*Release Plan*)

Pengembangan dan pengoperasian RetainOps dibagi ke dalam empat tahapan rilis yang tervalidasi penuh:

| Tahap Rilis | Fokus Kapabilitas | Cakupan Kebutuhan | Kriteria Kelulusan Rilis (*Exit Criteria*) |
| :--- | :--- | :--- | :--- |
| **Rilis 1.0 — Core Inference & Data Foundation** | Pipeline pelatihan deterministik `train_model.py` (`seed=42`), serialisasi artefak mandiri `churn_model.pth`, skema SQLite 3NF (`db.py`), serta seeder data awal (`seed.py`). | `FR-06`, `FR-07`, `NFR-03`, `NFR-07` | ROC-AUC uji `> 0,84`, integritas `FOREIGN KEY` & `CHECK` aktif, artefak `.pth` berjalan tanpa `scikit-learn`. |
| **Rilis 1.5 — Security, RBAC & Customer Queue** | Autentikasi `PBKDF2-HMAC-SHA256` + Bearer token `HMAC-SHA256`, pembatasan 3 peran RBAC, antrean prioritas pelanggan, pencarian/filter, `upsert` profil, dan ekspor CSV. | `FR-01`, `FR-02`, `FR-04`, `FR-05`, `FR-09`, `NFR-02`, `NFR-06` | Permintaan tanpa token ditolak `401`, pelanggaran wewenang peran ditolak `403`, payload tidak valid ditolak `422`. |
| **Rilis 1.8 — Case Lifecycle & Batch Operations** | Mesin status kasus retensi (`retention_cases` & `case_notes`), pencegahan kasus ganda, penugasan & *reopen* oleh supervisor, pemrosesan batch JSON/CSV, dan `audit_logs`. | `FR-08`, `FR-10`, `FR-11`, `FR-12`, `FR-13` | Lompatan status ilegal & kasus aktif ganda ditolak `409`, riwayat interaksi dan jejak audit tercatat utuh. |
| **Rilis 2.0 — Swiss Grid Workspace, Admin & CI Packaging** | Antarmuka SPA Vue 3 Swiss Grid 6 tab responsif, dashboard eksposur MRR, panel administrasi akun staf, kontainerisasi Docker Compose, dan pipeline GitHub Actions CI. | `FR-03`, `FR-14`, `NFR-01`, `NFR-04`, `NFR-05`, `NFR-08` | **27/27 pengujian otomatis `pytest` lulus (100%)**, p95 prediksi `< 150 ms`, kontras warna memenuhi WCAG AA. |
