# Indeks Dokumentasi RetainOps

Selamat datang di pusat dokumentasi rekayasa perangkat lunak **RetainOps — Telco Customer Retention & Churn Operations Platform**. Seluruh dokumen di bawah ini disusun selaras dengan implementasi aktual sistem (`FastAPI` + `PyTorch .pth` + `SQLite 3NF` + `Vue.js 3`) dan saling tertelusur melalui ID kebutuhan (`FR-01`..`FR-14`, `NFR-01`..`NFR-08`), User Story (`US-01`..`US-12`), Use Case (`UC-01`..`UC-10`), Kasus Uji (`TC-01`..`TC-38`), serta Laporan Bug (`BUG-01`..`BUG-04`).

---

## Peta Cepat Berdasarkan Peran Recruiter / Reviewer

| Fokus Evaluasi | Dokumen Utama yang Direkomendasikan |
| :--- | :--- |
| **System Analyst** | `01-product/prd.md` &rarr; `02-analysis/kebutuhan-fungsional-nonfungsional.md` &rarr; `02-analysis/business-process.md` &rarr; `02-analysis/dfd.md` &rarr; `03-design/erd.md` &rarr; `03-design/uml-*.md` &rarr; `03-design/api-specification.md` |
| **Software Implementor** | `04-sdlc/adr/` &rarr; `03-design/ui-ux/design-system.md` &rarr; `05-implementation/panduan-instalasi.md` &rarr; `05-implementation/panduan-konfigurasi.md` &rarr; `05-implementation/panduan-deployment.md` &rarr; `05-implementation/data-migration-seed.md` &rarr; `05-implementation/troubleshooting.md` |
| **Quality Assurance (QA)** | `06-qa/test-strategy-dan-plan.md` &rarr; `06-qa/requirements-traceability-matrix.md` &rarr; `06-qa/test-case.md` &rarr; `06-qa/bug-report.md` &rarr; `06-qa/test-execution-report.md` &rarr; `06-qa/uat-checklist.md` |

---

## Daftar Isi Lengkap

### 01. Produk & Konteks Bisnis (`01-product/`)
- [Product Requirements Document (PRD)](01-product/prd.md) — Visi produk, masalah bisnis, ruang lingkup, fitur utama, asumsi, batasan, dan tahapan rilis.
- [Business Requirements Document (BRD) Ringkas](01-product/brd-ringkas.md) — Konteks kerugian MRR telekomunikasi, tujuan bisnis, dan target KPI operasional.
- [Stakeholder & Persona Pengguna](01-product/stakeholder-dan-persona.md) — Profil tiga peran utama (*Retention Specialist*, *Retention Team Lead*, *System Administrator*) dan matriks kebutuhan mereka.

### 02. Analisis Sistem (`02-analysis/`)
- [Kebutuhan Fungsional & Non-Fungsional](02-analysis/kebutuhan-fungsional-nonfungsional.md) — Spesifikasi `FR-01`..`FR-14` dan `NFR-01`..`NFR-08` dengan prioritas *MoSCoW*.
- [User Stories & Acceptance Criteria](02-analysis/user-stories-dan-acceptance-criteria.md) — `US-01`..`US-12` dalam format *Given / When / Then*.
- [Pemodelan Use Case](02-analysis/use-case.md) — Diagram Use Case dan spesifikasi alur normal/alternatif `UC-01`..`UC-10`.
- [Proses Bisnis (As-Is vs To-Be)](02-analysis/business-process.md) — Perbandingan alur kerja reaktif sebelum sistem vs alur kerja proaktif berbasis skor risiko di RetainOps.
- [Data Flow Diagram (DFD)](02-analysis/dfd.md) — Diagram Konteks (Level 0), DFD Level 1, dan DFD Level 2 untuk proses penilaian risiko & kasus retensi.

### 03. Desain Sistem, Database, API & UI/UX (`03-design/`)
- [Entity-Relationship Diagram (ERD) & Kamus Data](03-design/erd.md) — Skema relasional SQLite 3NF (6 tabel: `users`, `customers`, `churn_assessments`, `retention_cases`, `case_notes`, `audit_logs`), analisis normalisasi, dan skema artefak `.pth`.
- [UML Class Diagram](03-design/uml-class-diagram.md) — Struktur kelas domain, layanan model, repositori, dan skema Pydantic sesuai kode `backend/app/`.
- [UML Sequence Diagram](03-design/uml-sequence-diagram.md) — Urutan interaksi untuk login RBAC, prediksi & impor CSV, serta pembaruan status kasus retensi.
- [UML Activity Diagram](03-design/uml-activity-diagram.md) — Aktivitas lintas peran (*swimlane*) mulai dari deteksi risiko hingga penutupan kasus.
- [UML State Diagram](03-design/uml-state-diagram.md) — Mesin status resmi entitas `retention_cases` (`Open`, `Contacted`, `Offer Sent`, `Retained`, `Churned`) beserta aturan otorisasi pembukaan ulang.
- [UML Component & Deployment Diagram](03-design/uml-component-deployment.md) — Pemetaan komponen perangkat lunak serta topologi deployment localhost dan Docker Compose.
- [Spesifikasi REST API](03-design/api-specification.md) — Kontrak seluruh endpoint, header autentikasi, contoh payload JSON/CSV, dan kode status galat (`401`, `403`, `404`, `409`, `422`).
- **Desain UI/UX (`03-design/ui-ux/`):**
  - [Design System (Swiss Grid)](03-design/ui-ux/design-system.md) — Token warna, tipografi sans-serif tunggal + angka tabular, skala spasi, kontras WCAG AA, dan komponen.
  - [Wireframe & User Flow](03-design/ui-ux/wireframe-dan-user-flow.md) — Rancangan tata letak 6 layar dan alur navigasi pengguna.
  - [Sitemap & Navigasi RBAC](03-design/ui-ux/sitemap-dan-navigasi.md) — Hirarki halaman dan visibilitas menu per peran.

### 04. Tata Kelola SDLC & Keputusan Arsitektur (`04-sdlc/`)
- [SDLC & Metodologi Pengembangan](04-sdlc/sdlc-dan-metodologi.md) — Pemilihan pendekatan iteratif *Agile-Scrum* + *CRISP-DM* dan pemetaan fase ke artefak repo.
- [Roadmap & Perencanaan Sprint](04-sdlc/roadmap-dan-sprint.md) — Pembagian *backlog* dalam 4 sprint dan *milestone* rilis.
- [Risk Register](04-sdlc/risk-register.md) — Identifikasi risiko teknis, model ML, operasional, dan keamanan beserta mitigasinya.
- **Architecture Decision Records (`04-sdlc/adr/`):**
  - [ADR-0001: Inferensi PyTorch `.pth` Tanpa Dependensi Runtime `scikit-learn`](04-sdlc/adr/0001-pytorch-pth-tanpa-sklearn-runtime.md)
  - [ADR-0002: Penyimpanan Relasional SQLite 3NF dengan Lapisan Repository](04-sdlc/adr/0002-sqlite-dan-repository-layer.md)
  - [ADR-0003: Autentikasi Bearer Token HMAC-SHA256 & Hash Password PBKDF2](04-sdlc/adr/0003-rbac-hmac-token-stateless.md)
  - [ADR-0004: Antarmuka Vue 3 Swiss Grid Tanpa Langkah Build Node.js](04-sdlc/adr/0004-vue3-swiss-grid-tanpa-node-bundler.md)

### 05. Panduan Implementasi & Operasional (`05-implementation/`)
- [Panduan Instalasi](05-implementation/panduan-instalasi.md)
- [Panduan Konfigurasi Lingkungan](05-implementation/panduan-konfigurasi.md)
- [Panduan Deployment (Localhost, Docker & CI)](05-implementation/panduan-deployment.md)
- [Panduan Pengguna Berdasarkan Peran](05-implementation/panduan-pengguna.md)
- [Migrasi Data, Seeding & Pembaruan Model](05-implementation/data-migration-seed.md)
- [Troubleshooting](05-implementation/troubleshooting.md)

### 06. Quality Assurance & Pengujian (`06-qa/`)
- [Test Strategy & Test Plan](06-qa/test-strategy-dan-plan.md)
- [Daftar Test Case (`TC-01`..`TC-38`)](06-qa/test-case.md)
- [Requirements Traceability Matrix (RTM)](06-qa/requirements-traceability-matrix.md)
- [Bug Report (`BUG-01`..`BUG-04`)](06-qa/bug-report.md)
- [Test Execution Report](06-qa/test-execution-report.md)
- [User Acceptance Testing (UAT) Checklist](06-qa/uat-checklist.md)

### Riwayat Transformasi
- [Changelog Perbaikan Portofolio](CHANGELOG_PERBAIKAN.md) — Rincian transformasi dari purwarupa kalkulator awal menjadi platform operasional RetainOps.
