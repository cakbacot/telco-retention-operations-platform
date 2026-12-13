# Wireframe & Alur Pengguna (User Flow)

Dokumen ini menyajikan rancangan tata letak (*wireframe*) serta alur perjalanan pengguna lintas layar di **RetainOps**, disertai bukti tampilan hasil implementasi aktual.

---

## 1. Alur Pengguna Utama (User Flow)

```mermaid
flowchart LR
    L["00 Layar Login"] --> D["01 Ringkasan KPI & MRR"]
    D --> Q["02 Antrean Pelanggan"]
    Q -- "Klik Buka / Lihat Kasus" --> C["03 Kasus Retensi"]
    D -- "Uji Skenario What-If" --> S["04 Simulasi Skor"]
    D -- "Unggah Data Massal" --> B["05 Batch CSV"]
    D -- "Khusus Lead / Admin" --> A["06 Audit & Akun"]
```

---

## 2. Wireframe Struktural & Bukti Implementasi

### 2.1 Layar `00` — Autentikasi Sesi (Split Grid)
```text
+-----------------------------------+-----------------------------------+
| [■] RETAINOPS   DIVISI RETENSI    | 00 / AUTENTIKASI SESI             |
|                                   | Masuk ke Ruang Kerja              |
| Prioritas Intervensi Retensi      | [ Username                    ]   |
| Berbasis Risiko Churn.            | [ Password                    ]   |
| Deskripsi singkat operasional...  | [           Masuk             ]   |
|                                   | --------------------------------- |
| --------------------------------- | ISI CEPAT AKUN DEMO               |
| ROC-AUC   | RECALL   | RBAC       | [ agent — Retention Specialist ]  |
| 0.8418    | 78.3%    | 3 Peran    | [ lead  — Retention Team Lead  ]  |
|                                   | [ admin — System Administrator ]  |
+-----------------------------------+-----------------------------------+
```
![Screenshot Login RetainOps](../../assets/01-login.png)

### 2.2 Layar `01` — Ringkasan Eksekutif & Operasional
```text
+-----------------------------------------------------------------------+
| [■] RETAINOPS | 01 Ringkasan | 02 Antrean | 03 Kasus | ... | User [X] |
+-----------------------------------------------------------------------+
| [Total: 30] | [Risiko Tinggi: 15] | [MRR Tinggi: $1240] | [Ret: 66.7%]|
+-----------------------------------------------------------------------+
| DISTRIBUSI EKSPOSUR MRR: [========TINGGI========|==SED==|===REND===]  |
+-----------------------------------+-----------------------------------+
| DISTRIBUSI SIKLUS KASUS RETENSI   | SPESIFIKASI & VALIDASI MODEL .PTH |
| Open / Contacted / Offer / ...    | ROC-AUC / Recall / Precision / F1 |
+-----------------------------------+-----------------------------------+
```
![Screenshot Dashboard RetainOps](../../assets/02-dashboard.png)

### 2.3 Layar `02` — Antrean Prioritas Pelanggan
Dilengkapi kolom pencarian kode/nama, filter segmen risiko & kontrak, tombol `Ekspor Antrean CSV`, panel `+ Tambah / Perbarui Pelanggan` (khusus `lead`/`admin`), serta tabel terurut skor churn menurun.

![Screenshot Antrean Pelanggan](../../assets/03-customer-queue.png)

### 2.4 Layar `03` — Manajemen Kasus Retensi (*Master-Detail*)
Panel kiri menampilkan daftar kasus terfilter (status & prioritas); panel kanan menampilkan ringkasan pelanggan, rekomendasi penawaran sistem, formulir transisi status tervalidasi, dan kronologi `case_notes`.

![Screenshot Kasus Retensi](../../assets/04-retention-cases.png)

### 2.5 Layar `04` — Simulasi Skor Tunggal & `06` — Audit & Akun
- **Simulasi Skor (`04`):** Formulir 19 fitur dalam 3 kelompok (*Akun & Tagihan*, *Layanan*, *Demografi*) dengan tombol contoh data dan panel hasil skor, rekomendasi, serta 3 faktor kontribusi terbesar.
  ![Screenshot Simulasi Skor](../../assets/05-single-simulator.png)
- **Audit & Akun (`06`):** Tabel manajemen staf (khusus `admin`) dan tabel jejak audit kronologis (`lead` & `admin`).
  ![Screenshot Audit & Akun](../../assets/06-audit-admin.png)
