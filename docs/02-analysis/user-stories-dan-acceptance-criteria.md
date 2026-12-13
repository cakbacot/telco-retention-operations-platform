# User Stories & Acceptance Criteria — RetainOps

| Atribut Dokumen | Keterangan |
| :--- | :--- |
| **Produk** | RetainOps — Telco Customer Retention & Churn Operations Platform (`v2.0.0`) |
| **Cakupan User Story** | `US-01` s.d. `US-12` (terpetakan penuh ke `FR-01` s.d. `FR-14`) |
| **Format Kriteria Penerimaan** | *Behavior-Driven Development (BDD)* — **Given / When / Then** |
| **Dokumen Terkait** | [Kebutuhan Fungsional & Non-Fungsional](kebutuhan-fungsional-nonfungsional.md), [Use Case](use-case.md), [Stakeholder & Persona](../01-product/stakeholder-dan-persona.md) |

---

## Ringkasan Pemetaan User Stories ke Kebutuhan Fungsional

| ID User Story | Judul Ringkas | Peran Utama | Kaitan FR |
| :--- | :--- | :--- | :--- |
| **US-01** | Masuk ke sistem sesuai peran kerja | `agent`, `lead`, `admin` | `FR-01`, `FR-02` |
| **US-02** | Memantau eksposur MRR berisiko dan tingkat keberhasilan retensi di dashboard | `agent`, `lead`, `admin` | `FR-03` |
| **US-03** | Mencari dan memfilter antrean prioritas pelanggan berisiko tinggi | `agent`, `lead`, `admin` | `FR-04` |
| **US-04** | Menambahkan atau memperbarui profil pelanggan di direktori | `lead`, `admin` | `FR-05` |
| **US-05** | Menjalankan simulasi skor churn tunggal beserta faktor penjelas & rekomendasi aksi | `agent`, `lead`, `admin` | `FR-06`, `FR-07` |
| **US-06** | Mengunggah berkas CSV pelanggan untuk pemeringkatan risiko massal | `agent`, `lead`, `admin` | `FR-08` |
| **US-07** | Mengekspor daftar antrean risiko pelanggan ke CSV untuk pelaporan | `agent`, `lead`, `admin` | `FR-09` |
| **US-08** | Membuka kasus retensi baru langsung dari antrean pelanggan berisiko | `agent`, `lead`, `admin` | `FR-10` |
| **US-09** | Memperbarui status tindak lanjut kasus dan mencatat hasil kontak pelanggan | `agent`, `lead`, `admin` | `FR-11` |
| **US-10** | Menugaskan petugas dan membuka kembali kasus yang telah ditutup | `lead`, `admin` | `FR-12` |
| **US-11** | Meninjau log audit aktivitas sistem | `lead`, `admin` | `FR-13` |
| **US-12** | Mengelola pembuatan dan status aktif akun staf | `admin` | `FR-14` |

---

## Rincian User Stories & Skenario Acceptance Criteria

### US-01 — Masuk ke sistem sesuai peran kerja
- **Kaitan Kebutuhan:** `FR-01`, `FR-02`
- **Narasi:** *Sebagai* staf operasional retensi (`agent`, `lead`, atau `admin`), *saya ingin* masuk ke ruang kerja RetainOps menggunakan akun terautentikasi sesuai peran saya, *sehingga* saya hanya mengakses fitur dan data yang sesuai dengan tanggung jawab serta kewenangan jabatan saya.
- **Acceptance Criteria:**
  1. **Skenario 1 — Login berhasil dan pemuatan tab sesuai peran:**
     - **Given** pengguna memiliki akun aktif dengan peran `agent` (`username: "agent"`) dan berada pada layar login,
     - **When** pengguna mengirimkan kredensial yang benar ke `POST /api/auth/login`,
     - **Then** sistem mengembalikan `HTTP 200` berisi Bearer `access_token` dan profil pengguna, mencatat `AUTH_LOGIN` ke `audit_logs`, serta menampilkan 5 tab kerja utama tanpa tab `06 Audit & Akun`.
  2. **Skenario 2 — Kredensial tidak valid ditolak:**
     - **Given** pengguna berada pada layar login,
     - **When** pengguna memasukkan password yang tidak cocok dengan hash `PBKDF2-HMAC-SHA256` di database,
     - **Then** sistem menolak permintaan dengan `HTTP 401`, menampilkan pesan *"Username atau password tidak sesuai."*, dan mencatat kejadian `AUTH_FAILED`.
  3. **Skenario 3 — Akun nonaktif diblokir dari akses:**
     - **Given** akun staf telah diubah menjadi `is_active = false` oleh administrator,
     - **When** staf tersebut mencoba login atau mengirim permintaan API menggunakan token sesi sebelumnya,
     - **Then** percobaan login ditolak dengan `HTTP 403` (`AUTH_BLOCKED_INACTIVE`) dan permintaan API dengan token lama ditolak `HTTP 401`.

---

### US-02 — Memantau eksposur MRR berisiko dan tingkat keberhasilan retensi di dashboard
- **Kaitan Kebutuhan:** `FR-03`
- **Narasi:** *Sebagai* Retention Team Lead atau Retention Specialist, *saya ingin* melihat ringkasan jumlah pelanggan berisiko tinggi, besaran MRR yang terekspos, distribusi status kasus, dan performa model prediksi pada satu halaman dashboard, *sehingga* saya dapat menilai urgensi risiko pendapatan dan efektivitas intervensi tim secara cepat.
- **Acceptance Criteria:**
  1. **Skenario 1 — Konsistensi metrik KPI dan proporsi eksposur MRR:**
     - **Given** pengguna telah terautentikasi dan membuka tab `01 Ringkasan`,
     - **When** antarmuka memanggil `GET /api/dashboard/summary`,
     - **Then** sistem menampilkan total pelanggan terpantau, jumlah akun risiko tinggi (`>= 65%`), nilai eksposur MRR per segmen (`Tinggi`, `Sedang`, `Rendah`) pada bilah proporsi visual, serta persentase `Tingkat Retensi Berhasil` berdasarkan rasio `Retained / (Retained + Churned)`.
  2. **Skenario 2 — Transparansi metrik validasi model PyTorch:**
     - **Given** pengguna berada pada tab `01 Ringkasan`,
     - **When** antarmuka memuat `GET /api/model-info`,
     - **Then** panel spesifikasi model menampilkan nama artefak `churn_model.pth` beserta perbandingan metrik data latih (`n=5.634`, ROC-AUC `0.8492`) dan data uji (`n=1.409`, ROC-AUC `0.8418`, Recall `78.34%`).

---

### US-03 — Mencari dan memfilter antrean prioritas pelanggan berisiko tinggi
- **Kaitan Kebutuhan:** `FR-04`
- **Narasi:** *Sebagai* Retention Specialist (`agent`), *saya ingin* melihat daftar pelanggan yang otomatis diurutkan dari probabilitas churn tertinggi serta menyaringnya berdasarkan nama/kode, kategori risiko, dan jenis kontrak, *sehingga* saya dapat menghubungi pelanggan paling kritis terlebih dahulu.
- **Acceptance Criteria:**
  1. **Skenario 1 — Pengurutan prioritas risiko tertinggi secara default:**
     - **Given** direktori menyimpan pelanggan dengan berbagai tingkat skor churn,
     - **When** pengguna membuka tab `02 Antrean Pelanggan` (`GET /api/customers`),
     - **Then** baris pelanggan ditampilkan berurutan dari `churn_probability` tertinggi ke terendah lengkap dengan informasi kontrak, layanan internet, tenure, tagihan bulanan, lencana risiko, dan nomor kasus aktif (jika ada).
  2. **Skenario 2 — Kombinasi pencarian teks dan filter segmen:**
     - **Given** pengguna berada pada tab `02 Antrean Pelanggan`,
     - **When** pengguna memilih filter `Segmen Risiko = Tinggi` dan `Jenis Kontrak = Month-to-month` atau mengetik kata kunci kode/nama pada kolom pencarian,
     - **Then** sistem hanya menampilkan pelanggan yang memenuhi seluruh kriteria filter tersebut, atau menampilkan pesan kondisi kosong (*empty state*) apabila tidak ada data yang cocok.

---

### US-04 — Menambahkan atau memperbarui profil pelanggan di direktori
- **Kaitan Kebutuhan:** `FR-05`
- **Narasi:** *Sebagai* Retention Team Lead (`lead`) atau System Administrator (`admin`), *saya ingin* mendaftarkan pelanggan baru atau memperbarui atribut langganan pelanggan yang sudah ada beserta perhitungan skor risikonya secara otomatis, *sehingga* direktori operasional selalu mencerminkan profil pelanggan terkini.
- **Acceptance Criteria:**
  1. **Skenario 1 — Registrasi pelanggan baru & penilaian otomatis oleh supervisor:**
     - **Given** pengguna masuk dengan peran `lead` atau `admin` dan membuka form `+ Tambah / Perbarui Pelanggan`,
     - **When** pengguna mengisi `customer_code` valid (mis. `CUST-1031`), nama lengkap, dan atribut layanan lalu mengirim `POST /api/customers`,
     - **Then** sistem menyimpan profil ke tabel `customers`, menjalankan evaluasi model PyTorch ke tabel `churn_assessments`, mencatat `CUSTOMER_UPSERTED` ke log audit, dan mengembalikan `HTTP 201` beserta kategori risiko terbarunya.
  2. **Skenario 2 — Pembaruan (*upsert*) pada kode pelanggan yang sudah ada:**
     - **Given** `customer_code` `CUST-1001` sudah terdaftar di database,
     - **When** `lead` mengirim `POST /api/customers` dengan `customer_code: "CUST-1001"` dan perubahan jenis kontrak menjadi `One year`,
     - **Then** sistem memperbarui baris pelanggan yang ada tanpa membuat duplikat, menyimpan rekaman penilaian skor baru, dan memperbarui posisi pelanggan di antrean risiko.
  3. **Skenario 3 — Pembatasan akses bagi peran `agent`:**
     - **Given** pengguna masuk dengan peran `agent`,
     - **When** pengguna mencoba memanggil `POST /api/customers` secara langsung,
     - **Then** sistem menolak permintaan dengan `HTTP 403 Forbidden`.

---

### US-05 — Menjalankan simulasi skor churn tunggal beserta faktor penjelas & rekomendasi aksi
- **Kaitan Kebutuhan:** `FR-06`, `FR-07`
- **Narasi:** *Sebagai* Retention Specialist (`agent`), *saya ingin* memasukkan atau memodifikasi atribut pelanggan pada simulator interaktif untuk melihat perubahan probabilitas churn, 3 faktor penyebab utama, dan rekomendasi penawaran retensi, *sehingga* saya dapat menyiapkan skema negosiasi yang efektif saat berbicara dengan pelanggan.
- **Acceptance Criteria:**
  1. **Skenario 1 — Evaluasi skenario pelanggan berisiko dengan `TotalCharges` otomatis:**
     - **Given** pengguna berada pada tab `04 Simulasi Skor`, mengisi `tenure = 2`, `MonthlyCharges = 85.50`, `Contract = Month-to-month`, `InternetService = Fiber optic`, `PaymentMethod = Electronic check`, dan membiarkan kolom `Total Tagihan` kosong,
     - **When** pengguna menekan tombol **Hitung Prediksi Churn** (`POST /api/predict`),
     - **Then** sistem menghitung `TotalCharges = 171.0` secara otomatis, mengembalikan probabilitas `>= 65%` (`risk_category = "Tinggi"`, `prediction = "Yes"`), menampilkan 3 faktor kontribusi terbesar beserta arah efeknya, serta menampilkan rekomendasi penawaran konversi kontrak 1 tahun diskon 15%.
  2. **Skenario 2 — Penolakan nilai atribut di luar batas validasi:**
     - **Given** permintaan dikirim ke `POST /api/predict`,
     - **When** payload memuat `tenure = -1`, `tenure = 101`, `MonthlyCharges = 501`, atau jenis kontrak tidak sah seperti `"Weekly"`,
     - **Then** sistem menolak permintaan dengan kode `HTTP 422 Unprocessable Entity` tanpa menulis data penilaian yang cacat.

---

### US-06 — Mengunggah berkas CSV pelanggan untuk pemeringkatan risiko massal
- **Kaitan Kebutuhan:** `FR-08`
- **Narasi:** *Sebagai* Retention Team Lead (`lead`) atau Retention Specialist (`agent`), *saya ingin* mengunggah berkas CSV berisi ratusan profil pelanggan sekaligus untuk dinilai dan diurutkan berdasarkan risiko churn, *sehingga* evaluasi portofolio periodik dapat diselesaikan dalam hitungan detik tanpa input satu per satu.
- **Acceptance Criteria:**
  1. **Skenario 1 — Simulasi batch CSV oleh `agent` (`persist_customers = false`):**
     - **Given** `agent` memilih atau menempelkan berkas CSV valid berisi 5 pelanggan pada tab `05 Batch CSV` dengan opsi simpan direktori tidak dicentang,
     - **When** pengguna menekan **Proses Batch CSV** (`POST /api/batch/csv`),
     - **Then** sistem mengembalikan `HTTP 200` berisi daftar pelanggan terurut dari probabilitas churn tertinggi ke terendah beserta rekomendasi tindakan masing-masing tanpa mengubah isi tabel `customers`.
  2. **Skenario 2 — Impor batch CSV sekaligus penyimpanan ke direktori oleh `lead` (`persist_customers = true`):**
     - **Given** `lead` mengunggah berkas CSV valid dan mencentang opsi **Simpan / perbarui ke direktori pelanggan**,
     - **When** permintaan `POST /api/batch/csv` dengan `persist_customers: true` diproses,
     - **Then** seluruh profil pelanggan pada CSV disimpan/diperbarui ke tabel `customers`, skor dicatat ke `churn_assessments`, log audit `BATCH_CSV_SCORED` direkam, dan pelanggan baru langsung muncul di antrean pelanggan serta KPI dashboard.
  3. **Skenario 3 — Penolakan simpan direktori oleh `agent` dan validasi baris CSV rusak:**
     - **Given** permintaan `POST /api/batch/csv` dikirimkan,
     - **When** `agent` mengirim `persist_customers: true` **atau** berkas CSV memuat baris dengan nilai atribut tidak valid / jumlah baris melebihi `MAX_BATCH_ROWS` (`500`),
     - **Then** sistem mengembalikan `HTTP 403` untuk pelanggaran wewenang `agent`, atau `HTTP 422` beserta informasi nomor baris yang gagal divalidasi.

---

### US-07 — Mengekspor daftar antrean risiko pelanggan ke CSV untuk pelaporan
- **Kaitan Kebutuhan:** `FR-09`
- **Narasi:** *Sebagai* Retention Specialist atau Retention Team Lead, *saya ingin* mengekspor daftar antrean pelanggan sesuai filter risiko/kontrak ke berkas CSV serta dapat mengunduh template CSV contoh, *sehingga* saya dapat membagikan laporan prioritas retensi atau menyiapkan format impor massal tanpa kesalahan kolom.
- **Acceptance Criteria:**
  1. **Skenario 1 — Ekspor antrean pelanggan terfilter:**
     - **Given** pengguna menerapkan filter `Segmen Risiko = Tinggi` pada tab `02 Antrean Pelanggan`,
     - **When** pengguna menekan tombol **Ekspor Antrean CSV** (`GET /api/customers/export.csv?risk=Tinggi`),
     - **Then** sistem mengunduh berkas `customer_risk_queue.csv` yang hanya berisi pelanggan berisiko tinggi terurut dari skor tertinggi dan mencatat aksi `EXPORT_CSV` di `audit_logs`.
  2. **Skenario 2 — Unduh template CSV contoh:**
     - **Given** pengguna berada pada tab `05 Batch CSV`,
     - **When** pengguna menekan tombol **Unduh Template CSV Contoh** (`GET /api/batch/sample.csv`),
     - **Then** sistem mengunduh berkas `sample_batch_customers.csv` berisi header standar 21 kolom dan 5 contoh baris pelanggan realistis.

---

### US-08 — Membuka kasus retensi baru langsung dari antrean pelanggan berisiko
- **Kaitan Kebutuhan:** `FR-10`
- **Narasi:** *Sebagai* Retention Specialist (`agent`), *saya ingin* membuka kasus retensi langsung dari baris pelanggan berisiko pada antrean kerja dengan jaminan tidak ada duplikasi kasus aktif, *sehingga* setiap pelanggan berisiko ditangani oleh satu alur kasus yang jelas.
- **Acceptance Criteria:**
  1. **Skenario 1 — Pembukaan kasus baru berhasil:**
     - **Given** seorang pelanggan di antrean belum memiliki kasus aktif (atau kasus terdahulunya sudah berstatus `Retained`/`Churned`),
     - **When** pengguna menekan tombol **Buka Kasus** (`POST /api/cases`),
     - **Then** sistem menerbitkan kasus baru dengan nomor format `RET-2026-XXXX`, status awal `Open`, prioritas otomatis sesuai kategori risiko, rekomendasi penawaran terisi otomatis, menugaskan ke `agent` pembuat, serta menulis catatan awal di `case_notes` (`HTTP 201`).
  2. **Skenario 2 — Pencegahan duplikasi kasus aktif:**
     - **Given** pelanggan sudah memiliki kasus retensi berstatus `Open`, `Contacted`, atau `Offer Sent`,
     - **When** pengguna mana pun mencoba mengirim `POST /api/cases` untuk `customer_id` yang sama,
     - **Then** sistem menolak permintaan dengan `HTTP 409 Conflict` disertai detail nomor dan status kasus yang sedang aktif.

---

### US-09 — Memperbarui status tindak lanjut kasus dan mencatat hasil kontak pelanggan
- **Kaitan Kebutuhan:** `FR-11`
- **Narasi:** *Sebagai* Retention Specialist (`agent`), *saya ingin* memperbarui perkembangan status kasus retensi tahap demi tahap beserta catatan wajib hasil interaksi dengan pelanggan, *sehingga* seluruh kronologi negosiasi terdokumentasi dan tidak ada langkah prosedur yang terlewat.
- **Acceptance Criteria:**
  1. **Skenario 1 — Transisi status bertahap yang sah beserta pencatatan waktu tutup:**
     - **Given** sebuah kasus berstatus `Open` ditugaskan kepada `agent` yang sedang login (atau belum ditugaskan),
     - **When** `agent` memperbarui status secara berurutan dari `Open` ke `Contacted`, lalu `Offer Sent`, hingga `Retained` melalui `PATCH /api/cases/{id}` dengan menyertakan `note` pada setiap langkah,
     - **Then** setiap permintaan mengembalikan `HTTP 200`, menambah baris baru pada lini masa `notes`, mengisi stempel waktu `closed_at` saat status mencapai `Retained`, dan memperbarui tingkat keberhasilan retensi di dashboard.
  2. **Skenario 2 — Penolakan lompatan status di luar aturan *state machine*:**
     - **Given** sebuah kasus masih berstatus `Open`,
     - **When** pengguna mencoba langsung mengubah status menjadi `Retained` atau `Offer Sent` tanpa melalui `Contacted`,
     - **Then** sistem menolak pembaruan dengan `HTTP 409 Conflict` dan mempertahankan status kasus tetap `Open`.
  3. **Skenario 3 — Perlindungan kepemilikan kasus antar-agen:**
     - **Given** sebuah kasus telah ditugaskan kepada petugas lain (mis. milik `lead`),
     - **When** `agent` mencoba memperbarui kasus tersebut melalui `PATCH /api/cases/{id}`,
     - **Then** sistem menolak permintaan dengan `HTTP 403 Forbidden`.

---

### US-10 — Menugaskan petugas dan membuka kembali kasus yang telah ditutup
- **Kaitan Kebutuhan:** `FR-12`
- **Narasi:** *Sebagai* Retention Team Lead (`lead`) atau System Administrator (`admin`), *saya ingin* menugaskan atau mengalihkan kasus ke petugas tertentu serta membuka kembali kasus berstatus `Retained`/`Churned` ke `Open` bila diperlukan audit atau tindak lanjut ulang, *sehingga* distribusi beban kerja tim dan kendali mutu kasus tetap terjaga.
- **Acceptance Criteria:**
  1. **Skenario 1 — Pengalihan petugas penanggung jawab kasus oleh supervisor:**
     - **Given** pengguna masuk sebagai `lead` atau `admin` dan memilih sebuah kasus pada tab `03 Kasus Retensi`,
     - **When** pengguna memilih staf aktif dari daftar `Petugas Ditugaskan` dan menyimpan pembaruan (`PATCH /api/cases/{id}`),
     - **Then** sistem memperbarui `assigned_to` beserta `assignee_name` (`HTTP 200`) dan mencatat riwayat pembaruan di `case_notes`.
  2. **Skenario 2 — Pembukaan kembali (*reopen*) kasus terminal oleh `lead`/`admin` vs penolakan bagi `agent`:**
     - **Given** sebuah kasus berada pada status terminal `Retained` atau `Churned`,
     - **When** `agent` mencoba mengubah statusnya kembali ke `Open`, sistem menolak dengan `HTTP 409`; **namun ketika** `lead` atau `admin` mengubah statusnya ke `Open` disertai catatan alasan pembukaan ulang,
     - **Then** sistem mengizinkan transisi (`HTTP 200`), mengatur ulang `closed_at` menjadi `null`, dan mengaktifkan kembali kasus tersebut di daftar antrean kerja.

---

### US-11 — Meninjau log audit aktivitas sistem
- **Kaitan Kebutuhan:** `FR-13`
- **Narasi:** *Sebagai* Retention Team Lead (`lead`) atau System Administrator (`admin`), *saya ingin* meninjau log audit kronologis yang memuat pelaku, peran, waktu UTC, jenis aksi, dan rincian entitas yang diakses/diubah, *sehingga* setiap aktivitas operasional maupun percobaan akses ilegal dapat ditelusuri secara transparan.
- **Acceptance Criteria:**
  1. **Skenario 1 — Peninjauan log audit oleh `lead` atau `admin`:**
     - **Given** pengguna masuk dengan peran `lead` atau `admin` dan membuka tab `06 Audit & Akun`,
     - **When** antarmuka memanggil `GET /api/audit-logs`,
     - **Then** sistem menampilkan tabel jejak audit terurut dari kejadian terbaru (`#id` terbesar di atas) mencakup aksi seperti `AUTH_LOGIN`, `PREDICT_SINGLE`, `BATCH_CSV_SCORED`, `EXPORT_CSV`, `CASE_CREATED`, dan `CASE_UPDATED`.
  2. **Skenario 2 — Penolakan akses log audit bagi `agent`:**
     - **Given** pengguna masuk dengan peran `agent`,
     - **When** pengguna memanggil `GET /api/audit-logs`,
     - **Then** sistem menolak permintaan dengan kode `HTTP 403 Forbidden`.

---

### US-12 — Mengelola pembuatan dan status aktif akun staf
- **Kaitan Kebutuhan:** `FR-14`
- **Narasi:** *Sebagai* System Administrator (`admin`), *saya ingin* melihat daftar akun staf, menambahkan akun baru dengan peran RBAC tertentu, serta menonaktifkan atau mengaktifkan kembali akun pengguna lain, *sehingga* akses ke platform RetainOps selalu terkendali sesuai struktur personel aktif.
- **Acceptance Criteria:**
  1. **Skenario 1 — Pembuatan akun staf baru dan pencegahan username ganda:**
     - **Given** `admin` membuka panel `Buat Akun Staf Baru` pada tab `06 Audit & Akun`,
     - **When** `admin` mengirimkan `username` unik, `full_name`, `role` (`agent`/`lead`/`admin`), dan `password` minimal 8 karakter ke `POST /api/users`,
     - **Then** sistem menyimpan akun baru dengan hash `PBKDF2-HMAC-SHA256` (`HTTP 201`) dan mencatat `USER_CREATED`; apabila `username` sudah ada, sistem menolak dengan `HTTP 409 Conflict`.
  2. **Skenario 2 — Penonaktifan akun staf lain & pencegahan penonaktifan diri sendiri:**
     - **Given** `admin` melihat daftar akun pada tab `06 Audit & Akun`,
     - **When** `admin` menonaktifkan akun staf lain melalui `PATCH /api/users/{id}/status` (`{"is_active": false}`), sistem mengubah status menjadi `Nonaktif` (`HTTP 200`) dan segera memblokir login akun tersebut; **namun ketika** `admin` mengirim permintaan menonaktifkan ID akunnya sendiri,
     - **Then** sistem menolak permintaan dengan `HTTP 409 Conflict` (*"Administrator tidak dapat menonaktifkan akunnya sendiri."*).
