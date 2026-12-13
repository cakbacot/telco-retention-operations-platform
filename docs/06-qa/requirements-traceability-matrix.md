# Requirements Traceability Matrix (RTM)

Dokumen ini menyajikan matriks ketertelusuran dua arah (*bidirectional traceability*) antara **Kebutuhan Fungsional (`FR-01`..`FR-14`)**, **Kebutuhan Non-Fungsional (`NFR-01`..`NFR-08`)**, **User Stories (`US-01`..`US-12`)**, implementasi pengujian otomatis di `backend/tests/test_api.py`, serta spesifikasi kasus uji di `docs/06-qa/test-case.md` (`TC-01`..`TC-38`).

---

## 1. Ringkasan Cakupan Ketertelusuran

| Kategori Kebutuhan | Jumlah Item | Tercakup oleh Kasus Uji | Persentase Cakupan | Status |
| :--- | :-: | :-: | :-: | :-: |
| **Kebutuhan Fungsional (`FR-01`..`FR-14`)** | 14 | 14 | **100%** | Lengkap |
| **Kebutuhan Non-Fungsional (`NFR-01`..`NFR-08`)** | 8 | 8 | **100%** | Lengkap |
| **User Stories (`US-01`..`US-12`)** | 12 | 12 | **100%** | Lengkap |
| **Kasus Uji (`TC-01`..`TC-38`)** | 38 | 38 Lulus | **100%** | Terverifikasi |

---

## 2. Ketertelusuran Maju: Kebutuhan Fungsional (`FR-01` s.d. `FR-14`)

| ID Kebutuhan | Prioritas | Deskripsi Kebutuhan Fungsional | User Story Terkait | Fungsi Uji Otomatis (`backend/tests/test_api.py`) | ID Test Case (`test-case.md`) | Status Cakupan |
| :--- | :-: | :--- | :-: | :--- | :--- | :-: |
| **FR-01** | Must | Autentikasi sesi pengguna (login Bearer token & validasi status aktif) | `US-01` | `test_password_hash_and_verify`, `test_access_token_tamper_and_expiry`, `test_unauthenticated_requests_rejected`, `test_login_valid_and_invalid_credentials`, `test_rbac_restrictions_for_agent_and_lead` | `TC-01`, `TC-02`, `TC-03`, `TC-05`, `TC-06`, `TC-07`, `TC-08`, `TC-35` | **100% (Lulus)** |
| **FR-02** | Must | Otorisasi berbasis tiga peran RBAC (`agent`, `lead`, `admin`) | `US-01` | `test_rbac_restrictions_for_agent_and_lead`, `test_batch_json_and_csv_workflow`, `test_retention_case_lifecycle_and_state_rules` | `TC-05`, `TC-09`, `TC-10`, `TC-11`, `TC-12`, `TC-13`, `TC-34` | **100% (Lulus)** |
| **FR-03** | Must | Dashboard ringkasan KPI & distribusi eksposur MRR per segmen risiko | `US-02` | `test_dashboard_summary_and_model_info` | `TC-36`, `TC-38` | **100% (Lulus)** |
| **FR-04** | Must | Direktori & antrean pelanggan terurut probabilitas churn tertinggi dengan pencarian dan filter | `US-03` | `test_batch_json_and_csv_workflow`, `test_retention_case_lifecycle_and_state_rules` | `TC-28`, `TC-29`, `TC-30` | **100% (Lulus)** |
| **FR-05** | Should | Registrasi & pembaruan profil pelanggan beserta penilaian ulang skor (`lead`/`admin`) | `US-04` | `test_rbac_restrictions_for_agent_and_lead`, `test_batch_json_and_csv_workflow` | `TC-10`, `TC-12`, `TC-28` | **100% (Lulus)** |
| **FR-06** | Must | Evaluasi skor churn pelanggan tunggal dengan perhitungan `TotalCharges` otomatis bila kosong | `US-05` | `test_single_prediction_and_total_charges_autofill`, `test_boundary_values_accepted`, `test_invalid_prediction_payloads_rejected_422` | `TC-16`, `TC-17`, `TC-18`, `TC-19`, `TC-20`, `TC-21`, `TC-22`, `TC-38` | **100% (Lulus)** |
| **FR-07** | Must | Klasifikasi kategori risiko (`Rendah`/`Sedang`/`Tinggi`), 3 faktor penjelas, dan rekomendasi penawaran retensi | `US-05` | `test_model_encoding_and_offer_rules`, `test_risk_category_boundaries`, `test_single_prediction_and_total_charges_autofill` | `TC-16`, `TC-17`, `TC-18`, `TC-24` | **100% (Lulus)** |
| **FR-08** | Should | Pemrosesan skor massal melalui JSON batch & unggah CSV (mode simulasi maupun simpan ke direktori) | `US-06` | `test_batch_json_and_csv_workflow` | `TC-11`, `TC-25`, `TC-26`, `TC-27`, `TC-28`, `TC-38` | **100% (Lulus)** |
| **FR-09** | Should | Ekspor antrean pelanggan terfilter ke berkas CSV & unduh template CSV contoh | `US-07` | `test_batch_json_and_csv_workflow` | `TC-27`, `TC-29` | **100% (Lulus)** |
| **FR-10** | Must | Pembukaan kasus retensi pelanggan dengan pencegahan duplikasi kasus aktif | `US-08` | `test_retention_case_lifecycle_and_state_rules` | `TC-30`, `TC-31` | **100% (Lulus)** |
| **FR-11** | Must | Pembaruan siklus status kasus retensi sesuai aturan *state machine* dan pencatatan riwayat interaksi (`case_notes`) | `US-09` | `test_retention_case_lifecycle_and_state_rules` | `TC-32`, `TC-33`, `TC-37` | **100% (Lulus)** |
| **FR-12** | Should | Penugasan petugas kasus & pembukaan kembali (*reopen*) kasus terminal oleh supervisor (`lead`/`admin`) | `US-10` | `test_retention_case_lifecycle_and_state_rules` | `TC-34`, `TC-37` | **100% (Lulus)** |
| **FR-13** | Should | Pencatatan dan peninjauan jejak audit operasional (`audit_logs`) | `US-11` | `test_rbac_restrictions_for_agent_and_lead` | `TC-06`, `TC-09`, `TC-12`, `TC-29`, `TC-37` | **100% (Lulus)** |
| **FR-14** | Could | Manajemen akun staf (lihat daftar, tambah akun baru, aktifkan/nonaktifkan akun oleh `admin`) | `US-12` | `test_rbac_restrictions_for_agent_and_lead` | `TC-07`, `TC-09`, `TC-12`, `TC-13`, `TC-14`, `TC-15` | **100% (Lulus)** |

---

## 3. Ketertelusuran Maju: Kebutuhan Non-Fungsional (`NFR-01` s.d. `NFR-08`)

| ID NFR | Kategori | Spesifikasi Kebutuhan Non-Fungsional | Metode & Artefak Verifikasi | Fungsi Uji Otomatis (`backend/tests/test_api.py`) | ID Test Case (`test-case.md`) | Status Cakupan |
| :--- | :--- | :--- | :--- | :--- | :--- | :-: |
| **NFR-01** | Performance | Waktu respons p95 prediksi tunggal `< 150 ms` dan agregasi dashboard `< 100 ms` pada eksekusi lokal | Benchmark 100 permintaan berurutan via `TestClient` (termasuk tulis SQLite & audit log) | Benchmark integrasi pada `create_app` | `TC-38` | **100% (Lulus: p95 `95,70 ms` & dashboard `10,58 ms`)** |
| **NFR-02** | Security | Hash password `PBKDF2-HMAC-SHA256` (200.000 iterasi), token `HMAC-SHA256` berbatas waktu, dan query SQL terparameterisasi | Unit test kriptografi, uji *tampering* & kedaluwarsa token, uji penolakan `401`/`403`, inspeksi query `?` di `repositories.py` | `test_password_hash_and_verify`, `test_access_token_tamper_and_expiry`, `test_unauthenticated_requests_rejected`, `test_rbac_restrictions_for_agent_and_lead` | `TC-01`, `TC-02`, `TC-03`, `TC-08`, `TC-09`, `TC-10`, `TC-11` | **100% (Lulus)** |
| **NFR-03** | Data Integrity | Skema SQLite ternormalisasi 3NF dengan `FOREIGN KEY` dan `CHECK` constraints aktif | Eksekusi DDL `PRAGMA foreign_keys = ON` di tiap koneksi, uji keunikan username, pencegahan duplikasi kasus aktif, relasi `case_notes` | `test_rbac_restrictions_for_agent_and_lead`, `test_retention_case_lifecycle_and_state_rules` | `TC-14`, `TC-30`, `TC-31`, `TC-33` | **100% (Lulus)** |
| **NFR-04** | Portability | Berjalan di localhost cukup dengan Python 3.10+ (tanpa build Node.js) maupun melalui Docker Compose | Uji `GET /api/health` dan penyajian bundel statis `/`, `/static/app.js`, `/static/style.css` tanpa bundler Node | `test_health_and_static_ui` | `TC-04`, `TC-35` | **100% (Lulus)** |
| **NFR-05** | Usability & Accessibility | Sistem desain Swiss Grid responsif dengan kontras warna memenuhi WCAG AA dan navigasi keyboard (`focus-visible`) | Verifikasi browser `1440x900`, `1280x800`, dan breakpoint `<= 1024px`; kontras `#111315` di atas `#FF4F00` (~5,6:1) | `test_health_and_static_ui` + Verifikasi E2E Browser | `TC-35`, `TC-36` | **100% (Lulus)** |
| **NFR-06** | Reliability & Validation | Validasi skema input ketat menggunakan Pydantic v2 (HTTP `422`) dan penanganan konflik status bisnis (HTTP `409`) | 8 payload negatif prediksi, batas kuota batch, `ValueError` encoder, serta 4 skenario konflik `409` | `test_invalid_prediction_payloads_rejected_422`, `test_boundary_values_accepted`, `test_unknown_category_raises_value_error`, `test_batch_json_and_csv_workflow`, `test_retention_case_lifecycle_and_state_rules`, `test_rbac_restrictions_for_agent_and_lead` | `TC-14`, `TC-15`, `TC-20`, `TC-21`, `TC-22`, `TC-23`, `TC-26`, `TC-31`, `TC-32`, `TC-34` | **100% (Lulus)** |
| **NFR-07** | Reproducibility | Pipeline pelatihan model `train_model.py` deterministik (`seed=42`) dengan artefak mandiri `.pth` | Verifikasi metadata `/api/model-info` (`feature_count=30`, `roc_auc=0.8418`) dan konsistensi vektor encoding | `test_model_encoding_and_offer_rules`, `test_dashboard_summary_and_model_info` | `TC-16`, `TC-36` | **100% (Lulus)** |
| **NFR-08** | Maintainability | Pemisahan lapisan kode (`config`, `db`, `security`, `model_service`, `repositories`, `services`, `main`) dan cakupan uji otomatis `pytest` | Eksekusi 15 fungsi uji (`27` item tes) terisolasi `tmp_path` melalui pabrik `create_app(settings)` | Seluruh fungsi di `backend/tests/test_api.py` (27/27 lulus) | `TC-01`..`TC-34`, `TC-38` | **100% (Lulus)** |

---

## 4. Ketertelusuran User Story (`US-01` s.d. `US-12`)

| ID User Story | Ringkasan Cerita Pengguna | Kebutuhan Terkait | Kasus Uji Verifikasi (`TC`) | Status |
| :--- | :--- | :--- | :--- | :-: |
| **US-01** | Masuk ke sistem sesuai peran kerja | `FR-01`, `FR-02` | `TC-05`, `TC-06`, `TC-07`, `TC-08`, `TC-09`, `TC-35` | **Terverifikasi** |
| **US-02** | Memantau eksposur MRR berisiko dan tingkat keberhasilan retensi di dashboard | `FR-03` | `TC-36`, `TC-38` | **Terverifikasi** |
| **US-03** | Mencari dan memfilter antrean prioritas pelanggan berisiko tinggi | `FR-04` | `TC-28`, `TC-29`, `TC-30` | **Terverifikasi** |
| **US-04** | Menambahkan atau memperbarui profil pelanggan di direktori (`lead`/`admin`) | `FR-05` | `TC-10`, `TC-12`, `TC-28` | **Terverifikasi** |
| **US-05** | Menjalankan simulasi skor churn tunggal beserta faktor penjelas & rekomendasi aksi | `FR-06`, `FR-07` | `TC-16`, `TC-17`, `TC-18`, `TC-19`, `TC-20`, `TC-21`, `TC-22`, `TC-24` | **Terverifikasi** |
| **US-06** | Mengunggah berkas CSV pelanggan untuk pemeringkatan risiko massal | `FR-08` | `TC-11`, `TC-25`, `TC-26`, `TC-27`, `TC-28` | **Terverifikasi** |
| **US-07** | Mengekspor daftar antrean risiko pelanggan ke CSV untuk pelaporan | `FR-09` | `TC-27`, `TC-29` | **Terverifikasi** |
| **US-08** | Membuka kasus retensi baru langsung dari antrean pelanggan berisiko | `FR-10` | `TC-30`, `TC-31` | **Terverifikasi** |
| **US-09** | Memperbarui status tindak lanjut kasus dan mencatat hasil kontak pelanggan | `FR-11` | `TC-32`, `TC-33`, `TC-37` | **Terverifikasi** |
| **US-10** | Menugaskan petugas dan membuka kembali kasus yang telah ditutup (`lead`/`admin`) | `FR-12` | `TC-34`, `TC-37` | **Terverifikasi** |
| **US-11** | Meninjau log audit aktivitas sistem (`lead`/`admin`) | `FR-13` | `TC-06`, `TC-09`, `TC-12`, `TC-29`, `TC-37` | **Terverifikasi** |
| **US-12** | Mengelola pembuatan dan status aktif akun staf (`admin`) | `FR-14` | `TC-07`, `TC-13`, `TC-14`, `TC-15` | **Terverifikasi** |

---

## 5. Ketertelusuran Balik (*Backward Traceability*): Fungsi `pytest` &rarr; Kasus Uji &rarr; Kebutuhan

Tabel berikut memastikan tidak ada pengujian yatim (*orphan test*) di `backend/tests/test_api.py` dan seluruh 27 item eksekusi `pytest` maupun 4 skenario non-pytest (E2E browser & benchmark) memetakan kembali ke kebutuhan resmi:

| No | Fungsi di `backend/tests/test_api.py` / Metode Verifikasi | Jumlah Item `pytest` | ID Test Case (`TC`) | Rujukan `FR` / `NFR` / `US` |
| :-: | :--- | :-: | :--- | :--- |
| 1 | `test_password_hash_and_verify` | 1 | `TC-01` | `FR-01`, `NFR-02`, `NFR-08` |
| 2 | `test_access_token_tamper_and_expiry` | 1 | `TC-02`, `TC-03` | `FR-01`, `NFR-02`, `NFR-08` |
| 3 | `test_model_encoding_and_offer_rules` | 1 | `TC-16` | `FR-06`, `FR-07`, `NFR-07`, `US-05` |
| 4 | `test_unknown_category_raises_value_error` | 1 | `TC-23` | `NFR-06`, `NFR-08` |
| 5 | `test_risk_category_boundaries` *(parametrized: 6 titik batas)* | 6 | `TC-24` | `FR-07`, `US-05` |
| 6 | `test_health_and_static_ui` | 1 | `TC-04` | `NFR-04`, `NFR-05`, `NFR-08` |
| 7 | `test_unauthenticated_requests_rejected` | 1 | `TC-08` | `FR-01`, `NFR-02`, `US-01` |
| 8 | `test_login_valid_and_invalid_credentials` | 1 | `TC-05`, `TC-06` | `FR-01`, `FR-02`, `FR-13`, `US-01` |
| 9 | `test_rbac_restrictions_for_agent_and_lead` | 1 | `TC-05`, `TC-07`, `TC-09`, `TC-10`, `TC-12`, `TC-13`, `TC-14`, `TC-15` | `FR-01`, `FR-02`, `FR-05`, `FR-13`, `FR-14`, `NFR-02`, `NFR-03`, `NFR-06`, `US-01`, `US-04`, `US-11`, `US-12` |
| 10 | `test_single_prediction_and_total_charges_autofill` | 1 | `TC-17`, `TC-18`, `TC-19` | `FR-06`, `FR-07`, `US-05` |
| 11 | `test_invalid_prediction_payloads_rejected_422` *(parametrized: 8 payload)* | 8 | `TC-21`, `TC-22` | `FR-06`, `NFR-06`, `US-05` |
| 12 | `test_boundary_values_accepted` | 1 | `TC-20` | `FR-06`, `NFR-06`, `US-05` |
| 13 | `test_batch_json_and_csv_workflow` | 1 | `TC-11`, `TC-25`, `TC-26`, `TC-27`, `TC-28`, `TC-29` | `FR-02`, `FR-04`, `FR-05`, `FR-08`, `FR-09`, `FR-13`, `NFR-06`, `US-03`, `US-06`, `US-07` |
| 14 | `test_retention_case_lifecycle_and_state_rules` | 1 | `TC-30`, `TC-31`, `TC-32`, `TC-33`, `TC-34` | `FR-02`, `FR-04`, `FR-10`, `FR-11`, `FR-12`, `NFR-03`, `NFR-06`, `US-08`, `US-09`, `US-10` |
| 15 | `test_dashboard_summary_and_model_info` | 1 | `TC-36` | `FR-03`, `NFR-07`, `US-02` |
| 16 | *Verifikasi End-to-End Browser (6 Layar SPA Vue.js 3)* | Manual/E2E | `TC-35`, `TC-36`, `TC-37` | `FR-01`, `FR-03`, `FR-11`, `FR-12`, `FR-13`, `NFR-04`, `NFR-05`, `US-01`, `US-02`, `US-09`, `US-10`, `US-11` |
| 17 | *Benchmark Latensi 100 Panggilan (`TestClient` + SQLite)* | Benchmark | `TC-38` | `NFR-01`, `NFR-08`, `FR-03`, `FR-06`, `FR-08` |
| **Total** | **15 Fungsi `pytest` + Verifikasi E2E + Benchmark** | **27 Item `pytest`** | **`TC-01` s.d. `TC-38`** | **14 `FR`, 8 `NFR`, 12 `US` (100%)** |
