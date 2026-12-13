# ADR-0001: Inferensi Model PyTorch `.pth` Mandiri Tanpa Dependensi Runtime `scikit-learn`

- **Status:** Diterima (*Accepted*)
- **Tanggal Keputusan:** Sprint 1 (Rilis v2.0.0)
- **Kebutuhan Terkait:** `FR-06`, `FR-07`, `NFR-01`, `NFR-04`, `NFR-07`
- **Komponen Kode:** `backend/train_model.py`, `backend/model/churn_model.pth`, `backend/app/model_service.py`, `Dockerfile`

---

## 1. Konteks Masalah

Pipeline pelatihan model prediksi churn pada `backend/train_model.py` menggunakan `scikit-learn` (`ColumnTransformer`, `StandardScaler`, `OneHotEncoder(drop="first")`) untuk mentransformasi 19 atribut pelanggan telekomunikasi (3 numerik dan 16 kategorikal) menjadi 30 fitur numerik, lalu melatih model `torch.nn.Linear(30, 1)` menggunakan optimizer `L-BFGS` (`C = 1.0`, `class_weight='balanced'`, `SEED = 42`).

Dalam praktik MLOps konvensional, objek prapemrosesan `scikit-learn` sering disimpan secara terpisah menggunakan `pickle` atau `joblib` berdampingan dengan berkas model PyTorch. Namun pendekatan tersebut menimbulkan tiga risiko nyata di lingkungan produksi:
1. **Kerapuhan Kompatibilitas Versi (`pickle` / `joblib`):** Artefak `ColumnTransformer` yang di-serialisasi dengan `pickle` sangat sensitif terhadap perbedaan versi minor `scikit-learn` atau `numpy`, sering memicu kegagalan pemuatan (`AttributeError` / `ModuleNotFoundError`) saat dijalankan di mesin atau kontainer yang berbeda.
2. **Risiko Keamanan Deserialisasi:** Memuat objek `pickle` arbitrer berisiko mengeksekusi kode tidak aman, sedangkan PyTorch 2.2+ menyediakan mode aman `torch.load(..., weights_only=True)` untuk kamus tensor dan tipe primitif Python.
3. **Ukuran Kontainer Produksi Membengkak:** Menyertakan `scikit-learn`, `scipy`, dan `pandas` pada image Docker produksi menambah ratusan megabyte dependensi yang sebenarnya tidak dibutuhkan pada saat inferensi daring.

---

## 2. Opsi yang Dipertimbangkan

1. **Opsi A — Menyimpan dua artefak (`preprocessor.joblib` + `model.pth`) dan memuat `scikit-learn` saat runtime:** Implementasi kode paling singkat, tetapi mewarisi risiko ketidakcocokan versi `pickle`, tidak kompatibel dengan `weights_only=True`, dan memperbesar ukuran image Docker.
2. **Opsi B — Mengekspor seluruh pipeline ke ONNX (`onnxruntime`):** Cepat saat inferensi, tetapi menambah kompleksitas konversi `OneHotEncoder` string pada grafik ONNX dan menyulitkan ekstraksi bobot linear langsung untuk perhitungan penjelasan faktor (`top_factors`).
3. **Opsi C — Membekukan parameter prapemrosesan primitif dan `state_dict` ke dalam satu checkpoint `.pth` tunggal:** Mengekstrak nilai `mean_` dan `scale_` dari `StandardScaler`, daftar `categories_` dari `OneHotEncoder`, nama fitur, hiperparameter, serta metrik evaluasi ke dalam kamus Python murni di `churn_model.pth`, lalu mereplikasi operasi scaling dan *one-hot encoding* secara deterministik di Python/PyTorch saat runtime.

---

## 3. Keputusan

Kami memilih **Opsi C**: mengemas seluruh bobot model, parameter normalisasi, kamus kategori, metadata fitur, dan metrik validasi ke dalam satu berkas mandiri `backend/model/churn_model.pth`, serta mengimplementasikan prapemrosesan inferensi langsung di `ChurnModel.encode()` (`backend/app/model_service.py`) tanpa mengimpor `scikit-learn` maupun `pandas` pada aplikasi runtime.

Struktur kunci checkpoint `churn_model.pth` yang dibekukan oleh `train_model.py`:
- `state_dict`: Bobot (`weight` berukuran `1 x 30`) dan `bias` dari `torch.nn.Linear(30, 1)`.
- `num_cols`: `["tenure", "MonthlyCharges", "TotalCharges"]`.
- `cat_cols`: Daftar terurut 16 atribut kategorikal pelanggan.
- `scaler_mean` & `scaler_scale`: Daftar `float` rata-rata dan simpangan baku pada data latih (`n = 5.634`).
- `categories`: Pemetaan setiap kolom kategorikal ke daftar nilai sah terurut (elemen indeks `0` di-drop sesuai `drop="first"`, elemen `cats[1:]` dikodekan menjadi `1.0` atau `0.0`).
- `feature_names`: Daftar 30 nama fitur pasca-transformasi untuk pelabelan `top_factors`.
- `metrics` & `hyperparameters`: Hasil evaluasi resmi (`Test ROC-AUC 0.8418`, `Recall 0.7834`, `Precision 0.5043`, `Accuracy 0.7381`, `F1 0.6136`) dan konfigurasi pelatihan (`C=1.0`, `class_weight="balanced"`, `optimizer="LBFGS"`, `seed=42`).

Saat aplikasi dimuat, `ChurnModel` membaca berkas tersebut menggunakan `torch.load(path, map_location="cpu", weights_only=True)`. Penjelasan prediksi (`ChurnModel.top_factors`) dihitung secara eksak dari perkalian elemen bobot linear terhadap vektor fitur ternormalisasi (`self.linear.weight[0] * x`), lalu diambil 3 nilai absolut terbesar.

---

## 4. Konsekuensi

### Konsekuensi Positif
- **Keamanan & Stabilitas Artefak:** Pemuatan model menggunakan `weights_only=True` di CPU sehingga aman dari eksekusi objek arbitrer dan kebal terhadap perubahan versi `scikit-learn`.
- **Kontainer Produksi Ramping:** Seperti terlihat pada `Dockerfile`, image produksi hanya perlu memasang `torch` versi CPU bersama `fastapi`, `uvicorn`, dan `pydantic`—tanpa `scikit-learn`, `scipy`, atau `pandas`.
- **Konsistensi Tunggal (*Single Source of Truth*):** Endpoint `GET /api/model-info` membaca `metrics`, `hyperparameters`, dan `feature_count` (`30`) langsung dari artefak `.pth` yang sedang aktif melayani prediksi, mustahil terjadi ketidaksinkronan antara model dan metadata dashboard.
- **Latensi Inferensi Sangat Rendah:** Benchmark lokal menunjukkan prediksi tunggal lengkap dengan tulis SQLite & audit log selesai pada p95 `95,70 ms` (target `NFR-01 < 150 ms`), dan batch 100 pelanggan selesai dalam `89,37 ms` (`~0,89 ms`/pelanggan).
- **Transparansi Faktor Instan:** Kontribusi 3 fitur teratas (`meningkatkan risiko` / `menurunkan risiko`) dihitung langsung dari aljabar linear model tanpa overhead pustaka eksternal seperti SHAP/LIME.

### Trade-off & Batasan
- **Keterikatan dengan Arsitektur Linear/Tabular:** Logika `ChurnModel.encode()` dan perhitungan `top_factors()` dirancang khusus untuk prapemrosesan `StandardScaler` + `OneHotEncoder(drop="first")` dan lapisan `torch.nn.Linear`. Apabila di masa depan arsitektur diganti menjadi jaringan saraf berlapis banyak (*MLP*) atau *gradient boosted trees*, metode `encode()` dan mekanisme atribusi fitur di `model_service.py` harus diperbarui secara selaras dengan `train_model.py`.
- **Validasi Kategori Ketat:** Nilai kategori di luar kamus pelatihan memicu `ValueError` di `ChurnModel.encode()` (dilindungi lebih awal oleh validasi literal Pydantic v2 di `schemas.py` yang mengembalikan HTTP `422`).
