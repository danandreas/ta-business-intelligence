# Nusa Market — Business Intelligence

Dashboard BI untuk analisis kinerja penjualan dan retensi pelanggan
(Brazilian E-Commerce Public Dataset by Olist).

Panduan lengkap lokal + deploy: `PANDUAN_MENJALANKAN_DAN_DEPLOY.md`
(berkas lokal, tidak di-commit).

## Quick Start

```bash
cd "TA-BI"
source .venv/bin/activate

# 1. Bangun warehouse + mart (sekali; ulangi setelah data berubah)
python -I etl/etl_pipeline.py
python -I etl/build_marts.py
python -I etl/make_deploy_db.py   # database ringkas untuk dashboard/deploy

# 2. Jalankan dashboard
streamlit run app/streamlit_app.py
```

Buka `http://localhost:8501`.

Akun demo lokal (lihat `.streamlit/secrets.toml`):

- Username: `admin`
- Password: `andreas-salvina-annisa`

Ganti kredensial sebelum membagikan aplikasi. Jangan commit
`.streamlit/secrets.toml`.

## Struktur

```
app/            Streamlit: login, filter, 4 halaman
analysis/       Script grafik Tahap 4
etl/            Pipeline ETL + pembentuk mart
data/           warehouse.db, mart CSV, target, laporan validasi
docs/           Dokumen Tahap 1–6 + 13 gambar analisis (lokal, tidak di-commit)
datasets/       Sumber CSV Olist
```

Catatan repo: `datasets/` dan `data/warehouse.db` tidak disertakan (terlalu besar dan
tidak diperlukan saat runtime). Dashboard memakai `data/warehouse_deploy.db` yang
ikut di-commit. Untuk menjalankan ulang ETL, unduh dataset dari
<https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce> ke `datasets/`.
Kredensial login tidak di-commit; salin `.streamlit/secrets.toml.example` menjadi
`.streamlit/secrets.toml`.

## Halaman Dashboard

1. **Ringkasan Eksekutif** — KPI, perbandingan periode, tren, target, peringatan dini
2. **Penjualan** — tren, kategori, wilayah, bauran wilayah×kategori, produk terlaris
3. **Pelanggan** — RFM, kohort retensi, pelanggan baru vs berulang
4. **Operasional** — keterlambatan–ulasan, seller, pembayaran/cicilan, SLA wilayah

Filter global: periode, wilayah, kategori. Default periode 2018; geser slider
untuk 2017–2018.

## Screenshot (manual)

Screenshot dashboard **diambil manual oleh pengguna**. Folder `docs/` bersifat
lokal (tidak di-commit). Simpan di `docs/screenshots/` dengan nama:

- `01_login.png`
- `02_ringkasan_eksekutif.png`
- `03_penjualan.png`
- `04_pelanggan.png`
- `05_operasional.png`

Gunakan full-page screenshot (Chrome DevTools → Capture full size screenshot)
pada lebar ≥1440 px. Detail ada di `docs/05_dashboard_dan_rekomendasi.md`.
