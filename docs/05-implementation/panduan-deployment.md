# Panduan Deployment (Localhost, Docker & CI)

Dokumen ini menjelaskan opsi *deployment* **RetainOps** di lingkungan lokal, kontainer Docker/Docker Compose, serta otomasi integrasi berkelanjutan (*Continuous Integration*).

---

## 1. Deployment Menggunakan Docker Compose (Direkomendasikan)

Berkas `docker-compose.yml` di root repositori telah mengonfigurasi volume persisten `retainops_data` yang terpasang pada `/srv/backend/data` untuk menjaga berkas `retainops.db`.

```bash
# Bangun image dan jalankan kontainer di latar belakang
docker compose up --build -d

# Periksa status dan log startup
docker compose ps
docker compose logs -f retainops

# Hentikan layanan tanpa menghapus volume database
docker compose down
```

> **Penting:** Sebelum menjalankan di server staging/produksi, ganti nilai `SECRET_KEY` pada `docker-compose.yml` atau suntikkan melalui berkas `.env` terpisah.

---

## 2. Deployment Menggunakan Dockerfile Mandiri

```bash
docker build -t retainops:2.0.0 .
docker run -d --name retainops-app \
  -p 8000:8000 \
  -e SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')" \
  -v retainops_data:/srv/backend/data \
  retainops:2.0.0
```

Verifikasi kesehatan kontainer:
```bash
curl http://127.0.0.1:8000/api/health
```

---

## 3. Reverse Proxy (Contoh Nginx untuk Produksi)

Untuk mengaktifkan HTTPS/TLS di depan Uvicorn, gunakan blok proxy berikut:

```nginx
server {
    listen 443 ssl;
    server_name retainops.example.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

---

## 4. Pipeline Continuous Integration (GitHub Actions)

Berkas `.github/workflows/ci.yml` otomatis berjalan pada setiap *push* ke branch `main` dan setiap *pull request*:
1. Menyiapkan lingkungan Python `3.12` dengan cache `pip`.
2. Memasang dependensi dari `backend/requirements.txt`.
3. Menjalankan seluruh 27 pengujian otomatis (`python -m pytest -q`) di direktori `backend/`.

Penggabungan (*merge*) kode baru disarankan hanya dilakukan apabila seluruh status CI berwarna hijau.
