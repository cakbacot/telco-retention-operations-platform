# Panduan Konfigurasi Lingkungan

Seluruh pengaturan runtime **RetainOps** dibaca melalui `backend/app/config.py` (`load_settings()`). Nilai default aman telah disediakan untuk pengembangan lokal, dan dapat ditimpa menggunakan variabel lingkungan (*environment variables*).

---

## 1. Daftar Variabel Lingkungan (`.env.example`)

Salin berkas `.env.example` di root repositori menjadi `.env` (jangan pernah mengunggah `.env` ke Git; berkas ini sudah dikecualikan oleh `.gitignore`).

| Variabel | Default | Deskripsi |
| :--- | :--- | :--- |
| `APP_ENV` | `development` | Penanda lingkungan eksekusi (`development`, `staging`, `production`, `test`) |
| `APP_TITLE` | `RetainOps — Telco Retention & Churn Operations` | Judul aplikasi yang tampil pada spesifikasi OpenAPI `/docs` |
| `DATABASE_PATH` | `data/retainops.db` | Jalur berkas database SQLite (relatif terhadap `backend/` atau absolut) |
| `MODEL_PATH` | `model/churn_model.pth` | Jalur berkas checkpoint PyTorch yang dimuat saat startup |
| `SECRET_KEY` | `retainops-dev-local-hmac-key-do-not-use-in-prod` | Kunci penandatanganan token sesi `HMAC-SHA256`. **Wajib diganti** pada staging/produksi |
| `TOKEN_TTL_HOURS` | `12` | Masa berlaku Bearer token sesi dalam satuan jam |
| `MAX_BATCH_ROWS` | `500` | Batas maksimum baris per permintaan pada `/api/predict/batch` dan `/api/batch/csv` |
| `CORS_ORIGINS` | `http://127.0.0.1:8000,http://localhost:8000` | Daftar *origin* yang diizinkan oleh middleware CORS (dipisahkan koma) |
| `AUTO_SEED` | `true` | Mengisi otomatis data awal bila tabel `users` masih kosong saat startup |

---

## 2. Pengamanan Produksi

1. **Generate `SECRET_KEY` Acak 32-Byte:**
   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
2. **Nonaktifkan `AUTO_SEED` Setelah Inisialisasi Awal:** Setel `AUTO_SEED=false` di produksi dan ubah seluruh password akun demo awal segera setelah deployment pertama.
3. **Batasi `CORS_ORIGINS`:** Cantumkan hanya domain resmi aplikasi (mis. `https://retainops.internal.company`), hindari wildcard `*`.
4. **Penempatan Volume Data:** Pastikan direktori `DATABASE_PATH` mengarah ke volume penyimpanan persisten agar data kasus retensi dan log audit tidak hilang saat kontainer dimulai ulang.
