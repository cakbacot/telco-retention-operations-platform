# Panduan Migrasi Data, Seeding & Pembaruan Model

Dokumen ini mengatur prosedur inisialisasi skema SQLite, pengisian data awal (*seeding*), impor CSV, pencadangan data, serta pembaruan berkas model `churn_model.pth`.

---

## 1. Inisialisasi Skema & Reset Data Seed

Skema 6 tabel SQLite (`users`, `customers`, `churn_assessments`, `retention_cases`, `case_notes`, `audit_logs`) didefinisikan secara idempoten (`CREATE TABLE IF NOT EXISTS`) pada `backend/app/db.py`.

Untuk membangun ulang database demo dari awal (menghapus `backend/data/retainops.db` lama dan menanam ulang 3 pengguna, 30 pelanggan sintetis terskor, 8 kasus retensi, serta berkas `backend/sample_data/sample_batch_customers.csv`):

```bash
cd backend
python -m app.seed
```

---

## 2. Format Kolom Impor Batch CSV

Endpoint `POST /api/batch/csv` menerima berkas CSV berkode UTF-8 dengan baris header. Kolom `customer_code` dan `full_name` digunakan untuk identitas direktori; bila `customerID` dipakai (format dataset IBM Telco), sistem otomatis memetakannya sebagai `customer_code`. Kolom `SeniorCitizen` menerima `Yes`/`No` maupun `1`/`0`. Kolom `TotalCharges` boleh kosong (dihitung otomatis `tenure x MonthlyCharges`).

Contoh 5 baris siap pakai tersedia di `backend/sample_data/sample_batch_customers.csv` atau melalui `GET /api/batch/sample.csv`.

---

## 3. Pencadangan (*Backup*) & Pemulihan Database SQLite

Sebelum melakukan pembaruan besar atau migrasi versi:
```powershell
# Contoh backup sederhana di PowerShell
Copy-Item backend\data\retainops.db "backend\data\retainops_backup_$(Get-Date -Format 'yyyyMMdd_HHmm').db"
```
Untuk memulihkan, hentikan server Uvicorn, timpa kembali berkas `retainops.db` dari cadangan, lalu jalankan ulang server.

---

## 4. Pelatihan Ulang & Penggantian Model (`churn_model.pth`)

Apabila dataset pelanggan terbaru tersedia dan model perlu dilatih ulang:
1. Jalankan skrip pelatihan deterministik (`seed=42`):
   ```bash
   cd backend
   python train_model.py
   ```
2. Skrip menghasilkan `backend/model/churn_model.pth` (berisi `state_dict`, `num_cols`, `cat_cols`, `scaler_mean`, `scaler_scale`, `categories`, `feature_names`, `metrics`, `hyperparameters`) dan `backend/model/metrics.json`.
3. Validasi kompatibilitas model baru sebelum *restart* server dengan menjalankan pengujian otomatis:
   ```bash
   python -m pytest -v
   ```
4. **Rollback:** Simpan salinan `churn_model.pth` versi sebelumnya (`churn_model.pth.bak`); bila metrik uji atau pengujian menurun, kembalikan berkas cadangan dan mulai ulang server.
