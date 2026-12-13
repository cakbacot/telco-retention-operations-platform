# Panduan Troubleshooting

Daftar masalah umum yang dapat ditemui saat instalasi, operasional, maupun pengujian **RetainOps**, beserta penyebab dan langkah perbaikannya.

---

| Gejala / Pesan Galat | Kemungkinan Penyebab | Langkah Penyelesaian |
| :--- | :--- | :--- |
| `Address already in use` pada port `8000` | Proses lain (atau sesi Uvicorn sebelumnya) masih memakai port `8000`. | Hentikan proses lama atau jalankan pada port lain: `python -m uvicorn app.main:app --port 8001`. |
| `ModuleNotFoundError: No module named 'app'` | Perintah `uvicorn` atau `pytest` dijalankan dari root repositori, bukan dari folder `backend/`. | Masuk terlebih dahulu ke direktori `backend/` (`cd backend`) sebelum menjalankan perintah. |
| `ModuleNotFoundError: torch` / `fastapi` | Virtual environment belum aktif atau `pip install -r requirements.txt` belum dijalankan. | Aktifkan `.venv` lalu jalankan `pip install -r requirements.txt`. |
| HTTP `401` (`Token sesi tidak valid atau kedaluwarsa`) | Masa berlaku token (`TOKEN_TTL_HOURS`) habis atau `SECRET_KEY` diubah setelah login. | Klik **Keluar** dan lakukan login ulang untuk memperoleh token sesi baru. |
| HTTP `403` (`Akses ditolak`) saat impor CSV / tambah pelanggan / buka log audit | Pengguna masuk dengan peran `agent` yang tidak memiliki izin operasi supervisor/admin. | Masuk menggunakan akun `lead` atau `admin`, atau matikan opsi *Simpan ke direktori pelanggan* bila hanya ingin simulasi CSV. |
| HTTP `409` (`Transisi status tidak diizinkan`) | Mencoba melompati tahap kasus (mis. `Open` langsung ke `Retained`) atau `agent` mencoba membuka ulang kasus terminal. | Ikuti alur sah (`Open` &rarr; `Contacted` &rarr; `Offer Sent` &rarr; `Retained`/`Churned`). Pembukaan ulang kasus terminal hanya dapat dilakukan oleh `lead` atau `admin`. |
| HTTP `409` (`Pelanggan sudah memiliki kasus aktif`) | Mencoba membuka kasus kedua untuk pelanggan yang masih memiliki kasus `Open`/`Contacted`/`Offer Sent`. | Gunakan tombol **Lihat Kasus** untuk memperbarui kasus aktif yang sudah ada. |
| HTTP `422` pada baris CSV tertentu | Nilai kolom tidak sesuai daftar kategori valid, angka negatif, atau jumlah baris > `MAX_BATCH_ROWS` (500). | Periksa nomor baris yang dilaporkan pada pesan galat dan cocokkan dengan header pada `sample_batch_customers.csv`. |
| Data demo terlanjur berubah banyak saat uji coba lokal | Sesi uji manual mengubah status kasus dan menambah pelanggan uji. | Hentikan server lalu jalankan `python -m app.seed` di `backend/` untuk mereset database ke kondisi awal bersih. |
