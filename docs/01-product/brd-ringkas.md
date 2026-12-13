# Business Requirements Document (BRD) Ringkas — RetainOps

| Atribut Dokumen | Keterangan |
| :--- | :--- |
| **Inisiatif Bisnis** | Transformasi Operasional Retensi Pelanggan Proaktif Berbasis Risiko Churn |
| **Sistem Pendukung** | RetainOps (`v2.0.0`) |
| **Unit Pengusul** | Divisi Customer Retention & Revenue Protection |
| **Dokumen Terkait** | [Product Requirements Document (PRD)](prd.md), [Proses Bisnis As-Is vs To-Be](../02-analysis/business-process.md) |

---

## 1. Konteks Ekonomi Retensi Pelanggan Telekomunikasi

Model bisnis operator telekomunikasi bertumpu pada kesinambungan pendapatan berulang bulanan (*Monthly Recurring Revenue* / MRR) dari pelanggan layanan telepon, internet (*DSL* maupun *Fiber optic*), serta layanan nilai tambah (*Online Security*, *Online Backup*, *Device Protection*, *Tech Support*, dan paket *Streaming*).

Dalam struktur ekonomi telekomunikasi, berhenti berlangganan (*customer churn*) menimbulkan tiga dampak finansial langsung:
1. **Erosi MRR Seketika:** Setiap akun yang berhenti memotong arus kas bulanan secara permanen, dengan konsentrasi kerugian terbesar berada pada segmen pelanggan *Fiber optic* berbiaya bulanan tinggi (`USD 70` hingga `> USD 100` per bulan).
2. **Ketimpangan Biaya Akuisisi vs Retensi:** Biaya akuisisi pelanggan baru (pemasaran, komisi kanal penjualan, instalasi perangkat rumah/ONT) jauh melampaui biaya pemberian insentif retensi terarah seperti diskon konversi kontrak tahunan 15% atau bundel layanan *Tech Support* gratis selama 3 bulan.
3. **Kerentanan Kontrak Jangka Pendek & Pembayaran Manual:** Pelanggan dengan skema kontrak *Month-to-month* dan metode pembayaran *Electronic check* tidak memiliki hambatan kontrak untuk berpindah operator sewaktu-waktu, terutama pada masa berlangganan awal (*tenure* 1–6 bulan).

### Potret Eksposur Pendapatan pada Portofolio Awal Sistem (`seed.py`)
Berdasarkan evaluasi model aktual pada basis data operasional awal (30 akun pelanggan aktif dengan total MRR **`USD 2.191,80 / bulan`**):

| Segmen Risiko Churn | Ambang Probabilitas | Jumlah Akun | Proporsi Akun | Eksposur MRR / Bulan | Proporsi Total MRR |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Risiko Tinggi (`Tinggi`)** | `>= 65,0%` | 15 akun | `50,0%` | **`USD 1.240,15`** | **`56,58%`** |
| **Risiko Sedang (`Sedang`)** | `35,0%` s.d. `< 65,0%` | 4 akun | `13,3%` | **`USD 285,50`** | **`13,03%`** |
| **Risiko Rendah (`Rendah`)** | `< 35,0%` | 11 akun | `36,7%` | **`USD 666,15`** | **`30,39%`** |
| **Total Portofolio** | `0,0% – 100,0%` | **30 akun** | **`100,0%`** | **`USD 2.191,80`** | **`100,00%`** |

Data di atas memperlihatkan bahwa lebih dari separuh pendapatan bulanan (**`56,58%`** atau **`USD 1.240,15/bulan`**, setara **`USD 14.881,80/tahun`** pada sampel portofolio awal) terkonsentrasi pada segmen Risiko Tinggi. Tanpa sistem deteksi dan tindak lanjut terstruktur, eksposur pendapatan ini sangat rentan hilang sebelum tim retensi sempat bertindak.

---

## 2. Tujuan Bisnis (*Business Objectives*)

1. **BO-01 — Pergeseran dari Penanganan Reaktif ke Intervensi Proaktif:** Mengidentifikasi minimal `75%` pelanggan yang berpotensi berhenti berlangganan sebelum mereka mengajukan pemutusan (dicapai melalui model dengan *Recall* data uji **`78,34%`**).
2. **BO-02 — Perlindungan Pendapatan Berulang (MRR Protection):** Memfokuskan kapasitas harian petugas retensi pada akun dengan probabilitas churn dan nilai tagihan bulanan tertinggi melalui antrean kerja yang terurut otomatis.
3. **BO-03 — Disiplin Penawaran Retensi (*Offer Governance*):** Menghindari pemborosan diskon pada pelanggan berisiko rendah (`< 35%`) dan menyeragamkan skema penawaran pada pelanggan berisiko sedang/tinggi sesuai akar penyebab risikonya (jenis kontrak, ketiadaan dukungan teknis, atau metode pembayaran).
4. **BO-04 — Akuntabilitas & Keterlacakan Operasional:** Memastikan setiap intervensi pelanggan tercatat dalam siklus status kasus yang sah (`Open -> Contacted -> Offer Sent -> Retained / Churned`) lengkap dengan riwayat catatan kontak dan jejak audit sistem.

---

## 3. Pemangku Kepentingan Utama (*Key Stakeholders*)

| Pemangku Kepentingan | Peran dalam Organisasi | Kepentingan Bisnis Utama pada RetainOps |
| :--- | :--- | :--- |
| **Head of Customer Retention / VP Revenue** | Sponsor Bisnis | Menekan kehilangan MRR bulanan dan memantau tingkat keberhasilan intervensi retensi secara *real-time*. |
| **Retention Team Lead (`lead`)** | Pemilik Proses Operasional | Mengawasi antrean risiko tim, memuat batch data pelanggan periodik, mendistribusikan beban kasus, dan mengaudit aktivitas tim. |
| **Retention Specialist (`agent`)** | Pelaksana Lapangan | Memperoleh daftar prioritas kontak harian yang jelas beserta alasan risiko dan rekomendasi penawaran saat menghubungi pelanggan. |
| **Data Science & ML Engineering** | Penyedia Model Prediktif | Menjamin pipeline pelatihan (`train_model.py`) dan inferensi (`churn_model.pth`) konsisten, cepat, serta bebas penyimpangan fitur (*training-serving skew*). |
| **IT Operations & Security (`admin`)** | Pengelola Infrastruktur & Akses | Mengamankan akses data pelanggan berbasis RBAC, memelihara akun staf aktif, dan menjaga kemudahan deployment internal. |

---

## 4. Indikator Kinerja Utama (KPI Operasional & Finansial)

Keberhasilan bisnis pengoperasian RetainOps dipantau langsung melalui panel ringkasan eksekutif sistem (`GET /api/dashboard/summary`) dan laporan operasional berkala:

### 4.1 KPI Finansial
- **Eksposur MRR Risiko Tinggi (`mrr_high_risk`):** Total nilai tagihan bulanan (USD) dari seluruh pelanggan yang berada pada kategori risiko `Tinggi` (`>= 65%`). Digunakan sebagai ukuran nilai pendapatan prioritas utama yang wajib dilindungi bulan berjalan.
- **Rasio Eksposur MRR Berisiko (`High-Risk MRR Share`):** Persentase `mrr_high_risk / mrr_total`. Penurunan rasio ini dari waktu ke waktu mencerminkan keberhasilan konversi pelanggan berisiko tinggi menjadi kontrak jangka panjang yang lebih stabil.
- **Nilai MRR Terselamatkan (*Saved MRR*):** Akumulasi tagihan bulanan pelanggan yang kasus retensinya berhasil ditutup dengan status `Retained` (pada data kasus awal sistem, 2 dari 3 kasus selesai berhasil dipertahankan atau tingkat keberhasilan **`66,7%`**).

### 4.2 KPI Operasional
- **Tingkat Keberhasilan Retensi (`retention_success_rate`):** Proporsi kasus selesai yang berakhir `Retained` dibandingkan seluruh kasus tertutup (`Retained / (Retained + Churned) x 100%`), dengan target operasional berkelanjutan `>= 60,0%`.
- **Cakupan Penanganan Risiko Tinggi (*High-Risk Case Coverage*):** Persentase pelanggan segmen `Tinggi` yang telah memiliki kasus retensi aktif (`Open`, `Contacted`, atau `Offer Sent`) atau telah diselesaikan.
- **Kepatuhan Dokumentasi Kasus:** `100%` pembaruan status kasus wajib menyertakan catatan hasil interaksi (`note` minimal 3 karakter) dan tercatat ke `audit_logs`.

---

## 5. Analisis Biaya-Manfaat Singkat (*Cost-Benefit Analysis*)

### 5.1 Komponen Biaya Implementasi & Operasional (*Cost*)
- **Biaya Infrastruktur Rendah:** Arsitektur berbasis FastAPI, PyTorch CPU, SQLite file tunggal, dan Vue 3 tanpa server *build* terpisah memungkinkan RetainOps dijalankan pada satu mesin virtual internal ringan (1–2 vCPU, 2 GB RAM) atau kontainer Docker tunggal tanpa biaya lisensi basis data komersial.
- **Biaya Insentif Retensi Terkendali:** Aturan `recommend_offer` mencegah pemberian diskon 15% kepada pelanggan segmen Risiko Rendah (`30,39%` dari total MRR portofolio awal), sehingga anggaran promosi hanya dialokasikan pada akun yang benar-benar terindikasi berisiko keluar.
- **Biaya Operasional Kontak Agen (*False Positive Trade-off*):** Dengan *Precision* model pada `50,43%` dan *Recall* pada `78,34%`, sekitar satu dari dua akun yang ditandai berpotensi churn mungkin pada akhirnya tetap bertahan; namun biayanya hanya berupa panggilan evaluasi layanan singkat yang sekaligus memperkuat kepuasan pelanggan.

### 5.2 Manfaat Finansial & Efisiensi (*Benefit*)
- **Ilustrasi Perlindungan MRR:** Pada skala 1.000 pelanggan dengan struktur MRR setara portofolio sampel (`rata-rata ~USD 73,06/akun/bulan`, di mana `~50%` berada di segmen berisiko tinggi dengan rata-rata tagihan `~USD 82,68/bulan`), menyelamatkan tambahan `15%` saja dari segmen berisiko tinggi melalui konversi kontrak tahunan (setelah dikurangi diskon retensi `15%`) melindungi pendapatan bersih sekitar **`USD 5.270/bulan`** atau **`> USD 63.000/tahun`**.
- **Penghematan Waktu Kerja Tim Retensi:** Pemrosesan skor batch 100 pelanggan selesai dalam **`89,37 ms`** dan pengurutan antrean dilakukan seketika di database, menggantikan proses rekapitulasi manual lembar sebar yang sebelumnya memakan waktu berjam-jam setiap awal pekan.
- **Mitigasi Risiko Tata Kelola:** Pembatasan RBAC ketat dan pencatatan `audit_logs` menurunkan risiko penyalahgunaan data pelanggan serta mempermudah audit kepatuhan internal tanpa pekerjaan rekonsiliasi manual.
