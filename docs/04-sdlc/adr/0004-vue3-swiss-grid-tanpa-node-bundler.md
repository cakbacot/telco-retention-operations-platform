# ADR-0004: Antarmuka Vue 3 Swiss Grid Mandiri Tanpa Langkah Build Node.js atau CDN Eksternal

- **Status:** Diterima (*Accepted*)
- **Tanggal Keputusan:** Sprint 4 (Rilis v2.0.0)
- **Kebutuhan Terkait:** `NFR-04`, `NFR-05`, `NFR-08`
- **Komponen Kode:** `frontend/index.html`, `frontend/style.css`, `frontend/app.js`, `frontend/vendor/vue.global.prod.js`, `backend/app/main.py`

---

## 1. Konteks Masalah

RetainOps menyediakan enam modul antarmuka kerja yang saling terhubung secara reaktif:
1. `01 Ringkasan` (KPI, strip proporsi eksposur MRR, tabel siklus kasus, dan metrik validasi model)
2. `02 Antrean Pelanggan` (pencarian, filter risiko & kontrak, tambah pelanggan, buka/lihat kasus, ekspor CSV)
3. `03 Kasus Retensi` (tampilan *master-detail*, form transisi status *state machine*, dan linimasa riwayat interaksi)
4. `04 Simulasi Skor` (formulir 19 atribut dengan *preset* skenario dan visualisasi skor + 3 faktor kontribusi)
5. `05 Batch CSV` (unggah berkas/tempel CSV, pratinjau, opsi simpan direktori khusus `lead`/`admin`, tabel peringkat)
6. `06 Audit & Akun` (daftar log audit serta manajemen akun staf khusus `admin`)

Dalam memilih arsitektur frontend dan bahasa desain visual, terdapat tiga masalah praktis yang harus dipecahkan:
1. **Gesekan Toolchain Build (`Node.js` / `npm` / `Vite`):** Mewajibkan instalasi Node.js dan proses `npm install && npm run build` hanya untuk menjalankan aplikasi Python lokal sering menyebabkan kegagalan versi Node, pembengkakan `node_modules`, dan memperumit multi-stage `Dockerfile`.
2. **Kerapuhan Ketergantungan CDN Eksternal (`RSK-09`):** Memuat Vue atau pustaka CSS/font dari internet (`unpkg`, `jsdelivr`, Google Fonts) membuat aplikasi gagal tampil saat dijalankan di lingkungan tanpa koneksi internet atau jaringan kantor ber-firewall ketat.
3. **Keterbacaan Data Operasional B2B (`NFR-05`):** Tim retensi bekerja membaca ratusan angka probabilitas, nilai tagihan USD, kode pelanggan, dan status kasus setiap hari. Tampilan penuh gradien dekoratif, sudut membulat berlebihan, atau font angka non-tabular melelahkan mata dan menyulitkan perbandingan angka vertikal.

---

## 2. Opsi yang Dipertimbangkan

1. **Opsi A — Proyek SPA Terpisah dengan Vite + Vue 3 + Tailwind CSS:** Pengalaman *developer tooling* kaya, tetapi mewajibkan toolchain Node.js/npm saat pengembangan maupun proses build kontainer.
2. **Opsi B — Vanilla JavaScript DOM Manipulation Murni:** Bebas Node.js, tetapi kode sinkronisasi state untuk 6 tab, filter tabel, visibilitas tombol RBAC, dan panel *master-detail* kasus retensi menjadi bertele-tele dan rawan bug sinkronisasi DOM.
3. **Opsi C — Runtime Lokal Vue.js 3 (`vue.global.prod.js`) + CSS Murni Berjangkar Swiss Typographic Grid yang Disajikan Langsung oleh FastAPI:** Menggabungkan reaktivitas deklaratif Vue 3 Composition API dengan nol langkah build Node.js, nol panggilan jaringan eksternal, serta sistem desain CSS terstruktur yang ringkas dan dapat diaudit penuh.

---

## 3. Keputusan

Kami memilih **Opsi C** dengan dua pilar keputusan teknis dan visual:

### A. Arsitektur Pengiriman Frontend Mandiri (*Zero-Build, Offline-Ready*)
- Menyimpan bundel resmi produksi Vue.js 3 secara lokal di `frontend/vendor/vue.global.prod.js`.
- Menulis logika state klien menggunakan **Vue 3 Composition API** (`createApp`, `ref`, `reactive`, `computed`, `onMounted`) dalam satu berkas modular `frontend/app.js` dan struktur markup semantik berbahasa Indonesia di `frontend/index.html`.
- Menyajikan halaman utama melalui `GET /` (`FileResponse`) dan seluruh aset melalui `application.mount("/static", StaticFiles(directory=FRONTEND_DIR))` di `backend/app/main.py` pada port yang sama (`8000`), sehingga tidak memerlukan server web kedua saat pengembangan lokal.

### B. Sistem Desain Visual: Swiss (International Typographic Style)
Seluruh aturan tata letak dan token visual didefinisikan secara eksplisit di `frontend/style.css`:
- **Palet Permukaan & Tinta Kontras Tinggi:** Kanvas netral `#F7F7F8` (`--canvas`), permukaan panel putih murni `#FFFFFF` (`--surface`), tinta utama `#111315` (`--ink`), garis pemisah struktur `1px solid #DCDFE4` (`--rule`) dan `#111315` (`--rule-strong`).
- **Aksen Tunggal Fungsional:** **International Orange `#FF4F00`** (`--accent`) dipasangkan dengan teks hitam `#111315` pada tombol aksi utama (`.btn-primary`), menghasilkan rasio kontras **~5,6:1** yang melampaui standar aksesibilitas **WCAG AA** (`NFR-05`).
- **Disiplin Geometri & Tipografi:** Sudut tajam konsisten (`border-radius: 0`), tanpa bayangan jatuh dekoratif, tanpa gradien, tanpa ikon emoji/unicode, satu keluarga font sans-serif sistem (`"Helvetica Neue", Helvetica, Arial, sans-serif`), serta `font-variant-numeric: tabular-nums` (`.num`) pada setiap angka KPI, tagihan USD, probabilitas churn, nomor kasus, dan cap waktu agar sejajar presisi dalam kolom tabel.
- **Aksesibilitas & Responsivitas:** Indikator fokus keyboard jelas (`outline: 2px solid #FF4F00` pada `:focus-visible`), atribut `role="alert"` / `role="status"` pada pita notifikasi, serta *media queries* adaptif pada `<= 1024px` (termasuk `flex-wrap: wrap` pada `.nav-tabs`) dan `<= 600px`.

---

## 4. Konsekuensi

### Konsekuensi Positif
- **Pengalaman *Clone-and-Run* Satu Perintah:** Pengembang, penguji QA, maupun peninjau cukup memiliki Python `3.10+` (atau Docker) untuk menjalankan seluruh stack full-stack RetainOps tanpa pernah menginstal Node.js/npm.
- **Berfungsi Penuh Secara Luring (*100% Offline-Capable*):** Seluruh skrip, stylesheet, dan font tersedia secara lokal; aplikasi tetap berfungsi sempurna di jaringan intranet tertutup.
- **Kejelasan Hierarki Informasi Operasional:** Strip proporsi eksposur MRR 1px (`.exposure-bar`), grid KPI bergaris rambut (`.kpi-grid`), dan lencana semantik risiko (`.badge-high`, `.badge-mid`, `.badge-low`) memungkinkan supervisor retensi menangkap prioritas intervensi dalam hitungan detik.
- **Pengujian Ketersediaan Aset Mudah:** Endpoint `/`, `/static/app.js`, dan `/static/style.css` dapat langsung diverifikasi oleh `TestClient` di dalam `backend/tests/test_api.py` (`test_health_and_static_ui`).

### Trade-off & Batasan
- **Tanpa Pemecahan Komponen `.vue` (*Single-File Components*) atau TypeScript:** Karena tidak memakai compiler/bundler Vite, template HTML berada di `frontend/index.html` dan state berada di `frontend/app.js`. Untuk cakupan 6 modul terfokus (~760 baris HTML dan ~580 baris JS), struktur ini sangat bersih dan mudah ditelusuri; namun apabila aplikasi berkembang hingga puluhan halaman independen dengan tim frontend besar, migrasi ke bundler berbasis komponen SFC akan dipertimbangkan.
