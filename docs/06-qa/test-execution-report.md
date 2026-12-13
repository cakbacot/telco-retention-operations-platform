# Laporan Eksekusi Pengujian (Test Execution Report)

Dokumen ini merangkum hasil pelaksanaan pengujian otomatis, verifikasi UI *end-to-end* di browser, serta pengukuran performa latensi aktual terhadap **RetainOps v2.0.0** sebagai dasar rekomendasi kelayakan rilis.

---

## 1. Ringkasan Eksekusi

| Parameter | Hasil Aktual |
| :--- | :--- |
| **Versi Aplikasi** | RetainOps `2.0.0` (FastAPI + PyTorch `.pth` + SQLite 3NF + Vue 3 Swiss Grid) |
| **Lingkungan Uji** | Windows (`win32`), Python `3.12.2`, `pytest 9.2.0`, `TestClient`, Browser Desktop (`1280x800` & `1440x900`) |
| **Suite Otomatis (`python -m pytest -v`)** | **27 / 27 Lulus (100%)** dalam **42,45 detik** (database `tmp_path` terisolasi per tes) |
| **Total Test Case (`test-case.md`)** | **38 / 38 Lulus (100%)** (`TC-01` s.d. `TC-38`) |
| **Cakupan Kebutuhan (`RTM`)** | **14 / 14 FR (100%)** dan **8 / 8 NFR (100%)** |
| **Bug Kritis / Tinggi Terbuka** | **0** (`BUG-01` & `BUG-02` sudah *Fixed*; `BUG-03` *Known Limitation*; `BUG-04` *Accepted*) |

---

## 2. Rincian Hasil Suite Otomatis (`pytest -v`)

| Kelompok Uji di `backend/tests/test_api.py` | Jumlah Tes | Lulus | Gagal |
| :--- | :---: | :---: | :---: |
| Unit Keamanan (`PBKDF2` hash & token `HMAC-SHA256`) | 2 | 2 | 0 |
| Unit Layanan Model & Ambang Kategori Risiko (terparameterisasi) | 8 | 8 | 0 |
| Infrastruktur, Autentikasi Login & Penolakan Anonim (`401`) | 3 | 3 | 0 |
| Otorisasi 3 Peran RBAC & Manajemen Akun Staf (`403` / `409`) | 1 | 1 | 0 |
| Prediksi Tunggal, Autofill `TotalCharges`, Validasi `422` & Boundary | 10 | 10 | 0 |
| Batch JSON, Impor Batch CSV & Ekspor CSV | 1 | 1 | 0 |
| *State Machine* Siklus Kasus Retensi (`Open` s.d. `Retained` & `Reopen`) | 1 | 1 | 0 |
| Konsistensi Dashboard KPI & Spesifikasi Model | 1 | 1 | 0 |
| **Total** | **27** | **27** | **0** |

*(Catatan: Terdapat 1 peringatan deprecations minor dari Starlette terkait `httpx` yang tidak memengaruhi fungsi maupun kode status HTTP.)*

---

## 3. Hasil Pengukuran Performa (Benchmark Latensi Nyata)

Diukur menggunakan `fastapi.testclient.TestClient` dengan `time.perf_counter()` terhadap database SQLite ter-seed pada mesin lokal (setelah 5 *warmup*):

| Endpoint & Skenario | Sampel | Rata-rata | Median | p95 | Target (`NFR-01`) | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `POST /api/predict` (inferensi + `INSERT` asesmen + `INSERT` audit) | 100 panggilan | **73,13 ms** | 75,70 ms | **95,70 ms** | `< 150 ms` | **PASS** |
| `POST /api/predict/batch` (100 pelanggan dalam 1 transaksi SQLite) | 1 batch (100 item) | **89,37 ms** (`~0,89 ms`/item) | — | — | `< 1.000 ms` | **PASS** |
| `GET /api/dashboard/summary` (CTE join pelanggan, skor & kasus) | 1 panggilan | **10,58 ms** | — | — | `< 100 ms` | **PASS** |

---

## 4. Hasil Verifikasi Browser End-to-End (6 Layar)

Seluruh layar diverifikasi pada server lokal aktif (`http://127.0.0.1:8000`) tanpa error konsol JavaScript dan tanpa respons HTTP `>= 400`:
1. **Login (`docs/assets/01-login.png`):** Split grid Swiss, metrik `0.8418` / `78.3%`, tombol isi cepat 3 peran bekerja.
2. **Dashboard (`docs/assets/02-dashboard.png`):** 30 pelanggan, Total MRR `USD 2191.80`, 15 akun risiko tinggi (`USD 1240.15` / `56.6%`), tingkat retensi `66.7%`, strip eksposur MRR proporsional.
3. **Antrean Pelanggan (`docs/assets/03-customer-queue.png`):** Terurut menurun dari `92.6%` (`CUST-1008`) hingga `0.6%` (`CUST-1024`).
4. **Kasus Retensi (`docs/assets/04-retention-cases.png`):** Transisi `RET-2026-0001` dari `Open` ke `Contacted` berhasil menyimpan catatan interaksi ke-2 dan menampilkan banner konfirmasi.
5. **Simulasi Skor (`docs/assets/05-single-simulator.png`):** Contoh kontrak bulanan baru menghasilkan probabilitas `80.5%` (`Risiko Tinggi`), penawaran rekomendasi, dan 3 faktor kontribusi.
6. **Audit & Akun (`docs/assets/06-audit-admin.png`):** Daftar 3 akun staf dan jejak audit menampilkan aksi `CASE_UPDATED` serta `PREDICT_SINGLE` secara kronologis.

---

## 5. Kesimpulan & Rekomendasi Rilis

Seluruh kriteria keluar (*exit criteria*) pada `test-strategy-dan-plan.md` telah terpenuhi (100% suite otomatis lulus, 100% kebutuhan FR/NFR tercakup, 0 cacat Kritis/Tinggi terbuka, seluruh target performa `NFR-01` tercapai). **Status: LAYAK RILIS (*Go for Release*).**
