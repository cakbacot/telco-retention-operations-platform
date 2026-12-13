# Pemodelan Use Case (Use Case Diagram & Spesifikasi)

Dokumen ini mendefinisikan interaksi antara tiga aktor operasional **RetainOps** (*Retention Specialist*, *Retention Team Lead*, dan *System Administrator*) dengan fungsionalitas utama sistem (`UC-01` s.d. `UC-10`) yang tertelusur langsung ke kebutuhan fungsional (`FR-01` s.d. `FR-14`).

---

## 1. Diagram Use Case

```mermaid
flowchart LR
    AGENT(["Retention Specialist (agent)"])
    LEAD(["Retention Team Lead (lead)"])
    ADMIN(["System Administrator (admin)"])

    subgraph RetainOps["Sistem RetainOps"]
        UC01["UC-01: Autentikasi Sesi (Login/Logout)"]
        UC02["UC-02: Memantau Dashboard KPI & MRR"]
        UC03["UC-03: Mengelola Antrean & Ekspor Pelanggan"]
        UC04["UC-04: Registrasi / Pembaruan Profil Pelanggan"]
        UC05["UC-05: Simulasi Skor Churn Tunggal"]
        UC06["UC-06: Evaluasi & Impor Batch CSV"]
        UC07["UC-07: Membuka & Menindaklanjuti Kasus Retensi"]
        UC08["UC-08: Penugasan & Pembukaan Ulang Kasus"]
        UC09["UC-09: Meninjau Log Audit Operasional"]
        UC10["UC-10: Mengelola Akun & Status Staf"]
    end

    AGENT --> UC01
    AGENT --> UC02
    AGENT --> UC03
    AGENT --> UC05
    AGENT --> UC06
    AGENT --> UC07

    LEAD --> UC01
    LEAD --> UC02
    LEAD --> UC03
    LEAD --> UC04
    LEAD --> UC05
    LEAD --> UC06
    LEAD --> UC07
    LEAD --> UC08
    LEAD --> UC09

    ADMIN --> UC01
    ADMIN --> UC02
    ADMIN --> UC03
    ADMIN --> UC04
    ADMIN --> UC05
    ADMIN --> UC06
    ADMIN --> UC07
    ADMIN --> UC08
    ADMIN --> UC09
    ADMIN --> UC10
```

---

## 2. Spesifikasi Use Case

### UC-01 — Autentikasi Sesi Pengguna (`FR-01`, `FR-02`)
- **Aktor:** `agent`, `lead`, `admin`
- **Prasyarat:** Pengguna memiliki akun terdaftar dan berstatus aktif (`is_active = 1`) di tabel `users`.
- **Alur Utama:**
  1. Pengguna membuka `/` dan memasukkan `username` serta `password` (atau memakai tombol isi cepat akun demo pada lingkungan lokal).
  2. Sistem mengirim `POST /api/auth/login`.
  3. Backend memverifikasi kata sandi terhadap hash `PBKDF2-HMAC-SHA256` dan menerbitkan Bearer token bertanda tangan `HMAC-SHA256` berbatas waktu (`TOKEN_TTL_HOURS`, default 12 jam).
  4. Aktivitas dicatat pada `audit_logs` (`AUTH_LOGIN`) dan UI mengarahkan pengguna ke tab `01 Ringkasan` sesuai hak akses perannya.
- **Alur Alternatif / Eksepsi:**
  - *E1 (Kredensial salah):* Backend mencatat `AUTH_FAILED` dan mengembalikan HTTP `401`.
  - *E2 (Akun nonaktif):* Backend mencatat `AUTH_BLOCKED_INACTIVE` dan mengembalikan HTTP `403`.
- **Kondisi Akhir:** Sesi aktif tersimpan di `localStorage` dan header `Authorization: Bearer <token>` terpasang pada setiap panggilan API.

### UC-02 — Memantau Dashboard KPI & Eksposur MRR (`FR-03`)
- **Aktor:** `agent`, `lead`, `admin`
- **Prasyarat:** Pengguna telah terautentikasi.
- **Alur Utama:**
  1. Sistem memanggil `GET /api/dashboard/summary` dan `GET /api/model-info`.
  2. Sistem menampilkan 4 indikator utama (Total Pelanggan, Risiko Tinggi, Eksposur MRR Risiko Tinggi, Tingkat Keberhasilan Retensi), strip proporsi MRR berdasarkan segmen risiko, distribusi siklus kasus, dan metrik validasi model `churn_model.pth`.
- **Kondisi Akhir:** Pengguna memperoleh gambaran langsung eksposur pendapatan bulanan dan kinerja retensi terkini.

### UC-03 — Mengelola Antrean Risiko & Ekspor Pelanggan (`FR-04`, `FR-09`)
- **Aktor:** `agent`, `lead`, `admin`
- **Prasyarat:** Pengguna berada di tab `02 Antrean Pelanggan`.
- **Alur Utama:**
  1. Sistem memuat `GET /api/customers` yang diurutkan otomatis dari probabilitas churn tertinggi.
  2. Pengguna menyaring berdasarkan pencarian kode/nama (`q`), segmen risiko (`risk`), atau jenis kontrak (`contract`).
  3. Pengguna dapat mengunduh hasil antrean terfilter melalui `GET /api/customers/export.csv` (`EXPORT_CSV` dicatat pada audit log).
- **Kondisi Akhir:** Daftar prioritas pelanggan tersaring dan berkas `customer_risk_queue.csv` terunduh bila diminta.

### UC-04 — Registrasi / Pembaruan Profil Pelanggan (`FR-05`)
- **Aktor:** `lead`, `admin`
- **Prasyarat:** Pengguna memiliki peran `lead` atau `admin`.
- **Alur Utama:**
  1. Pengguna membuka formulir `+ Tambah / Perbarui Pelanggan` dan mengisi `customer_code`, `full_name`, serta atribut kontrak/tagihan/layanan.
  2. Sistem mengirim `POST /api/customers`.
  3. Backend memvalidasi skema, melakukan *upsert* ke `customers`, menjalankan inferensi `ChurnModel`, menyimpan skor ke `churn_assessments`, dan mencatat `CUSTOMER_UPSERTED`.
- **Alur Alternatif / Eksepsi:**
  - *E1 (Akses `agent`):* Backend menolak dengan HTTP `403`.
  - *E2 (Validasi gagal):* Kode pelanggan tidak sesuai pola `^[A-Z0-9-]+$` atau nilai di luar batas dikembalikan HTTP `422`.

### UC-05 — Simulasi Skor Churn Tunggal (`FR-06`, `FR-07`)
- **Aktor:** `agent`, `lead`, `admin`
- **Prasyarat:** Pengguna berada di tab `04 Simulasi Skor`.
- **Alur Utama:**
  1. Pengguna mengisi 19 atribut pelanggan (atau memuat contoh data) lalu menekan `Hitung Prediksi Churn`.
  2. Jika `TotalCharges` dikosongkan, sistem menghitung otomatis `tenure x MonthlyCharges`.
  3. `POST /api/predict` mengembalikan probabilitas churn, prediksi biner (ambang `0.50`), kategori risiko (`Rendah`/`Sedang`/`Tinggi`), 3 faktor kontribusi terbesar, dan rekomendasi penawaran retensi.
  4. Riwayat simulasi tersimpan di `churn_assessments` (`source = 'manual'`) dan `audit_logs` (`PREDICT_SINGLE`).
- **Alur Alternatif / Eksepsi:** Input di luar rentang (`tenure` 0–100, `MonthlyCharges` 0–500) atau kategori tak valid ditolak HTTP `422`.

### UC-06 — Evaluasi & Impor Batch CSV (`FR-08`, `FR-09`)
- **Aktor:** `agent` (mode simulasi saja), `lead`, `admin` (mode simulasi & simpan direktori)
- **Prasyarat:** Pengguna berada di tab `05 Batch CSV` dan memiliki berkas CSV (1–500 baris).
- **Alur Utama:**
  1. Pengguna dapat mengunduh template contoh melalui `GET /api/batch/sample.csv`.
  2. Pengguna mengunggah berkas CSV atau menempel isi CSV, memilih opsi simpan ke direktori (khusus `lead`/`admin`), lalu menekan `Proses Batch CSV`.
  3. `POST /api/batch/csv` memvalidasi setiap baris, menghitung skor model, menyimpan ke `customers` bila `persist_customers = true`, mencatat `BATCH_CSV_SCORED`, dan menampilkan hasil terurut dari risiko tertinggi.
- **Alur Alternatif / Eksepsi:**
  - *E1 (`agent` meminta `persist_customers = true`):* Ditolak HTTP `403`.
  - *E2 (Baris kosong, > 500 baris, atau format kolom salah):* Ditolak HTTP `422` beserta nomor baris bermasalah.

### UC-07 — Membuka & Menindaklanjuti Kasus Retensi (`FR-10`, `FR-11`)
- **Aktor:** `agent`, `lead`, `admin`
- **Prasyarat:** Pelanggan terdaftar pada direktori `customers`.
- **Alur Utama:**
  1. Dari antrean pelanggan, pengguna menekan `Buka Kasus` (`POST /api/cases`) sehingga terbentuk kasus berstatus `Open` (`RET-2026-xxxx`) dengan penawaran rekomendasi otomatis.
  2. Pada tab `03 Kasus Retensi`, petugas memilih kasus, memilih status lanjutan yang sah (`Open` -> `Contacted` -> `Offer Sent` -> `Retained`/`Churned`), menuliskan catatan interaksi wajib (min. 3 karakter), lalu menekan `Simpan Pembaruan Kasus` (`PATCH /api/cases/{id}`).
  3. Sistem memperbarui `retention_cases`, menambah baris baru di `case_notes`, menetapkan `closed_at` bila mencapai status terminal, dan mencatat `CASE_UPDATED`.
- **Alur Alternatif / Eksepsi:**
  - *E1 (Duplikasi kasus aktif):* Membuka kasus baru saat pelanggan masih memiliki kasus aktif ditolak HTTP `409`.
  - *E2 (Transisi tidak sah):* Lompatan seperti `Open` -> `Retained` ditolak HTTP `409`.
  - *E3 (Pelanggaran kepemilikan):* `agent` mengubah kasus milik petugas lain ditolak HTTP `403`.

### UC-08 — Penugasan Petugas & Pembukaan Kembali Kasus (`FR-12`)
- **Aktor:** `lead`, `admin`
- **Prasyarat:** Kasus retensi tersedia pada tab `03 Kasus Retensi`.
- **Alur Utama:**
  1. Supervisor memilih petugas aktif dari daftar `GET /api/users/assignees` pada panel detail kasus.
  2. Untuk kasus berstatus terminal (`Retained` atau `Churned`), supervisor dapat memilih status `Open` disertai catatan alasan audit, lalu menyimpan (`PATCH /api/cases/{id}`).
- **Alur Alternatif / Eksepsi:** `agent` yang mencoba mengalihkan kasus ditolak HTTP `403`, dan percobaan membuka kembali kasus terminal ditolak HTTP `409`.

### UC-09 — Meninjau Log Audit Operasional (`FR-13`)
- **Aktor:** `lead`, `admin`
- **Prasyarat:** Pengguna membuka tab `06 Audit & Akun`.
- **Alur Utama:** Sistem memanggil `GET /api/audit-logs?limit=80` dan menampilkan tabel kronologis aktivitas terbaru (pelaku, peran, aksi, entitas, rincian JSON, dan stempel waktu UTC).
- **Alur Alternatif / Eksepsi:** Permintaan langsung dari `agent` ditolak HTTP `403`.

### UC-10 — Mengelola Akun & Status Staf (`FR-14`)
- **Aktor:** `admin`
- **Prasyarat:** Pengguna masuk dengan peran `admin`.
- **Alur Utama:**
  1. Sistem menampilkan daftar pengguna dari `GET /api/users`.
  2. Admin dapat menambahkan akun baru (`POST /api/users`) dengan password minimal 8 karakter atau menonaktifkan/mengaktifkan kembali akun staf (`PATCH /api/users/{id}/status`).
- **Alur Alternatif / Eksepsi:**
  - *E1 (Duplikasi username):* Ditolak HTTP `409`.
  - *E2 (Menonaktifkan diri sendiri):* Ditolak HTTP `409`.
  - *E3 (Akses `lead` atau `agent`):* Ditolak HTTP `403`.
