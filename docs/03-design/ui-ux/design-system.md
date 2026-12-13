# Design System — RetainOps (Swiss Typographic Grid)

Dokumen ini menetapkan aturan visual, token CSS, kontras aksesibilitas, dan komponen antarmuka RetainOps yang diimplementasikan secara persis pada `frontend/style.css`.

---

## 1. Arah Estetika & Pembeda Utama

- **Gaya Acuan:** *Swiss Typographic Style* (International Typographic Style).
- **Alasan Pemilihan:** Aplikasi analitik operasional membutuhkan keterbacaan angka dan tabel yang presisi tanpa gangguan dekoratif. Desain ini secara sadar menghindari gradien warna klise, efek kaca buram (*glassmorphism*), bayangan tebal, dan ikon emoji.
- **Ciri Pembeda (*Differentiator*):**
  1. **Indeks Folio Swiss (`00`–`06`)** untuk menandai setiap modul kerja dan bagian halaman secara konsisten.
  2. **Angka Tabular Berukuran Besar (`font-variant-numeric: tabular-nums`)** pada sel KPI dan skor probabilitas sehingga kolom persentase dan nilai USD sejajar vertikal.
  3. **MRR Risk-Exposure Strip** — bilah proporsional berbingkai garis `1px` tegas (`#111315`) yang memecah total eksposur pendapatan bulanan ke tiga segmen risiko (Tinggi `#FF4F00`, Sedang `#111315`, Rendah `#D5D9E0`).

---

## 2. Token Warna & Kontras (WCAG AA)

| Token CSS | Nilai Hex | Fungsi | Catatan Kontras |
| :--- | :--- | :--- | :--- |
| `--surface` | `#FFFFFF` | Latar panel, kartu data, input | Kontras dengan `--ink` (`#111315`): **18,8:1** (AAA) |
| `--canvas` | `#F7F7F8` | Latar halaman & header tabel | Pemisahan bidang halus tanpa bayangan |
| `--rule` | `#DCDFE4` | Garis grid struktur `1px` | Pembatas baris tabel & kolom KPI |
| `--rule-strong` | `#111315` | Garis batas utama & tombol sekunder | Penegas hierarki judul halaman & header tabel |
| `--ink` | `#111315` | Teks utama & tombol utama | Tegas dan netral |
| `--ink-secondary` | `#4A505C` | Deskripsi subjudul & label form | Kontras pada `#FFFFFF`: **8,1:1** (AAA) |
| `--accent` | `#FF4F00` | *International Orange* — CTA utama, indikator tab aktif, risiko tinggi | Dipasangkan dengan teks `#111315` (**5,6:1**, lulus WCAG AA di semua ukuran teks) |
| `--high-ink` / `--high-bg` | `#A81818` / `#FDF2F2` | Badge risiko Tinggi & status `Churned` / galat | Kontras **6,6:1** (AA+) |
| `--mid-ink` / `--mid-bg` | `#854900` / `#FEF8F0` | Badge risiko Sedang & status `Contacted` / `Offer Sent` | Kontras **6,3:1** (AA+) |
| `--low-ink` / `--low-bg` | `#0B6938` / `#F1FAF5` | Badge risiko Rendah & status `Retained` / sukses | Kontras **6,4:1** (AA+) |

---

## 3. Tipografi & Skala Spasi

- **Keluarga Font Tunggal:** `"Helvetica Neue", Helvetica, Arial, sans-serif` (termasuk elemen `<code>` diberi gaya sans tebal agar konsisten satu keluarga).
- **Skala Tipografi:**
  - Judul Login: `36px` / bold / `line-height: 1.12`
  - Angka Skor Simulasi: `52px` / bold / `tabular-nums`
  - Angka KPI Dashboard: `38px` / bold / `tabular-nums`
  - Judul Halaman: `26px` / bold / `letter-spacing: -0.02em`
  - Judul Seksi / Panel: `13px`–`20px` / bold
  - Teks Tubuh & Tabel: `13px`–`14px` / regular
  - Label Folio & Header Tabel: `11px` / bold / uppercase / `letter-spacing: 0.07em–0.1em`
- **Skala Spasi (kelipatan 4/8 px):** `--sp-1: 4px`, `--sp-2: 8px`, `--sp-3: 12px`, `--sp-4: 16px`, `--sp-5: 24px`, `--sp-6: 32px`, `--sp-7: 48px`.
- **Geometri Sudut:** `border-radius: 0` di seluruh panel, input, tabel, badge, dan tombol untuk mempertahankan ketegasan grid Swiss.

---

## 4. State Komponen & Aksesibilitas

- **Focus Keyboard:** Semua elemen interaktif (`button`, `input`, `select`, `textarea`, `a`) memiliki `:focus-visible { outline: 2px solid #FF4F00; outline-offset: -1px; }`.
- **State Lengkap:**
  - *Loading / Busy:* Tombol aksi dinonaktifkan (`:disabled`) dengan teks status (`Memverifikasi...`, `Menghitung...`).
  - *Empty State:* Blok `.empty-state` berbingkai garis putus-putus ketika filter tabel tidak menemukan data atau belum ada kasus terpilih.
  - *Error & Success:* Banner berbingkai kiri `4px` dengan peran ARIA `role="alert"` dan `role="status"` serta tombol `Tutup`.
- **Responsif:**
  - Desktop (`> 1024px`): Grid 4 kolom KPI, tampilan split *master-detail* `1.25fr : 1fr`.
  - Tablet (`<= 1024px`): Grid KPI menjadi 2 kolom, *master-detail* menumpuk vertikal, dan tab navigasi membungkus rapi (`flex-wrap: wrap`) tanpa *horizontal scrollbar*.
  - Mobile (`<= 600px`): Seluruh grid KPI dan legenda MRR menjadi 1 kolom dengan tabel dapat digulir horizontal (`.table-wrap`).
