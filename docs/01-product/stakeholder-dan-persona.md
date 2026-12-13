# Analisis Stakeholder & Persona Pengguna — RetainOps

| Atribut Dokumen | Keterangan |
| :--- | :--- |
| **Produk** | RetainOps — Telco Customer Retention & Churn Operations Platform (`v2.0.0`) |
| **Cakupan Peran RBAC** | `agent` (Retention Specialist), `lead` (Retention Team Lead), `admin` (System Administrator) |
| **Referensi Implementasi** | `backend/app/main.py`, `backend/app/services.py`, `backend/app/seed.py`, `frontend/app.js` |
| **Dokumen Terkait** | [PRD](prd.md), [BRD Ringkas](brd-ringkas.md), [Kebutuhan Fungsional & Non-Fungsional](../02-analysis/kebutuhan-fungsional-nonfungsional.md) |

---

## 1. Pemetaan Pemangku Kepentingan (*Stakeholder Analysis*)

Matriks berikut memetakan seluruh pihak yang memengaruhi atau terdampak oleh pengoperasian RetainOps berdasarkan tingkat pengaruh (*Power*) dan ketertarikan operasional sehari-hari (*Interest*):

| Kelompok Stakeholder | Kategori | Pengaruh / Ketertarikan | Kebutuhan Utama | Strategi Pelibatan dalam Produk |
| :--- | :--- | :---: | :--- | :--- |
| **Retention Team Lead (`lead`)** | Pengguna Langsung & Pengambil Keputusan Operasional | Tinggi / Tinggi | Visibilitas eksposur MRR, impor batch CSV, distribusi kasus ke agen, pembukaan ulang kasus, dan audit tim. | Diberikan akses penuh ke seluruh 6 tab operasional (kecuali pengelolaan akun pengguna) serta wewenang supervisor pada *state machine* kasus. |
| **Retention Specialist (`agent`)** | Pengguna Langsung Harian | Rendah / Tinggi | Antrean kontak yang sudah diurutkan dari risiko tertinggi, alasan prediksi yang mudah dipahami, simulator negosiasi, dan pencatatan kasus cepat. | Diberikan antarmuka bersih 5 tab utama dengan aksi satu klik **Buka Kasus**, *preset* simulasi, serta perlindungan dari perubahan data induk yang tidak disengaja. |
| **System Administrator (`admin`)** | Pengguna Langsung & Pengelola Tata Kelola | Tinggi / Sedang | Kontrol siklus akun staf (buat/nonaktifkan), pencegahan penguncian akun sendiri, pemantauan kesehatan API (`/api/health`), dan jejak audit penuh. | Diberikan akses penuh ke seluruh endpoint termasuk manajemen staf (`FR-14`) dan log audit (`FR-13`), dilengkapi konfigurasi `.env` & Docker Compose. |
| **VP Customer Operations / Manajemen Eksekutif** | Sponsor Bisnis (Pengguna Tidak Langsung) | Tinggi / Sedang | Ringkasan ekspose pendapatan berisiko dan tingkat keberhasilan kampanye retensi untuk pelaporan mingguan/bulanan. | Dilayani melalui panel KPI Dashboard (`FR-03`) dan fitur ekspor antrean CSV terfilter (`FR-09`). |
| **Tim Data Science / Analis ML** | Penyedia Artefak Model | Sedang / Sedang | Jaminan bahwa prapemrosesan fitur di produksi identik 100% dengan pipeline pelatihan dan metrik model transparan bagi pengguna bisnis. | Parameter `StandardScaler`, kategori `OneHotEncoder`, hiperparameter, dan metrik validasi dibundel langsung di `churn_model.pth` dan ditampilkan lewat `/api/model-info`. |

```mermaid
flowchart LR
    subgraph Sponsors["Manajemen & Penyedia Model"]
        EXEC["VP Customer Operations (Sponsor Bisnis)"]
        DS["Tim Data Science (Pipeline train_model.py)"]
    end

    subgraph Users["Pengguna Langsung RetainOps (3 Peran RBAC)"]
        AGENT["Bima Saputra - Retention Specialist (agent)"]
        LEAD["Nadia Kusuma - Retention Team Lead (lead)"]
        ADMIN["Raka Pratama - System Administrator (admin)"]
    end

    SYS["Platform RetainOps (FastAPI + PyTorch + SQLite)"]

    DS -->|"Artefak churn_model.pth"| SYS
    AGENT -->|"Tindak lanjut kasus & simulasi"| SYS
    LEAD -->|"Supervisi kasus, batch CSV & audit"| SYS
    ADMIN -->|"Kelola akun RBAC & tata kelola"| SYS
    SYS -->|"Laporan KPI MRR & ekspor CSV"| EXEC
```

---

## 2. Kartu Persona Pengguna Mendalam

Ketiga persona di bawah ini selaras langsung dengan akun demo deterministik yang diinisialisasi oleh `backend/app/seed.py`.

### 2.1 Persona 1: Bima Saputra — Retention Specialist (`agent`)

| Atribut Profil | Rincian |
| :--- | :--- |
| **Akun Sistem Seed** | Username: `agent` / Nama Tampilan: `Bima Saputra (Retention Specialist)` |
| **Unit Kerja** | Tim Outbound Customer Retention (Shift Operasional Harian) |
| **Frekuensi Penggunaan** | Sepanjang jam kerja harian (intensitas tinggi pada tab **02 Antrean Pelanggan**, **03 Kasus Retensi**, dan **04 Simulasi Skor**) |
| **Target Kerja** | Menghubungi akun berisiko tinggi sebelum berhenti berlangganan dan mencapai rasio penyelamatan (*retained*) setinggi mungkin |

- **Tanggung Jawab Harian:**
  - Memeriksa daftar pelanggan berisiko tinggi yang belum memiliki kasus penanganan aktif.
  - Membuka kasus retensi baru (`POST /api/cases`), menghubungi pelanggan melalui telepon/kanal resmi, dan menggali keluhan layanan atau tarif.
  - Menjalankan simulasi interaktif (`POST /api/predict`) saat berdiskusi dengan pelanggan untuk menguji dampak migrasi ke kontrak 1–2 tahun atau pembayaran otomatis terhadap penurunan risiko churn.
  - Memperbarui status kasus secara bertahap (`Open -> Contacted -> Offer Sent -> Retained / Churned`) sambil menuliskan catatan hasil interaksi.
  - Mengunduh CSV antrean pelanggan terfilter (`GET /api/customers/export.csv`) untuk daftar panggil harian atau menguji batch CSV tanpa mengubah direktori utama (`persist_customers=false`).
- **Titik Masalah (*Pain Points*):**
  - Sebelum RetainOps, daftar pelanggan tidak memiliki urutan keparahan yang jelas sehingga waktu habis menghubungi pelanggan yang sebenarnya setia.
  - Sulit menentukan penawaran yang tepat ketika berbicara dengan pelanggan jika tidak mengetahui apakah pemicu risikonya berasal dari jenis kontrak bulanan, ketiadaan *Tech Support*, atau metode pembayaran *Electronic check*.
  - Khawatir tidak sengaja menimpa kasus yang sedang ditangani rekan satu tim.
- **Kebutuhan Sistem di RetainOps:**
  - Tabel antrean dengan bilah visual probabilitas churn, lencana warna kategori risiko, dan tombol cepat **Buka Kasus**.
  - Kotak **Rekomendasi Penawaran Sistem** dan **3 Faktor Kontribusi Terbesar** yang langsung terbaca dalam hitungan detik.
  - Pembatasan sistem otomatis yang mencegah pembukaan kasus aktif ganda (`HTTP 409`) dan memastikan agen hanya mengubah kasus miliknya sendiri atau yang belum ditugaskan.

---

### 2.2 Persona 2: Nadia Kusuma — Retention Team Lead (`lead`)

| Atribut Profil | Rincian |
| :--- | :--- |
| **Akun Sistem Seed** | Username: `lead` / Nama Tampilan: `Nadia Kusuma (Retention Lead)` |
| **Unit Kerja** | Koordinator & Supervisor Operasional Tim Retensi |
| **Frekuensi Penggunaan** | Harian (awal shift, evaluasi tengah hari, dan penutupan laporan mingguan pada seluruh tab **01** s.d. **06**) |
| **Target Kerja** | Menjaga eksposur MRR risiko tinggi tetap terkendali, menyeimbangkan beban kasus antar-agen, dan menjamin kualitas proses tim |

- **Tanggung Jawab Harian:**
  - Memantau ringkasan KPI eksekutif (`GET /api/dashboard/summary`), khususnya jumlah akun risiko tinggi, eksposur MRR dalam USD, serta persentase keberhasilan retensi.
  - Mendaftarkan atau memperbarui profil pelanggan individual (`POST /api/customers`) maupun mengunggah berkas CSV mingguan dengan opsi simpan ke direktori aktif (`POST /api/batch/csv` dengan `persist_customers=true`).
  - Menugaskan kasus yang belum memiliki petugas (`assigned_to = null`, seperti `RET-2026-0006`) atau mengalihkan kasus eskalasi bernilai tagihan tinggi (`> USD 100/bulan`) kepada petugas senior.
  - Meninjau kualitas penyelesaian kasus dan membuka kembali (*reopen*) kasus berstatus `Retained` atau `Churned` kembali menjadi `Open` apabila ditemukan kebutuhan verifikasi ulang.
  - Memeriksa **Jejak Audit Terbaru** (`GET /api/audit-logs`) pada tab **06 Audit & Akun** untuk memantau aktivitas impor, ekspor, dan perubahan status kasus.
- **Titik Masalah (*Pain Points*):**
  - Membutuhkan waktu lama untuk menggabungkan data tagihan pelanggan dengan skor model ML secara manual setiap kali ada pembaruan daftar pelanggan.
  - Kesulitan melacak siapa yang mengubah status kasus atau kapan sebuah ekspor data pelanggan dilakukan.
  - Kasus yang terlanjur ditutup secara keliru oleh agen tidak dapat dibuka kembali dengan tertib tanpa pengawasan supervisor.
- **Kebutuhan Sistem di RetainOps:**
  - Bilah proporsi eksposur MRR 3 segmen (*Swiss 1px-ruled MRR Exposure Bar*) untuk membaca risiko pendapatan secara instan.
  - Fitur impor batch CSV hingga 500 baris sekaligus yang langsung memperbarui direktori pelanggan dan menghitung ulang KPI dashboard.
  - Hak eksklusif supervisor untuk mengalihkan `assigned_to`, membuka kembali status terminal ke `Open`, dan meninjau `audit_logs` tanpa perlu memiliki hak manajemen akun sistem tingkat administrator.

---

### 2.3 Persona 3: Raka Pratama — System Administrator (`admin`)

| Atribut Profil | Rincian |
| :--- | :--- |
| **Akun Sistem Seed** | Username: `admin` / Nama Tampilan: `Raka Pratama (System Admin)` |
| **Unit Kerja** | IT Internal Platform & Access Governance |
| **Frekuensi Penggunaan** | Berkala saat *onboarding/offboarding* staf, audit keamanan, pemeliharaan deployment, dan pemantauan kesehatan layanan |
| **Target Kerja** | Menjamin ketersediaan layanan, kepatuhan prinsip *least privilege*, dan keutuhan rekam jejak audit |

- **Tanggung Jawab Harian & Berkala:**
  - Mengelola siklus hidup akun pengguna internal: melihat seluruh akun (`GET /api/users`), membuat akun staf baru dengan peran yang sesuai (`POST /api/users`), serta menonaktifkan akun personel yang berpindah divisi (`PATCH /api/users/{id}/status`).
  - Memastikan konfigurasi variabel lingkungan (`SECRET_KEY`, `TOKEN_TTL_HOURS`, `DATABASE_PATH`, `MODEL_PATH`, `CORS_ORIGINS`) aman pada deployment Docker maupun server internal.
  - Mengaudit kejadian keamanan pada `audit_logs`, seperti percobaan gagal masuk (`AUTH_FAILED`), percobaan masuk dari akun nonaktif (`AUTH_BLOCKED_INACTIVE`), dan perubahan status pengguna (`USER_STATUS_UPDATED`).
  - Memantau endpoint kesehatan sistem (`GET /api/health`) untuk memastikan keterhubungan SQLite dan ketersediaan `churn_model.pth`.
- **Titik Masalah (*Pain Points*):**
  - Risiko kebocoran akses apabila mantan anggota tim masih dapat menggunakan akun lama atau token lama tetap diterima setelah akun dinonaktifkan.
  - Risiko kesalahan manusia di mana seorang administrator tidak sengaja menonaktifkan akunnya sendiri dan kehilangan akses administrasi.
  - Kerumitan deployment aplikasi web modern yang biasanya menuntut instalasi pipeline build Node.js terpisah di server produksi.
- **Kebutuhan Sistem di RetainOps:**
  - Pemeriksaan status `is_active` secara langsung ke database pada setiap permintaan terautentikasi (`get_current_user`), sehingga penonaktifan akun mencabut akses saat itu juga meskipun token belum kedaluwarsa.
  - Validasi pencegah penonaktifan diri sendiri (`HTTP 409 Conflict` jika `user_id == actor["id"]`).
  - Paket aplikasi mandiri berbasis satu proses Python/Docker yang menyajikan REST API sekaligus aset statis frontend.

---

## 3. Matriks Hak Akses RBAC Lengkap

Tabel berikut merangkum pemetaan otorisasi yang ditegakkan secara ketat di lapisan API (`backend/app/main.py` & `backend/app/services.py`) dan disinkronkan pada antarmuka (`frontend/app.js`):

| Operasi / Kemampuan Sistem | Endpoint API | `agent` | `lead` | `admin` | Catatan Penegakan Aturan |
| :--- | :--- | :---: | :---: | :---: | :--- |
| Cek kesehatan infrastruktur | `GET /api/health` | Diizinkan | Diizinkan | Diizinkan | Publik untuk *healthcheck* kontainer/monitoring |
| Login & verifikasi profil sesi aktif | `POST /api/auth/login`, `GET /api/auth/me` | Diizinkan | Diizinkan | Diizinkan | Akun `is_active=0` ditolak `403` saat login & `401` pada token aktif |
| Lihat dashboard KPI & spesifikasi model | `GET /api/dashboard/summary`, `GET /api/model-info` | Diizinkan | Diizinkan | Diizinkan | Tersedia pada Tab `01 Ringkasan` |
| Lihat, cari, filter & nilai ulang pelanggan | `GET /api/customers`, `POST /api/customers/{id}/assess` | Diizinkan | Diizinkan | Diizinkan | Tersedia pada Tab `02 Antrean Pelanggan` |
| Ekspor CSV antrean & unduh sampel CSV | `GET /api/customers/export.csv`, `GET /api/batch/sample.csv` | Diizinkan | Diizinkan | Diizinkan | Setiap ekspor antrean dicatat sebagai `EXPORT_CSV` di audit log |
| Tambah / perbarui profil pelanggan (`upsert`) | `POST /api/customers` | **Ditolak (`403`)** | Diizinkan | Diizinkan | Tombol `+ Tambah / Perbarui Pelanggan` disembunyikan bagi `agent` |
| Simulasi prediksi tunggal & batch JSON | `POST /api/predict`, `POST /api/predict/batch` | Diizinkan | Diizinkan | Diizinkan | Mencatat riwayat skor ke `churn_assessments` |
| Batch CSV mode simulasi (`persist_customers=false`) | `POST /api/batch/csv` | Diizinkan | Diizinkan | Diizinkan | Tidak mengubah tabel `customers` |
| Batch CSV mode simpan (`persist_customers=true`) | `POST /api/batch/csv` | **Ditolak (`403`)** | Diizinkan | Diizinkan | Kotak centang simpan dinonaktifkan bagi `agent` di UI |
| Buka kasus retensi untuk diri sendiri / tanpa petugas | `POST /api/cases` | Diizinkan | Diizinkan | Diizinkan | Bagi `agent`, kasus otomatis ditugaskan ke dirinya sendiri |
| Buka atau alihkan kasus ke petugas lain | `POST /api/cases`, `PATCH /api/cases/{id}` | **Ditolak (`403`)** | Diizinkan | Diizinkan | `agent` hanya boleh memperbarui kasus miliknya atau yang belum ditugaskan |
| Transisi siklus normal (`Open` s.d. `Retained`/`Churned`) | `PATCH /api/cases/{id}` | Diizinkan | Diizinkan | Diizinkan | Wajib mematuhi graf `ALLOWED_TRANSITIONS` (`409` bila melompat) |
| Buka kembali (*reopen*) kasus terminal ke `Open` | `PATCH /api/cases/{id}` | **Ditolak (`409`)** | Diizinkan | Diizinkan | Menghapus `closed_at` dan mencatat alasan pembukaan ulang di `case_notes` |
| Tinjau daftar jejak audit operasional | `GET /api/audit-logs` | **Ditolak (`403`)** | Diizinkan | Diizinkan | Tab `06 Audit & Akun` hanya dirender untuk `lead` dan `admin` |
| Lihat daftar staf, tambah akun, ubah status aktif | `GET /api/users`, `POST /api/users`, `PATCH /api/users/{id}/status` | **Ditolak (`403`)** | **Ditolak (`403`)** | Diizinkan | `admin` ditolak `409` bila mencoba menonaktifkan dirinya sendiri |
