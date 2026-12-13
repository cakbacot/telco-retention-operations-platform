# UML State Diagram — Siklus Hidup Kasus Retensi

Dokumen ini mendefinisikan spesifikasi mesin status terbatas (*Finite State Machine*) untuk entitas **`retention_cases`** sebagaimana diimplementasikan secara ketat pada `ALLOWED_TRANSITIONS`, `TERMINAL_STATUSES`, dan `validate_case_transition()` di dalam `backend/app/services.py`, serta disinkronkan pada antarmuka `allowedNextStatuses()` di `frontend/app.js`.

Keterkaitan kebutuhan sistem:
- **Kebutuhan Fungsional**: `FR-10` (Pembukaan kasus & pencegahan duplikasi aktif), `FR-11` (Aturan *state machine* & pencatatan `case_notes`), `FR-12` (Pembukaan kembali kasus terminal khusus `lead`/`admin`)
- **Kebutuhan Non-Fungsional**: `NFR-03` (Constraint `CHECK` SQLite), `NFR-06` (Penanganan konflik status bisnis HTTP `409 Conflict`)

---

## 1. Diagram Mesin Status Resmi (`retention_cases`)

```mermaid
stateDiagram-v2
    direction LR

    state "Open" as Open
    state "Contacted" as Contacted
    state "Offer Sent" as OfferSent
    state "Retained" as Retained
    state "Churned" as Churned

    [*] --> Open : "POST /api/cases (Kasus Baru)"

    Open --> Contacted : "Pelanggan berhasil dihubungi"
    Open --> Churned : "Pelanggan sudah berhenti sebelum negosiasi"

    Contacted --> OfferSent : "Kirim paket diskon / kontrak retensi"
    Contacted --> Retained : "Sepakat bertahan saat kontak pertama"
    Contacted --> Churned : "Menolak penawaran & berhenti"

    OfferSent --> Retained : "Menyetujui penawaran retensi"
    OfferSent --> Churned : "Menolak penawaran akhir"
    OfferSent --> Contacted : "Negosiasi ulang paket penawaran"

    Retained --> Open : "Reopen khusus Lead / Admin"
    Churned --> Open : "Reopen khusus Lead / Admin"

    Retained --> [*]
    Churned --> [*]
```

---

## 2. Definisi Setiap Status & Efek Data

| Status | Kategori | Nilai `closed_at` | Makna Bisnis & Kondisi Masukan |
| :--- | :--- | :--- | :--- |
| **`Open`** | Aktif (Awal) | `NULL` | Tiket intervensi retensi baru saja dibuat (`POST /api/cases`) atau baru dibuka kembali (*reopened*) oleh supervisor. Menunggu kontak pertama dari petugas retensi. |
| **`Contacted`** | Aktif | `NULL` | Petugas telah terhubung dengan pelanggan melalui telepon/pesan dan mengidentifikasi akar keluhan (tarif, gangguan jaringan, atau metode pembayaran). |
| **`Offer Sent`** | Aktif | `NULL` | Paket penawaran retensi terukur (misalnya diskon 15% kontrak 1 tahun atau bundel *Tech Support* gratis 3 bulan) telah disampaikan dan menunggu konfirmasi pelanggan. |
| **`Retained`** | Terminal (Positif) | Timestamp UTC (`utc_now()`) | Pelanggan sepakat mempertahankan langganan atau bermigrasi ke kontrak baru. Dihitung sebagai pembilang pada KPI `retention_success_rate`. |
| **`Churned`** | Terminal (Negatif) | Timestamp UTC (`utc_now()`) | Pelanggan tetap memutuskan berhenti berlangganan. Dihitung sebagai bagian penyebut kasus selesai (`retained + churned`) pada KPI dashboard. |

> **Aturan Keunikan Kasus Aktif (`FR-10`)**: Selama sebuah pelanggan memiliki kasus dalam salah satu dari tiga status aktif (`Open`, `Contacted`, atau `Offer Sent`), panggilan `POST /api/cases` untuk `customer_id` yang sama akan ditolak dengan **HTTP `409 Conflict`**. Pembukaan kasus baru hanya diizinkan apabila pelanggan belum pernah memiliki kasus atau seluruh kasus terdahulunya sudah berada di status terminal (`Retained` atau `Churned`).

---

## 3. Matriks Transisi Status (Sah vs Ditolak `409 Conflict`)

Tabel berikut merangkum hasil evaluasi fungsi `validate_case_transition(current_status, next_status, actor_role)` pada endpoint `PATCH /api/cases/{case_id}`:

| Status Saat Ini (`current_status`) | Menuju `Open` | Menuju `Contacted` | Menuju `Offer Sent` | Menuju `Retained` | Menuju `Churned` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`Open`** | **200 OK** *(No-op / tambah catatan)* | **200 OK** *(Semua peran)* | **409 Conflict** *(Wajib kontak dulu)* | **409 Conflict** *(Dilarang klaim retensi tanpa kontak)* | **200 OK** *(Semua peran)* |
| **`Contacted`** | **409 Conflict** *(Tidak mundur ke Open)* | **200 OK** *(No-op / tambah catatan)* | **200 OK** *(Semua peran)* | **200 OK** *(Semua peran)* | **200 OK** *(Semua peran)* |
| **`Offer Sent`** | **409 Conflict** *(Tidak mundur ke Open)* | **200 OK** *(Negosiasi ulang)* | **200 OK** *(No-op / tambah catatan)* | **200 OK** *(Semua peran)* | **200 OK** *(Semua peran)* |
| **`Retained`** *(Terminal)* | **200 OK** untuk `lead`/`admin`<br>**409 Conflict** untuk `agent` | **409 Conflict** *(Wajib reopen ke Open dulu)* | **409 Conflict** *(Wajib reopen ke Open dulu)* | **200 OK** *(No-op / tambah catatan)* | **409 Conflict** *(Dilarang ubah hasil terminal langsung)* |
| **`Churned`** *(Terminal)* | **200 OK** untuk `lead`/`admin`<br>**409 Conflict** untuk `agent` | **409 Conflict** *(Wajib reopen ke Open dulu)* | **409 Conflict** *(Wajib reopen ke Open dulu)* | **409 Conflict** *(Dilarang ubah hasil terminal langsung)* | **200 OK** *(No-op / tambah catatan)* |

---

## 4. Rasionalitas Aturan Pencegahan Lompatan & Reopen Supervisor

1. **Larangan `Open` &rarr; `Retained` dan `Open` &rarr; `Offer Sent` (`HTTP 409`)**:
   Mencegah distorsi KPI retensi di mana petugas mengklaim pelanggan berhasil dipertahankan (`Retained`) atau menandai penawaran terkirim (`Offer Sent`) tanpa pernah melakukan kontak awal (`Contacted`). Sebaliknya, transisi `Open` &rarr; `Churned` tetap diizinkan karena dalam operasional nyata pelanggan berisiko tinggi terkadang sudah memutus layanan terlebih dahulu sebelum sempat dihubungi tim retensi.
2. **Pembaruan pada Status yang Sama (*Self-Transition*)**:
   Apabila `current_status == next_status`, `validate_case_transition()` mengizinkan pembaruan (`return`) sehingga petugas atau supervisor dapat menambahkan catatan tindak lanjut baru di `case_notes`, mengubah tingkat `priority`, memperbarui teks `recommended_offer`, atau mengalihkan `assigned_to` tanpa harus memajukan status siklus.
3. **Hak Eksklusif Pembukaan Kembali (*Reopen*) oleh `lead` dan `admin` (`FR-12`)**:
   - Diimplementasikan melalui syarat `if current_status in TERMINAL_STATUSES and next_status == "Open" and actor_role in {"admin", "lead"}: return`.
   - Ketika sebuah kasus terminal dibuka kembali ke `Open`, ekspresi `closed_at = now if new_status in TERMINAL_STATUSES else (None if new_status == "Open" else rc["closed_at"])` secara otomatis mereset kolom `closed_at` kembali menjadi `NULL`, mengembalikan kasus ke hitungan `open_cases_count` pada dashboard, serta mencatat perubahan tersebut di `case_notes` (`status_from='Retained'`, `status_to='Open'`) dan `audit_logs` (`action='CASE_UPDATED'`).
   - Apabila pengguna dengan peran `agent` mencoba mengirim `{"status": "Open"}` pada kasus berstatus `Retained` atau `Churned`, sistem menolaknya dengan kode status **HTTP `409 Conflict`** sebagaimana diverifikasi oleh pengujian otomatis `test_retention_case_lifecycle_and_state_rules` di `backend/tests/test_api.py`.
