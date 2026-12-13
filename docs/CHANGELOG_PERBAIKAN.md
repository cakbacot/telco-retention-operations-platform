# Changelog Perbaikan Versi Portofolio

Dokumen ini mencatat seluruh peningkatan teknis, kualitas pengujian, kesiapan deployment, dan kelengkapan dokumentasi pada versi portofolio aplikasi **Prediksi Customer Churn Pelanggan Telekomunikasi** dibandingkan versi prototipe awal.

---

## Ringkasan Peningkatan

| No | Area | Perubahan Utama |
| :-: | :--- | :--- |
| 1 | Backend API | Penambahan endpoint `POST /api/predict/batch` terurut berdasarkan risiko tertinggi |
| 2 | Pengujian Otomatis | Perluasan suite pengujian `pytest` dari 5 menjadi 24 kasus uji |
| 3 | Kontainerisasi | Penambahan `Dockerfile` berbasis `python:3.12-slim` dengan PyTorch CPU |
| 4 | Otomasi CI | Penambahan workflow GitHub Actions (`.github/workflows/ci.yml`) |
| 5 | Kebersihan Repositori | Penambahan `LICENSE` (MIT) dan `.gitignore` yang bersih |
| 6 | Dokumentasi Rekayasa | Penyusunan dokumentasi lengkap System Analysis (SA), Implementasi, dan QA |
| 7 | Antarmuka Pengguna (UI) | Perbaikan placeholder input *Total tagihan* pada viewport sempit |

---

## Rincian Perbaikan

### 1. Endpoint Prediksi Batch Terurut Risiko (`POST /api/predict/batch`)
- **Kekurangan:** Versi awal hanya menyediakan endpoint prediksi tunggal (`POST /api/predict`), sehingga pemrosesan banyak pelanggan sekaligus untuk membuat daftar prioritas retensi harus dilakukan satu per satu oleh klien dan diurutkan secara manual.
- **Perbaikan:** Menambahkan endpoint `POST /api/predict/batch` pada `backend/app/main.py` dengan skema respons `BatchItem` di `backend/app/schemas.py`. Endpoint menerima 1 hingga 500 pelanggan (`MAX_BATCH = 500`), menyimpan `index` posisi asli tiap pelanggan, dan mengembalikan daftar hasil yang otomatis terurut dari `churn_probability` tertinggi ke terendah.
- **Alasan:** Tim retensi di dunia nyata bekerja berbasis daftar prioritas pelanggan berisiko tinggi; pengurutan di sisi server dengan batas batch tervalidasi mempermudah integrasi sistem CRM dan meningkatkan efisiensi operasional.

### 2. Perluasan Suite Pengujian Otomatis dari 5 Menjadi 24 Kasus Uji
- **Kekurangan:** Versi awal hanya memiliki 5 pengujian dasar yang belum mencakup secara menyeluruh kasus batas (*boundary*), penolakan berbagai jenis payload tidak valid, prediksi batch, pemuatan aset statis, maupun pengujian unit layanan model (`ChurnModel.encode` dan ambang `risk_category`).
- **Perbaikan:** Memperluas `backend/tests/test_api.py` menjadi **24 pengujian otomatis** yang mencakup endpoint health, model-info, penyajian UI/aset statis, prediksi berisiko vs loyal, kalkulasi otomatis `TotalCharges`, 7 variasi payload tidak valid (HTTP 422), nilai batas minimum/maksimum, pengurutan & batas batch, dimensi vektor encoding, penanganan kategori tak dikenal (`ValueError`), serta 6 titik batas ambang `risk_category`.
- **Alasan:** Meningkatkan keandalan perangkat lunak, mencegah regresi saat pembaruan kode atau pelatihan ulang model, serta membuktikan disiplin rekayasa kualitas perangkat lunak.

### 3. Kontainerisasi dengan `Dockerfile`
- **Kekurangan:** Versi awal hanya dapat dijalankan secara manual dengan menyiapkan lingkungan Python lokal, yang rentan terhadap perbedaan versi Python maupun paket antar perangkat.
- **Perbaikan:** Menambahkan `Dockerfile` di direktori akar proyek menggunakan image ringan `python:3.12-slim`, instalasi PyTorch wheel CPU-only, penyalinan kode `backend/` dan `frontend/`, serta ekspos port `8000` dengan Uvicorn (`--host 0.0.0.0`).
- **Alasan:** Menjamin konsistensi lingkungan eksekusi lintas sistem operasi, memperkecil ukuran image kontainer tanpa dependensi CUDA yang tidak diperlukan, dan mempermudah deployment ke infrastruktur cloud maupun kontainer lokal.

### 4. Pipeline GitHub Actions CI (`.github/workflows/ci.yml`)
- **Kekurangan:** Belum ada mekanisme verifikasi otomatis pada setiap perubahan kode, sehingga pengujian sepenuhnya bergantung pada kedisiplinan menjalankan `pytest` secara manual.
- **Perbaikan:** Menambahkan workflow `.github/workflows/ci.yml` yang otomatis berjalan pada setiap `push` ke branch `main` dan setiap `pull_request` pada runner `ubuntu-latest` dengan Python 3.12, caching `pip` berbasis `backend/requirements.txt`, dan eksekusi `python -m pytest -q`.
- **Alasan:** Memastikan setiap perubahan kode selalu tervalidasi otomatis sebelum digabungkan, menjaga kualitas branch utama tetap stabil.

### 5. Lisensi MIT (`LICENSE`) dan `.gitignore` Bersih
- **Kekurangan:** Repositori versi awal belum menyertakan file lisensi standar serta berisiko menyertakan file sementara lokal (`__pycache__`, `.pytest_cache`, virtual environment, atau file editor).
- **Perbaikan:** Menambahkan file `LICENSE` berlisensi MIT dan merapikan `.gitignore` agar mengecualikan seluruh artefak cache, environment lokal, dan file sistem yang tidak relevan dengan kode sumber.
- **Alasan:** Memberikan kejelasan hukum penggunaan ulang kode pada portofolio publik serta menjaga struktur repositori tetap bersih dan profesional.

### 6. Dokumentasi Lengkap System Analysis, Implementasi, dan QA
- **Kekurangan:** Versi awal hanya memiliki ringkasan minimal tanpa dokumentasi arsitektur, analisis sistem, panduan operasional, maupun bukti pengujian terstruktur.
- **Perbaikan:** Menyusun paket dokumentasi terstruktur di direktori `docs/` yang mencakup:
  - **System Analysis (SA):** PRD, BRD, SRS, ERD, UML, DFD, Spesifikasi API, dan Dokumen Arsitektur.
  - **Implementasi (`docs/implementasi/`):** Panduan Instalasi, Konfigurasi, Pengguna, Migrasi Data/Model, dan Troubleshooting.
  - **Quality Assurance (`docs/qa/`):** Rencana Pengujian, 34 Test Case dengan hasil aktual, Traceability Matrix (FR-01..FR-10 & NFR-01..NFR-06), Laporan Bug, dan Laporan Hasil Pengujian.
- **Alasan:** Menunjukkan kesiapan siklus hidup pengembangan perangkat lunak (*SDLC*) secara menyeluruh dari perspektif System Analyst, Software Implementor, dan Quality Assurance.

### 7. Perbaikan Placeholder Input *Total Tagihan* pada UI (`frontend/index.html`)
- **Kekurangan:** Pada versi awal, teks placeholder pada kolom input *Total tagihan (USD)* terlalu panjang sehingga terpotong pada lebar layar sempit (~735px) ketika grid formulir menyempit (tercatat sebagai `BUG-01`).
- **Perbaikan:** Mempersingkat teks placeholder di `frontend/index.html` menjadi `"otomatis"` agar tetap terbaca utuh di berbagai ukuran viewport sambil tetap menyampaikan bahwa kolom tersebut dihitung otomatis bila dikosongkan.
- **Alasan:** Meningkatkan keterbacaan dan pengalaman pengguna (*usability*) pada layar laptop kecil maupun tablet tanpa mengubah logika bisnis.
