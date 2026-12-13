# Panduan Instalasi (Localhost)

Panduan ini menjelaskan langkah menyiapkan dan menjalankan **RetainOps** secara lokal dari nol hingga siap digunakan di browser.

---

## 1. Prasyarat Perangkat Lunak

| Komponen | Versi Minimum | Catatan |
| :--- | :--- | :--- |
| **Python** | `3.10+` (teruji pada `3.12.2`) | Wajib tersedia di `PATH` |
| **pip** | Versi bawaan Python | Untuk memasang dependensi `backend/requirements.txt` |
| **Browser Modern** | Chrome / Edge / Firefox | Untuk mengakses UI Vue 3 di `http://127.0.0.1:8000` |

> **Catatan:** Node.js, npm, dan server database eksternal **tidak diperlukan**. Runtime Vue 3 sudah dibundel secara lokal di `frontend/vendor/vue.global.prod.js`, sedangkan database memakai SQLite bawaan Python.

---

## 2. Langkah Instalasi

### Windows (PowerShell)
```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### macOS / Linux (Bash / Zsh)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## 3. Inisialisasi Database & Menjalankan Server

Secara default (`AUTO_SEED=true`), database `backend/data/retainops.db` otomatis dibuat dan diisi data awal (3 akun staf, 30 pelanggan sintetis terskor, 8 kasus retensi) saat server pertama kali dijalankan. Untuk melakukan inisialisasi atau reset data secara eksplisit:

```bash
python -m app.seed
```

Jalankan server FastAPI dengan Uvicorn:
```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

---

## 4. Verifikasi Instalasi

1. Buka `http://127.0.0.1:8000/api/health` — pastikan respons JSON:
   ```json
   {"status":"ok","model":"churn_model.pth","database":"connected"}
   ```
2. Buka `http://127.0.0.1:8000` di browser — halaman login **RETAINOPS** tampil lengkap dengan tombol isi cepat akun demo.
3. Buka `http://127.0.0.1:8000/docs` untuk melihat dokumentasi interaktif OpenAPI.
4. Jalankan pengujian otomatis (opsional namun disarankan):
   ```bash
   python -m pytest -v
   ```
   Pastikan seluruh **27 tes lulus (`27 passed`)**.
