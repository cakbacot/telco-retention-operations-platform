# Daftar Periksa User Acceptance Testing (UAT Checklist)

Daftar periksa ini digunakan bersama perwakilan bisnis (*Retention Specialist*, *Retention Team Lead*, dan *System Administrator*) untuk memvalidasi bahwa **RetainOps** siap dioperasikan sesuai kebutuhan kerja harian.

---

## 1. Skenario UAT — Retention Specialist (`agent`)

| ID | Skenario Penerimaan Bisnis | Kriteria Lulus | Hasil Verifikasi |
| :--- | :--- | :--- | :---: |
| `UAT-01` | Login dengan akun `agent` (`AgentRetensi!2026`) | Masuk ke `01 Ringkasan`; tab `06 Audit & Akun` dan tombol `+ Tambah Pelanggan` tidak muncul. | **Terpenuhi** |
| `UAT-02` | Menyaring antrean pelanggan `Risiko Tinggi` & kontrak `Month-to-month` | Tabel hanya menampilkan akun yang sesuai filter, terurut probabilitas tertinggi, dan dapat diekspor ke CSV. | **Terpenuhi** |
| `UAT-03` | Membuka kasus retensi baru dari antrean & mengawal status `Open` &rarr; `Contacted` &rarr; `Offer Sent` &rarr; `Retained` | Sistem membentuk nomor `RET-2026-xxxx`, mewajibkan catatan interaksi di setiap tahap, dan menolak lompatan status tidak sah. | **Terpenuhi** |
| `UAT-04` | Menjalankan simulasi skor tunggal (*what-if*) | Probabilitas, kategori risiko, rekomendasi penawaran, dan 3 faktor penjelas tampil jelas. | **Terpenuhi** |
| `UAT-05` | Menjalankan unggah CSV dalam mode simulasi | Opsi simpan ke direktori terkunci bagi `agent`; tabel peringkat batch tampil terurut dari risiko tertinggi. | **Terpenuhi** |

---

## 2. Skenario UAT — Retention Team Lead (`lead`)

| ID | Skenario Penerimaan Bisnis | Kriteria Lulus | Hasil Verifikasi |
| :--- | :--- | :--- | :---: |
| `UAT-06` | Memantau eksposur MRR risiko tinggi dan rasio keberhasilan retensi di Dashboard | Angka MRR segmen Tinggi/Sedang/Rendah dan jumlah kasus per status akurat terhadap database. | **Terpenuhi** |
| `UAT-07` | Menambahkan pelanggan baru dan mengimpor batch CSV dengan opsi simpan ke direktori | Data tersimpan di `customers`, langsung terskor model `.pth`, dan muncul di antrean pencarian. | **Terpenuhi** |
| `UAT-08` | Mengalihkan penugasan kasus antar petugas & membuka ulang kasus terminal (`Retained` &rarr; `Open`) | Penugasan berubah dan status kembali `Open` dengan catatan alasan tersimpan di linimasa. | **Terpenuhi** |
| `UAT-09` | Memeriksa jejak audit di tab `06 Audit & Akun` | Seluruh aktivitas login, ekspor CSV, impor batch, dan perubahan kasus tampil kronologis; panel manajemen akun staf tetap tersembunyi. | **Terpenuhi** |

---

## 3. Skenario UAT — System Administrator (`admin`)

| ID | Skenario Penerimaan Bisnis | Kriteria Lulus | Hasil Verifikasi |
| :--- | :--- | :--- | :---: |
| `UAT-10` | Membuat akun staf baru (`POST /api/users`) dan memverifikasi login akun tersebut | Akun baru tampil di daftar staf dan dapat masuk sesuai perannya. | **Terpenuhi** |
| `UAT-11` | Menonaktifkan akun staf yang tidak lagi bertugas | Akun nonaktif langsung ditolak saat mencoba login (`HTTP 403`); sistem mencegah admin menonaktifkan dirinya sendiri (`HTTP 409`). | **Terpenuhi** |
| `UAT-12` | Verifikasi eksekusi lokal (`uvicorn`) dan kontainer (`docker compose up`) | Endpoint `/api/health` mengembalikan `status: ok` dan `database: connected`. | **Terpenuhi** |

---

## 4. Ringkasan Persetujuan

- **Total Item UAT:** 12 / 12 Terpenuhi (100%).
- **Keputusan UAT:** Disetujui untuk operasional lingkungan demo/portofolio.
