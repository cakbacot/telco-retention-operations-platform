# Sitemap & Matriks Navigasi Berbasis Peran (RBAC)

Dokumen ini memetakan struktur halaman SPA **RetainOps** dan aturan visibilitas navigasi serta tombol aksi berdasarkan peran pengguna (`agent`, `lead`, `admin`).

---

## 1. Sitemap Aplikasi

```mermaid
flowchart TD
    ROOT["/ (RetainOps SPA)"] --> AUTH{"Sesi Bearer Token Valid?"}
    AUTH -- "Tidak" --> LOGIN["00 Layar Masuk (Login + Akun Demo)"]
    AUTH -- "Ya" --> SHELL["Workspace Utama (Topbar Navigasi)"]

    SHELL --> T1["01 Ringkasan (KPI, MRR Strip, Status Kasus, Metrik Model)"]
    SHELL --> T2["02 Antrean Pelanggan (Filter, Ekspor CSV, Form Tambah)"]
    SHELL --> T3["03 Kasus Retensi (Master-Detail, Transisi Status, Catatan)"]
    SHELL --> T4["04 Simulasi Skor (Form 19 Atribut, Top 3 Faktor, Penawaran)"]
    SHELL --> T5["05 Batch CSV (Template, Unggah, Peringkat Risiko)"]
    SHELL --> T6["06 Audit & Akun (Log Audit & Manajemen Staf)"]
```

---

## 2. Matriks Visibilitas Menu & Aksi per Peran

| Elemen Navigasi / Fitur UI | `agent` | `lead` | `admin` | Penegakan Backend |
| :--- | :---: | :---: | :---: | :--- |
| Tab `01 Ringkasan` | Tampil | Tampil | Tampil | `GET /api/dashboard/summary` (`401` bila anonim) |
| Tab `02 Antrean Pelanggan` | Tampil | Tampil | Tampil | `GET /api/customers` |
| Tombol `+ Tambah / Perbarui Pelanggan` | Tersembunyi | Tampil | Tampil | `POST /api/customers` (`403` untuk `agent`) |
| Tombol `Ekspor Antrean CSV` | Tampil | Tampil | Tampil | `GET /api/customers/export.csv` |
| Tab `03 Kasus Retensi` | Tampil | Tampil | Tampil | `GET /api/cases` |
| Dropdown `Petugas Ditugaskan` & Opsi `Reopen` | Tersembunyi | Tampil | Tampil | `PATCH /api/cases/{id}` (`403`/`409` untuk `agent`) |
| Tab `04 Simulasi Skor` | Tampil | Tampil | Tampil | `POST /api/predict` |
| Tab `05 Batch CSV` | Tampil | Tampil | Tampil | `POST /api/batch/csv` |
| Checkbox `Simpan ke direktori pelanggan` | Nonaktif (*disabled*) | Aktif | Aktif | `persist_customers=true` (`403` untuk `agent`) |
| Tab `06 Audit & Akun` (Tabel Jejak Audit) | Tersembunyi | Tampil | Tampil | `GET /api/audit-logs` (`403` untuk `agent`) |
| Panel `Daftar Akun Staf` & `Buat Akun Staf Baru` | Tersembunyi | Tersembunyi | Tampil | `/api/users*` (`403` untuk `agent` & `lead`) |
