# UML Activity Diagram

Dokumen ini memodelkan alur aktivitas operasional harian lintas peran (*cross-functional workflow*) pada **RetainOps — Telco Customer Retention & Churn Operations Platform**, mulai dari pembaruan data/impor batch oleh supervisor, penyaringan antrean risiko tinggi, simulasi penawaran, eksekusi kontak pelanggan oleh spesialis retensi, hingga penutupan kasus dan pengawasan jejak audit.

Keterkaitan kebutuhan sistem:
- **Kebutuhan Fungsional**: `FR-01` s.d. `FR-14`
- **User Stories**: `US-01` s.d. `US-12`

---

## 1. Diagram Aktivitas Siklus Operasional Retensi Harian

Diagram menggunakan pengelompokan *swimlane* (`subgraph`) untuk memisahkan tanggung jawab antara **Retention Team Lead (`lead`)**, **Retention Specialist (`agent`)**, **Mesin Sistem RetainOps (`FastAPI + PyTorch + SQLite`)**, dan **System Administrator (`admin`)**.

```mermaid
flowchart TD
    subgraph AdminLane["System Administrator (admin)"]
        A0(["Mulai Tata Kelola Akun"]) --> A1["Kelola Akun Staf Aktif di Tab 06 (GET/POST/PATCH /api/users)"]
    end

    subgraph LeadLane["Retention Team Lead (lead / supervisor)"]
        L1["Login & Tinjau KPI Eksposur MRR Risiko Tinggi di Tab 01"]
        L2{"Ada Data Pelanggan Baru / Batch CSV?"}
        L3["Unggah Batch CSV dengan persist_customers=true atau Tambah Pelanggan"]
        L4["Tinjau Kasus Tanpa Petugas & Tugaskan Agent di Tab 03"]
        L5["Evaluasi Tingkat Retensi Berhasil, Ekspor CSV & Tinjau Audit Log Tab 06"]
        L6{"Perlu Buka Kembali Kasus Terminal?"}
        L7["Reopen Kasus Retained/Churned ke Status Open (PATCH /api/cases/{id})"]
    end

    subgraph SystemLane["Sistem RetainOps (FastAPI + ChurnModel .pth + SQLite)"]
        S1["Hitung Skor PyTorch (30 Fitur), Kategori Risiko, 3 Faktor & Rekomendasi"]
        S2["Urutkan Antrean Pelanggan Berdasarkan churn_probability DESC"]
        S3{"Cek Kasus Aktif Pelanggan"}
        S4["Tolak HTTP 409 Conflict (Cegah Duplikasi Kasus Aktif)"]
        S5["Buat Tiket RET-2026-XXXX (Status: Open) + Catat case_notes & audit_logs"]
        S6{"Validasi State Machine ALLOWED_TRANSITIONS"}
        S7["Tolak HTTP 409 Conflict (Transisi Tidak Sah)"]
        S8["Simpan Status Baru, Perbarui closed_at & Tulis case_notes + audit_logs"]
    end

    subgraph AgentLane["Retention Specialist (agent)"]
        G1["Buka Tab 02 Antrean Pelanggan & Filter Segmen Risiko Tinggi"]
        G2["Uji Skenario Kontrak / Diskon di Tab 04 Simulasi Skor (Opsional)"]
        G3["Klik Buka Kasus pada Akun Prioritas Tertinggi"]
        G4["Hubungi Pelanggan (Telepon / Pesan) & Perbarui Status ke Contacted"]
        G5{"Pelanggan Masih Berminat?"}
        G6["Kirim Paket Retensi & Perbarui Status ke Offer Sent"]
        G7{"Keputusan Akhir Pelanggan?"}
        G8["Perbarui Status ke Retained & Catat Kesepakatan"]
        G9["Perbarui Status ke Churned & Catat Alasan Berhenti"]
    end

    A1 --> L1
    L1 --> L2
    L2 -- "Ya" --> L3
    L3 --> S1
    L2 -- "Tidak" --> S2
    S1 --> S2
    S2 --> L4
    L4 --> G1
    G1 --> G2
    G2 --> G3
    G3 --> S3
    S3 -- "Sudah Ada Kasus Aktif" --> S4
    S4 --> G1
    S3 -- "Belum Ada Kasus Aktif" --> S5
    S5 --> G4
    G4 --> S6
    S6 -- "Melanggar Aturan" --> S7
    S7 --> G4
    S6 -- "Transisi Valid" --> S8
    S8 --> G5
    G5 -- "Ya, Negosiasi Paket" --> G6
    G5 -- "Tidak, Menolak Bertahan" --> G9
    G6 --> G7
    G7 -- "Setuju Bertahan" --> G8
    G7 -- "Batal / Pindah Operator" --> G9
    G8 --> L5
    G9 --> L5
    L5 --> L6
    L6 -- "Ya (Audit / Koreksi)" --> L7
    L7 --> G4
    L6 -- "Tidak" --> Z(["Siklus Harian Selesai & Teraudit"])
```

---

## 2. Rincian Tahapan Aktivitas Operasional

### Tahap 1 — Pemantauan Eksposur Pendapatan & Penyegaran Data (`US-01`, `US-02`, `US-04`, `US-06`)
1. **Autentikasi Berdasarkan Peran**: Staf masuk melalui layar login (`POST /api/auth/login`). Sistem memvalidasi hash `PBKDF2-HMAC-SHA256`, memeriksa `is_active = 1`, dan menerbitkan Bearer token `HMAC-SHA256`.
2. **Evaluasi Eksposur MRR**: Pada Tab `01 Ringkasan`, *Retention Team Lead* memeriksa total pelanggan terpantau, jumlah akun Risiko Tinggi (`probabilitas >= 65%`), nilai dolar **Eksposur MRR Risiko Tinggi**, serta proporsi visual pada *MRR Risk-Exposure Strip*.
3. **Injeksi Data Pelanggan Baru**: Apabila terdapat gelombang pelanggan baru atau perubahan profil tagihan, `lead` mengunggah berkas CSV melalui Tab `05 Batch CSV` dengan mengaktifkan opsi **Simpan / perbarui ke direktori pelanggan** (`persist_customers=true`) atau menggunakan formulir registrasi di Tab `02`. Sistem menjalankan inferensi `churn_model.pth`, mengisi otomatis `TotalCharges` bila kosong, dan menyimpan hasil ke tabel `customers` serta `churn_assessments`.

### Tahap 2 — Triase Antrean Prioritas & Simulasi Skenario (`US-03`, `US-05`, `US-08`)
1. **Penyaringan Antrean**: *Retention Specialist* (`agent`) membuka Tab `02 Antrean Pelanggan` yang secara otomatis mengurutkan pelanggan dari `churn_probability` tertinggi (`ORDER BY COALESCE(la.churn_probability, 0) DESC`). Petugas dapat menyaring segmen `Tinggi` dan jenis kontrak `Month-to-month`.
2. **Simulasi Intervensi (*What-If Analysis*)**: Sebelum menghubungi pelanggan dengan tagihan tinggi, petugas dapat membuka Tab `04 Simulasi Skor` untuk menguji seberapa jauh probabilitas churn turun apabila pelanggan dimigrasikan dari `Month-to-month` + `Electronic check` ke kontrak `One year` + `Bank transfer (automatic)` + tambahan `TechSupport`.
3. **Pembukaan Tiket Kasus**: Petugas menekan tombol **Buka Kasus** pada baris pelanggan sasaran. Sistem memverifikasi ketiadaan kasus aktif (`Open`, `Contacted`, atau `Offer Sent`) untuk pelanggan tersebut. Jika belum ada, sistem membuat kasus berstatus `Open` dengan nomor urut `RET-2026-XXXX`, menetapkan prioritas otomatis (`High` untuk risiko `Tinggi`), dan menugaskannya langsung ke `agent` pembuat.

### Tahap 3 — Eksekusi Intervensi & Penegakan Siklus Status (`US-09`, `US-10`)
1. **Kontak Pertama (`Open` &rarr; `Contacted`)**: Petugas menghubungi pelanggan, mendengarkan keluhan (misalnya harga Fiber optic atau ketiadaan dukungan teknis), lalu mencatat ringkasan percakapan di formulir detail kasus.
2. **Pengiriman Penawaran (`Contacted` &rarr; `Offer Sent`)**: Mengacu pada kotak **Rekomendasi Penawaran Sistem** (contoh: *"Konversi ke kontrak 1 tahun dengan diskon tagihan 15% + Bundel Tech Support & Online Security gratis 3 bulan"*), petugas mengirimkan penawaran resmi atau langsung menutup ke `Retained`/`Churned` jika keputusan tercapai saat telepon pertama.
3. **Iterasi Negosiasi (`Offer Sent` &rarr; `Contacted`)**: Apabila pelanggan meminta penyesuaian paket setelah menerima penawaran, status dapat dikembalikan ke `Contacted` untuk negosiasi ulang sebelum keputusan final.
4. **Penyelesaian Terminal (`Retained` atau `Churned`)**: Setelah pelanggan memberikan keputusan akhir, kasus ditutup ke `Retained` atau `Churned`. Sistem mengisi stempel waktu `closed_at` dan memperbarui rasio **Tingkat Retensi Berhasil** pada dashboard.

### Tahap 4 — Pelaporan, Pembukaan Ulang & Pengawasan Audit (`US-07`, `US-10`, `US-11`, `US-12`)
1. **Ekspor Pelaporan**: Petugas atau supervisor dapat mengunduh daftar antrean terfilter melalui tombol **Ekspor Antrean CSV** (`GET /api/customers/export.csv`), yang turut terekam sebagai aksi `EXPORT_CSV` di log audit.
2. **Pembukaan Kembali (*Reopen*) oleh Supervisor**: Jika ditemukan kesalahan penutupan kasus atau pelanggan yang berstatus `Churned` menghubungi kembali untuk aktif ulang, `lead` atau `admin` dapat mengembalikan status kasus terminal ke `Open` (sedangkan `agent` ditolak dengan HTTP `409`).
3. **Audit & Manajemen Akun**: `lead` dan `admin` memantau kronologi kejadian sistem di Tab `06 Audit & Akun` (`GET /api/audit-logs`), sementara `admin` mengelola siklus aktif/nonaktif akun staf (`GET/POST/PATCH /api/users`).

---

## 3. Matriks Keterlibatan Peran per Aktivitas

| Aktivitas Operasional | `agent` | `lead` | `admin` | Endpoint Backend Terkait |
| :--- | :---: | :---: | :---: | :--- |
| Memantau KPI & Eksposur MRR di Dashboard | Ya | Ya | Ya | `GET /api/dashboard/summary`, `GET /api/model-info` |
| Menyaring antrean pelanggan & ekspor CSV | Ya | Ya | Ya | `GET /api/customers`, `GET /api/customers/export.csv` |
| Menjalankan simulasi tunggal & batch mode simulasi | Ya | Ya | Ya | `POST /api/predict`, `POST /api/predict/batch`, `POST /api/batch/csv` |
| Menambah/memperbarui pelanggan & simpan impor CSV | Tidak (`403`) | Ya | Ya | `POST /api/customers`, `POST /api/batch/csv` (`persist_customers=true`) |
| Membuka kasus baru & memperbarui kasus milik sendiri | Ya | Ya | Ya | `POST /api/cases`, `PATCH /api/cases/{id}` |
| Mengalihkan petugas kasus (`assigned_to`) ke staf lain | Tidak (`403`) | Ya | Ya | `POST /api/cases`, `PATCH /api/cases/{id}` |
| Membuka kembali (*reopen*) kasus terminal ke `Open` | Tidak (`409`) | Ya | Ya | `PATCH /api/cases/{id}` |
| Meninjau daftar log audit operasional | Tidak (`403`) | Ya | Ya | `GET /api/audit-logs` |
| Membuat akun baru & menonaktifkan akun staf | Tidak (`403`) | Tidak (`403`) | Ya | `GET /api/users`, `POST /api/users`, `PATCH /api/users/{id}/status` |
