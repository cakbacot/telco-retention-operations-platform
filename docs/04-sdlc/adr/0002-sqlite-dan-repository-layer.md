# ADR-0002: Penyimpanan Relasional SQLite 3NF dengan Lapisan Repository SQL Terparameterisasi

- **Status:** Diterima (*Accepted*)
- **Tanggal Keputusan:** Sprint 2 (Rilis v2.0.0)
- **Kebutuhan Terkait:** `NFR-01`, `NFR-02`, `NFR-03`, `NFR-04`, `NFR-08`
- **Komponen Kode:** `backend/app/db.py`, `backend/app/repositories.py`, `backend/app/services.py`, `backend/tests/test_api.py`

---

## 1. Konteks Masalah

RetainOps membutuhkan basis data relasional transaksional untuk menyimpan akun staf ber-RBAC (`users`), master pelanggan (`customers`), riwayat skor dan *snapshot* prediksi (`churn_assessments`), siklus kasus retensi (`retention_cases`), linimasa catatan tindak lanjut (`case_notes`), serta rekam jejak audit (`audit_logs`).

Sistem harus memenuhi dua tuntutan sekaligus:
1. **Integritas Data Setara Sistem Operasional B2B (`NFR-03`):** Mendukung normalisasi bentuk normal ketiga (**3NF**), penegakan kunci asing (`FOREIGN KEY`), batasan domain nilai (`CHECK`), transaksi atomik (`COMMIT` / `ROLLBACK`), serta kueri analitik agregasi (`CTE` dan `JOIN`) yang cepat.
2. **Portabilitas Nol-Konfigurasi & Kemudahan Pengujian (`NFR-04`, `NFR-08`):** Dapat langsung dijalankan di komputer lokal (Windows, macOS, Linux) hanya dengan instalasi Python maupun satu kontainer Docker tanpa mewajibkan pengguna menyiapkan server PostgreSQL/MySQL terpisah, serta memungkinkan setiap fungsi uji `pytest` memiliki database bersih yang terisolasi penuh.

Selain pemilihan mesin database, tim juga harus memutuskan cara mengakses database: memakai ORM penuh (seperti SQLAlchemy + Alembic) atau lapisan *Repository* tipis berbasis pustaka standar `sqlite3` dengan SQL terparameterisasi.

---

## 2. Opsi yang Dipertimbangkan

1. **Opsi A — PostgreSQL Eksternal + SQLAlchemy ORM:** Sangat tangguh untuk konkurensi tulis masif, tetapi menghambat portabilitas evaluasi lokal karena membutuhkan daemon database aktif dan menambah kompleksitas konfigurasi koneksi.
2. **Opsi B — SQLite + SQLAlchemy ORM:** Portabel, namun menambah lapisan abstraksi dan dependensi eksternal tambahan untuk skema 6 tabel yang kuerinya justru lebih jernih dan optimal bila ditulis dengan SQL eksplisit (misalnya *Common Table Expressions* untuk mengambil skor dan kasus terbaru per pelanggan).
3. **Opsi C — SQLite Skema 3NF + Lapisan Repository SQL Terparameterisasi (`sqlite3` stdlib):** Memanfaatkan mesin SQLite bawaan Python dengan `PRAGMA foreign_keys = ON` yang dipisahkan secara bersih ke modul `db.py` dan `repositories.py`.

---

## 3. Keputusan

Kami memilih **Opsi C**: menggunakan **SQLite** dengan skema relasional **3NF (6 tabel + 5 indeks)** yang dikelola melalui *context manager* transaksi di `backend/app/db.py` dan diakses melalui fungsi-fungsi **Repository SQL terparameterisasi (`?`)** di `backend/app/repositories.py` dan `backend/app/services.py`.

Prinsip implementasi utama yang diberlakukan:
1. **Penegakan Integritas Referensial & Domain di Tingkat Mesin DB:** Setiap pembukaan koneksi di `get_connection()` wajib mengeksekusi `PRAGMA foreign_keys = ON;`. Skema DDL mendefinisikan `CHECK` constraints ketat (seperti `role IN ('admin', 'lead', 'agent')`, `tenure >= 0 AND tenure <= 100`, `monthly_charges >= 0 AND monthly_charges <= 500`, `risk_category IN ('Rendah', 'Sedang', 'Tinggi')`, dan `status IN ('Open', 'Contacted', 'Offer Sent', 'Retained', 'Churned')`).
2. **Transaksi Atomik Otomatis:** Context manager `get_connection(db_path)` melakukan `conn.commit()` apabila blok kode berhasil selesai, melakukan `conn.rollback()` secara otomatis apabila terjadi eksepsi (termasuk kegagalan validasi baris di tengah impor CSV massal), dan memastikan `conn.close()` selalu dipanggil.
3. **Pencegahan SQL Injection:** Seluruh parameter masukan pengguna dikirim melalui *placeholder* tuple `?` pada `conn.execute(sql, params)`; tidak ada interpolasi string nilai pengguna ke dalam perintah SQL (`NFR-02`).
4. **Optimasi Baca dengan Indeks & CTE:** Pembuatan 5 indeks (`idx_assessments_customer`, `idx_assessments_risk`, `idx_cases_status`, `idx_cases_customer`, `idx_audit_created`) serta kueri `WITH latest_assess AS (...), latest_open_case AS (...)` menjamin pengambilan antrean pelanggan dan agregasi dashboard selesai dalam ~`10,58 ms`.

---

## 4. Konsekuensi

### Konsekuensi Positif
- **Portabilitas Instan & Persistensi Sederhana:** Aplikasi dapat langsung menyala di mesin mana pun dengan berkas tunggal `backend/data/retainops.db` (dan pada Docker cukup memetakan satu volume `retainops_data:/srv/backend/data`).
- **Isolasi Pengujian Sempurna:** Pada `backend/tests/test_api.py`, fixture `client(tmp_path)` menyuntikkan `database_path = tmp_path / "test_retainops.db"` ke `create_app(settings)`. Seluruh 27 pengujian berjalan di atas database segar yang saling terisolasi tanpa membutuhkan mock palsu atas logika SQL.
- **Keterbacaan & Kendali Penuh Query:** Kueri agregasi MRR, pengurutan prioritas kasus (`CASE rc.status WHEN 'Open' THEN 1 ...`), dan CTE penilaian terbaru mudah diaudit tanpa kejutan masalah *N+1 query* tersembunyi dari ORM (kecuali pemuatan catatan terarah per kasus yang jumlahnya kecil dan terindeks).
- **Zero External DB Driver:** Menggunakan modul `sqlite3` dari pustaka standar Python sehingga bebas masalah kompilasi ekstensi C pihak ketiga lintas sistem operasi.

### Trade-off & Batasan
- **Batas Konkurensi Tulis Simultan (`RSK-03`):** SQLite mengunci berkas database saat menulis transaksi. Untuk tim retensi internal skala tunggal/menengah (puluhan staf dengan transaksi sub-100 ms), kapasitas ini sangat memadai. Namun untuk deployment multi-cabang dengan ratusan penulisan serentak per detik, basis data perlu dimigrasikan ke PostgreSQL.
- **Jalur Migrasi Masa Depan Terjaga:** Karena kode endpoint FastAPI (`main.py`) tidak pernah memanggil DDL spesifik SQLite secara langsung di luar `db.py`, `repositories.py`, dan `services.py`, penggantian adapter koneksi ke PostgreSQL (`psycopg`) di masa depan dapat dilakukan secara terlokalisasi tanpa mengubah kontrak API maupun kode frontend.
