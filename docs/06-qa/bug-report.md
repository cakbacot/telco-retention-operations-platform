# Laporan Cacat & Batasan Sistem (Bug Report)

Dokumen ini mencatat seluruh cacat (*defect*) yang ditemukan selama pengujian visual, fungsional, dan validasi model pada **RetainOps**, beserta tindakan perbaikannya dan keterbatasan yang diterima (*known limitations*).

---

## 1. Ringkasan Status Bug

| Status | Jumlah | ID Terkait |
| :--- | :---: | :--- |
| **Fixed & Verified** | 2 | `BUG-01`, `BUG-02` |
| **Open (Known Limitation)** | 1 | `BUG-03` |
| **Accepted (Model Trade-off)** | 1 | `BUG-04` |
| **Critical / High Open** | **0** | — |

---

## 2. Daftar Rinci Bug (`BUG-01` s.d. `BUG-04`)

### BUG-01 — Teks Placeholder Input `TotalCharges` Terpotong pada Kolom Sempit
- **Modul:** `04 Simulasi Skor` (`frontend/index.html`)
- **Severity / Prioritas:** Rendah (*Low*) / Rendah
- **Lingkungan:** Browser desktop lebar `~735px`
- **Langkah Reproduksi:**
  1. Buka tab `04 Simulasi Skor` pada lebar viewport `<= 760px`.
  2. Amati kolom input *Total Tagihan (USD)* saat nilainya kosong.
- **Hasil Aktual (Sebelum Perbaikan):** Teks placeholder `"otomatis: tenure x bulanan"` terpotong di sisi kanan menjadi `"otomatis: tenure x bulana"`.
- **Hasil Diharapkan:** Teks placeholder terbaca utuh pada seluruh breakpoint responsif.
- **Akar Masalah & Perbaikan:** String placeholder terlalu panjang untuk lebar kolom grid minimum (`185px`). Dipendekkan menjadi `"otomatis"` pada `frontend/index.html` dan diverifikasi ulang tanpa pemotongan.
- **Status:** **Fixed & Verified**

---

### BUG-02 — Bilah Navigasi Menampilkan Horizontal Scrollbar pada Lebar Tablet
- **Modul:** Topbar Navigasi (`frontend/style.css`)
- **Severity / Prioritas:** Rendah (*Low*) / Sedang
- **Lingkungan:** Browser lebar tablet (`720px–1024px`)
- **Langkah Reproduksi:**
  1. Login sebagai `admin` (memiliki 6 tab navigasi `01` s.d. `06`).
  2. Perkecil lebar jendela browser ke `~720px–900px`.
- **Hasil Aktual (Sebelum Perbaikan):** Tab `06 Audit & Akun` terpotong ke kanan dan memunculkan *horizontal scrollbar* pada `.nav-tabs`.
- **Hasil Diharapkan:** Seluruh tab navigasi tetap terlihat tanpa harus menggulir horizontal.
- **Akar Masalah & Perbaikan:** Aturan `@media (max-width: 1024px)` pada `frontend/style.css` diperbarui dengan menambahkan `.nav-tabs { flex-wrap: wrap; border-bottom: 1px solid var(--rule); }` dan `.nav-tab { border-bottom: 1px solid var(--rule); }`.
- **Status:** **Fixed & Verified**

---

### BUG-03 — Tidak Ada Validasi Silang Aritmetika `TotalCharges` vs `tenure x MonthlyCharges`
- **Modul:** Skema Input Prediksi (`backend/app/schemas.py`)
- **Severity / Prioritas:** Rendah (*Low*) / Rendah
- **Langkah Reproduksi:**
  1. Kirim `POST /api/predict` dengan `tenure: 1`, `MonthlyCharges: 50.0`, dan `TotalCharges: 9000.0`.
- **Hasil Aktual:** Permintaan diterima `HTTP 200` selama `TotalCharges >= 0`, karena tidak ada validator silang terhadap perkalian `tenure x MonthlyCharges`.
- **Hasil Diharapkan / Pertimbangan Bisnis:** Dalam dataset IBM Telco asli, `TotalCharges` sering menyimpang dari `tenure x MonthlyCharges` akibat perubahan paket, promo diskon, atau biaya pemasangan historis, sehingga pembatasan ketat berpotensi menolak data historis yang sah. Disarankan menambah peringatan non-pemblokir (*soft warning*) di UI pada iterasi berikutnya.
- **Status:** **Open (Known Limitation)**

---

### BUG-04 — Precision Kelas Churn Sebesar 50,43% pada Data Uji
- **Modul:** Model Prediksi PyTorch (`backend/model/churn_model.pth`)
- **Severity / Prioritas:** Informasi (*Info*) / Rendah
- **Deskripsi:** Pada evaluasi data uji (`n = 1.409`), model menghasilkan **Recall Churn 78,34%** dan **ROC-AUC 0,8418**, namun **Precision 50,43%** (sekitar separuh prediksi positif adalah *false positive*).
- **Analisis & Keputusan:** Kondisi ini merupakan konsekuensi disengaja dari penerapan `class_weight='balanced'` untuk data tidak seimbang (`~26,5%` churn). Dalam bisnis telekomunikasi, biaya kehilangan pelanggan (*False Negative*) jauh lebih mahal dibandingkan biaya menghubungi pelanggan yang ternyata bertahan (*False Positive*). Tim bisnis telah menyetujui *trade-off* ini; penyesuaian ambang (*threshold tuning*) dijadwalkan pada fase pengembangan lanjutan.
- **Status:** **Accepted (By Design)**
