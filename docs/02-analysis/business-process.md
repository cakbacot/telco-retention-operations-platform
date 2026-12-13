# Pemodelan Proses Bisnis (As-Is vs To-Be)

Dokumen ini membandingkan alur kerja penanganan pelanggan berhenti berlangganan (*churn*) sebelum sistem diterapkan (**As-Is**) dengan alur kerja operasional proaktif setelah implementasi **RetainOps** (**To-Be**).

---

## 1. Proses Bisnis Saat Ini (As-Is — Reaktif)

Sebelum RetainOps digunakan, divisi retensi baru mengetahui risiko berhenti berlangganan ketika pelanggan menghubungi pusat layanan untuk mengajukan pemutusan kontrak. Pengolahan data dilakukan secara manual melalui *spreadsheet* tanpa pemeringkatan risiko yang seragam.

```mermaid
flowchart TD
    A["Pelanggan Mengajukan Pemutusan Layanan"] --> B["Customer Service Mencatat Tiket Manual"]
    B --> C["Tiket Diteruskan ke Tim Retensi via Spreadsheet"]
    C --> D{"Apakah Pelanggan Masih Bisa Dihubungi?"}
    D -- "Tidak" --> E["Layanan Terputus (Churn Tidak Tercegah)"]
    D -- "Ya" --> F["Petugas Menawarkan Diskon Generik Tanpa Profil Risiko"]
    F --> G{"Pelanggan Setuju Bertahan?"}
    G -- "Ya" --> H["Dicatat Manual di File Lokal"]
    G -- "Tidak" --> E
```

### Kelemahan Proses As-Is
1. **Terlambat Bertindak:** Intervensi baru dimulai setelah pelanggan memutuskan pindah ke kompetitor.
2. **Tidak Ada Prioritas Pendapatan (MRR):** Petugas menghubungi pelanggan secara acak tanpa melihat besaran tagihan bulanan maupun tingkat probabilitas churn.
3. **Penawaran Tidak Tepat Sasaran:** Diskon diberikan seragam tanpa melihat pemicu utama (misalnya kontrak bulanan, ketiadaan *Tech Support* pada layanan Fiber Optic, atau pembayaran *Electronic check*).
4. **Minim Akuntabilitas:** Tidak ada catatan linimasa status kasus maupun jejak audit perubahan keputusan.

---

## 2. Proses Bisnis Usulan (To-Be — Proaktif dengan RetainOps)

Dengan **RetainOps**, skor risiko dihitung lebih awal menggunakan model PyTorch (`churn_model.pth`), antrean diurutkan otomatis dari probabilitas tertinggi, dan tindak lanjut dikawal oleh mesin status kasus yang teraudit.

```mermaid
flowchart TD
    S1["Impor / Pembaruan Data Pelanggan (Batch CSV atau Form)"] --> S2["Model PyTorch Menghitung Probabilitas, Faktor & Penawaran"]
    S2 --> S3["Dashboard Menampilkan Eksposur MRR & Antrean Prioritas"]
    S3 --> S4{"Kategori Risiko Tinggi (>= 65%) atau Sedang?"}
    S4 -- "Rendah (< 35%)" --> S5["Pemantauan Rutin Tanpa Diskon"]
    S4 -- "Tinggi / Sedang" --> S6["Petugas / Lead Membuka Kasus Retensi (Status: Open)"]
    S6 --> S7["Petugas Menghubungi Pelanggan (Status: Contacted)"]
    S7 --> S8["Kirim Penawaran Retensi Spesifik (Status: Offer Sent)"]
    S8 --> S9{"Keputusan Pelanggan?"}
    S9 -- "Setuju Bertahan" --> S10["Tutup Kasus: Retained (Tercatat di KPI & Audit Log)"]
    S9 -- "Tetap Berhenti" --> S11["Tutup Kasus: Churned (Evaluasi Penyebab & Audit Log)"]
    S10 --> S12["Lead Meninjau Kinerja Retensi & Audit Periodik"]
    S11 --> S12
```

---

## 3. Matriks Perbandingan Dampak Operasional

| Aspek Operasional | Kondisi As-Is (Manual) | Kondisi To-Be (RetainOps) |
| :--- | :--- | :--- |
| **Pemicu Intervensi** | Reaktif setelah pelanggan minta berhenti | Proaktif berdasarkan probabilitas churn (`>= 65%` prioritas tinggi) |
| **Pemeringkatan Antrean** | Berdasarkan urutan tiket masuk (*FIFO*) | Diurutkan otomatis dari skor probabilitas tertinggi + visibilitas MRR |
| **Dasar Penawaran Retensi** | Intuisi petugas / diskon seragam | Rekomendasi berbasis aturan bisnis + 3 faktor kontribusi model |
| **Kontrol Siklus Kasus** | Status bebas di *spreadsheet*, rawan duplikasi | *State machine* tervalidasi (`409 Conflict` untuk lompatan/duplikasi) |
| **Kontrol Akses & Audit** | File bersama tanpa pembatasan peran | 3 peran RBAC (`agent`, `lead`, `admin`) + tabel `audit_logs` otomatis |
