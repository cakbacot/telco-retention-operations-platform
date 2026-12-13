# Panduan Pengguna (User Manual)

Panduan ini membantu staf operasional menggunakan seluruh modul **RetainOps** sesuai perannya (`agent`, `lead`, atau `admin`) serta contoh akses langsung via REST API.

---

## 1. Masuk ke Aplikasi

1. Buka `http://127.0.0.1:8000`.
2. Masukkan `username` dan `password`, atau klik salah satu tombol **Isi Cepat Akun Demo** lalu tekan **Masuk**:
   - `agent` / `AgentRetensi!2026` — Operasional harian kasus retensi.
   - `lead` / `LeadRetensi!2026` — Supervisor, impor CSV ke direktori, alih petugas, pembukaan ulang kasus, dan audit log.
   - `admin` / `AdminRetensi!2026` — Akses penuh termasuk manajemen akun staf.

---

## 2. Panduan Modul Utama

### `01 Ringkasan` — Dashboard KPI & MRR
- Memantau jumlah pelanggan risiko tinggi (`>= 65%`), total eksposur MRR (USD/bulan) yang berisiko, tingkat keberhasilan retensi (`Retained / (Retained + Churned)`), distribusi siklus kasus, dan metrik validasi model `churn_model.pth`.
- Gunakan tombol **Muat Ulang Data** untuk menyegarkan angka pasca pembaruan kasus atau impor batch.

### `02 Antrean Pelanggan` — Prioritas Risiko
- Daftar pelanggan diurutkan otomatis dari probabilitas churn tertinggi.
- Saring antrean dengan kotak **Cari Kode atau Nama**, **Segmen Risiko**, dan **Jenis Kontrak**.
- Klik **Buka Kasus** untuk membuka kasus retensi baru, atau **Lihat Kasus** untuk melompat ke kasus aktif pelanggan tersebut.
- Klik **Ekspor Antrean CSV** untuk mengunduh daftar terfilter (`customer_risk_queue.csv`).
- Khusus `lead`/`admin`: klik **+ Tambah / Perbarui Pelanggan** untuk mendaftarkan pelanggan baru dan langsung menghitung skor risikonya.

### `03 Kasus Retensi` — Alur Tindak Lanjut
1. Pilih kasus dari tabel kiri untuk melihat profil pelanggan, rekomendasi penawaran sistem, dan riwayat interaksi di panel kanan.
2. Pilih status transisi berikutnya yang sah:
   - `Open` &rarr; `Contacted` atau `Churned`
   - `Contacted` &rarr; `Offer Sent`, `Retained`, atau `Churned`
   - `Offer Sent` &rarr; `Retained`, `Churned`, atau `Contacted`
   - `Retained` / `Churned` &rarr; hanya `lead`/`admin` yang dapat mengembalikan ke `Open`.
3. Isi **Catatan Tindak Lanjut** (wajib minimal 3 karakter) lalu klik **Simpan Pembaruan Kasus**.

### `04 Simulasi Skor` & `05 Batch CSV`
- **Simulasi Skor:** Uji skenario *what-if* untuk 19 atribut pelanggan. Kosongkan `Total Tagihan` agar dihitung otomatis (`tenure x MonthlyCharges`).
- **Batch CSV:** Klik **Unduh Template CSV Contoh**, pilih berkas `.csv` (maks. 500 baris), centang **Simpan / perbarui ke direktori pelanggan** (khusus `lead`/`admin`), lalu klik **Proses Batch CSV**.

### `06 Audit & Akun` (Khusus `lead` & `admin`)
- `lead` dan `admin` dapat meninjau tabel **Jejak Audit Terbaru** yang merekam aktivitas login, prediksi, impor/ekspor CSV, dan pembaruan kasus.
- `admin` juga dapat menambah akun staf baru serta mengaktifkan/menonaktifkan akun pada panel **Daftar Akun Staf**.

---

## 3. Contoh Penggunaan REST API (PowerShell & cURL)

### Login & Prediksi Tunggal (PowerShell)
```powershell
$login = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/auth/login" `
  -ContentType "application/json" `
  -Body '{"username":"agent","password":"AgentRetensi!2026"}'

$headers = @{ Authorization = "Bearer $($login.access_token)" }

Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/predict" `
  -Headers $headers -ContentType "application/json" `
  -Body '{"tenure":2,"MonthlyCharges":85.5,"InternetService":"Fiber optic","Contract":"Month-to-month","PaymentMethod":"Electronic check"}'
```

### Login & Prediksi Tunggal (cURL / Bash)
```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"agent","password":"AgentRetensi!2026"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -s -X POST http://127.0.0.1:8000/api/predict \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"tenure":2,"MonthlyCharges":85.5,"InternetService":"Fiber optic","Contract":"Month-to-month","PaymentMethod":"Electronic check"}'
```
