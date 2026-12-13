# ADR-0003: Autentikasi Bearer Token HMAC-SHA256 & Hash Password PBKDF2 Berbasis Pustaka Standar

- **Status:** Diterima (*Accepted*)
- **Tanggal Keputusan:** Sprint 2 (Rilis v2.0.0)
- **Kebutuhan Terkait:** `FR-01`, `FR-02`, `FR-14`, `NFR-02`, `NFR-04`
- **Komponen Kode:** `backend/app/security.py`, `backend/app/main.py`, `backend/app/config.py`

---

## 1. Konteks Masalah

RetainOps menerapkan kontrol akses berbasis peran (**RBAC**) untuk tiga kelompok pengguna operasional (`agent`, `lead`, `admin`) guna melindungi data tagihan pelanggan, perubahan status kasus retensi, log audit, dan pengelolaan akun staf. Untuk itu diperlukan dua mekanisme keamanan inti:
1. **Penyimpanan Kredensial Password yang Tahan Brute-Force:** Password pengguna tidak boleh disimpan dalam teks terang maupun hash cepat tanpa biaya komputasi.
2. **Manajemen Sesi API untuk SPA Vue 3:** Klien browser perlu menyertakan identitas pengguna pada header HTTP `Authorization: Bearer <token>` di setiap pemanggilan REST API, dengan masa kedaluwarsa terukur dan pencabutan akses seketika apabila akun dinonaktifkan oleh administrator.

Pada ekosistem Python, kombinasi populer seperti `passlib[bcrypt]` + `python-jose[cryptography]` sering mengalami kendala kompatibilitas lintas platform: `passlib` tidak lagi dipelihara aktif dan memicu galat dengan `bcrypt >= 4.1`, sementara kompilasi ekstensi C `cryptography` terkadang gagal di lingkungan Windows lokal tanpa *build tools*.

---

## 2. Opsi yang Dipertimbangkan

1. **Opsi A — Pustaka Pihak Ketiga (`passlib[bcrypt]` + `PyJWT` / `python-jose`):** Standar luas, tetapi menambah titik rapuh kompatibilitas paket biner di mesin Windows/Linux yang berbeda untuk fitur tanda tangan simetris yang sebenarnya sederhana.
2. **Opsi B — Sesi Berbasis Cookie Server-Side di Tabel SQLite:** Memudahkan pencabutan sesi per perangkat, tetapi memperumit pemanggilan REST API lintas klien CLI (`curl` / PowerShell `Invoke-RestMethod`) dan memerlukan pengelolaan proteksi CSRF tambahan.
3. **Opsi C — Kriptografi Pustaka Standar Python (`hashlib.pbkdf2_hmac` + Token Sesi `HMAC-SHA256` + Verifikasi Status Aktif Pengguna):** Menggunakan algoritma yang direkomendasikan NIST/OWASP langsung dari pustaka standar Python (`hashlib`, `hmac`, `secrets`, `base64`, `time`) tanpa satu pun dependensi kriptografi pihak ketiga, dipadukan dengan pengecekan `is_active` pengguna di database pada dependency `get_current_user`.

---

## 3. Keputusan

Kami memilih **Opsi C** dan mengimplementasikannya secara terpusat di `backend/app/security.py` serta penjaga dependensi FastAPI di `backend/app/main.py`:

### A. Hash Password (`PBKDF2-HMAC-SHA256`)
- Menggunakan `hashlib.pbkdf2_hmac("sha256", ...)` dengan **200.000 iterasi** (`PBKDF2_ITERATIONS = 200_000`) dan salt kriptografis acak **16-byte** (`secrets.token_hex(16)`).
- Format penyimpanan mandiri di kolom `users.password_hash`:
  `pbkdf2_sha256$200000$<salt_hex>$<derived_key_hex>`
- Menyimpan jumlah iterasi di dalam string hash memungkinkan peningkatan jumlah iterasi di masa depan tanpa merusak verifikasi hash akun lama.
- Perbandingan digest dilakukan menggunakan `hmac.compare_digest()` untuk mencegah serangan pewaktuan (*timing side-channel attack*).

### B. Bearer Token Bertanda Tangan (`HMAC-SHA256`)
- Payload token berisi klaim ringkas dalam format JSON:
  - `sub`: ID integer pengguna (`users.id`)
  - `usr`: `username`
  - `role`: peran pengguna (`admin`, `lead`, atau `agent`)
  - `exp`: waktu kedaluwarsa Unix epoch (`int(time.time()) + ttl_hours * 3600`, dikontrol oleh `TOKEN_TTL_HOURS`, default `12` jam).
- Payload dikodekan dengan `base64.urlsafe_b64encode` tanpa padding `=`, kemudian ditandatangani dengan `hmac.new(secret_key, body, hashlib.sha256)` menghasilkan format token `<body_b64>.<sig_b64>`.
- Verifikasi token (`decode_access_token`) memeriksa keutuhan tanda tangan melalui `hmac.compare_digest()` serta menolak token apabila `exp < time.time()`.

### C. Hibrida Verifikasi Status Aktif & Penjaga RBAC (`get_current_user` & `require_roles`)
- Meskipun token bersifat *self-contained* (tidak memerlukan tabel sesi khusus di DB), fungsi `get_current_user()` pada `backend/app/main.py` memvalidasi `payload["sub"]` terhadap tabel `users`. Apabila akun tidak ditemukan atau `is_active == 0`, permintaan langsung ditolak dengan HTTP `401 Unauthorized` (dan upaya login ulang ditolak HTTP `403 Forbidden` disertai pencatatan `AUTH_BLOCKED_INACTIVE`).
- Otorisasi endpoint ditegakkan secara deklaratif melalui *dependency factory* `require_roles(*roles)` yang mengembalikan HTTP `403 Forbidden` apabila peran pengguna tidak termasuk dalam daftar peran yang diizinkan.

---

## 4. Konsekuensi

### Konsekuensi Positif
- **Portabilitas 100% Lintas OS:** Berjalan identik di Windows PowerShell, macOS, Linux, dan kontainer `python:3.12-slim` tanpa risiko kegagalan instalasi wheel biner kriptografi.
- **Pencabutan Akses Seketika (*Immediate Revocation*):** Berbeda dengan JWT *stateless* murni yang tetap hidup sampai `exp` habis walau staf sudah dinonaktifkan, pengecekan `row["is_active"]` ke SQLite (< 1 ms) memastikan administrator yang menonaktifkan akun melalui `PATCH /api/users/{id}/status` langsung memutus akses token akun tersebut saat itu juga.
- **Mudah Diuji & Diintegrasikan via CLI:** Klien SPA (`localStorage`), suite pengujian `pytest` (`auth_headers`), `curl`, maupun PowerShell `Invoke-RestMethod` menggunakan mekanisme header standar `Authorization: Bearer <token>` yang seragam.

### Trade-off & Batasan
- **Kunci Simetris Tunggal:** Karena menggunakan `HMAC-SHA256` simetris, layanan yang menerbitkan dan memverifikasi token berbagi `SECRET_KEY` yang sama. Ini ideal untuk arsitektur monolit modular RetainOps, namun apabila sistem kelak dipecah menjadi banyak *microservices* independen, skema tanda tangan asimetris (`RS256` / `EdDSA`) akan lebih sesuai.
- **Ketergantungan Kerahasiaan `SECRET_KEY` (`RSK-04`):** Keamanan seluruh sesi bergantung pada entropi `SECRET_KEY`. Oleh karena itu, nilai default kode hanya diperuntukkan bagi pengembangan lokal dan wajib diganti dengan string acak minimal 32-byte hex saat deployment produksi.
