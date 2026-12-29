# Tahap 3 — ETL dan Kualitas Data

**Proyek:** Analisis Kinerja Penjualan dan Retensi Pelanggan E-Commerce (Nusa Market / Olist)
**Output utama:** `data/warehouse.db`, `data/mart/*.csv`, `data/target_penjualan.csv`
**Status:** Pipeline berjalan; seluruh validasi kunci lulus

---

## 1. Ringkasan

Pipeline ETL mengubah sembilan file CSV Olist menjadi:

1. **Warehouse SQLite** dengan 7 dimensi, 4 fakta, dan 1 tabel target.
2. **14 mart agregat** untuk analisis dan dashboard Streamlit.
3. **Laporan validasi** (`data/validation_report.json`, `data/mart_validation.json`).

Seluruh baris sumber yang relevan berhasil dimuat tanpa kehilangan data:

| Pemeriksaan | Hasil |
|---|---|
| Orphan foreign key | **0** |
| Duplikat primary key dimensi | **0** |
| Duplikat grain fakta | **0** (kecuali `review_id` tunggal — ditangani dengan grain komposit) |
| Pendapatan bulanan = kategori = wilayah = fakta penjualan | **R$13.181.027,13** (identik) |
| Jumlah baris fakta = jumlah baris sumber | item 112.650; pesanan 99.441; pembayaran 103.886; ulasan 99.224 |

---

## 2. Cara Menjalankan

Dari root proyek:

```bash
source .venv/bin/activate
python -I etl/etl_pipeline.py     # extract + transform + load + validasi
python -I etl/build_marts.py      # mart agregat
```

File yang dihasilkan:

```
data/
├── warehouse.db
├── target_penjualan.csv
├── validation_report.json
├── mart_validation.json
└── mart/
    ├── mart_penjualan_bulanan.csv
    ├── mart_kategori_bulanan.csv
    ├── mart_wilayah.csv
    ├── mart_wilayah_kategori.csv
    ├── mart_produk.csv
    ├── mart_rfm.csv
    ├── mart_kohort.csv
    ├── mart_sla_wilayah.csv
    ├── mart_delay_review.csv
    ├── mart_seller.csv
    ├── mart_metode_bayar.csv
    ├── mart_cicilan.csv
    ├── mart_status.csv
    └── mart_ringkasan.csv
```

---

## 3. Extract

| File | Baris | Isi |
|---|---:|---|
| `olist_orders_dataset.csv` | 99.441 | header pesanan, status, 5 tanggal |
| `olist_order_items_dataset.csv` | 112.650 | item, produk, seller, harga, ongkir |
| `olist_order_payments_dataset.csv` | 103.886 | metode, cicilan, nilai bayar |
| `olist_order_reviews_dataset.csv` | 99.224 | skor, komentar, tanggal ulasan |
| `olist_customers_dataset.csv` | 99.441 | `customer_id` per pesanan, `customer_unique_id` |
| `olist_products_dataset.csv` | 32.951 | kategori, berat, dimensi |
| `olist_sellers_dataset.csv` | 3.095 | seller, kota, negara bagian |
| `olist_geolocation_dataset.csv` | 1.000.163 | titik koordinat per kode pos |
| `product_category_name_translation.csv` | 71 | terjemahan kategori |

Seluruh file dibaca dengan pandas; kolom tanggal diparse sebagai datetime, kode pos diperlakukan sebagai string 5 digit agar leading zero tidak hilang.

---

## 4. Transform

### 4.1 Dimensi

| Dimensi | Baris | Aturan kunci |
|---|---:|---|
| `dim_waktu` | 1.096 | date spine 2016-01-01–2018-12-31; atribut tahun, kuartal, bulan, minggu ISO, akhir pekan |
| `dim_pelanggan` | 96.096 | grain `customer_unique_id`; lokasi diambil dari pesanan terakhir; first/last purchase dihitung dari pesanan delivered |
| `dim_produk` | 32.951 | kategori diterjemahkan; 610 kategori null → `Tanpa kategori`; nama kolom `lenght` dinormalisasi |
| `dim_seller` | 3.095 | kode pos 5 digit; region makro |
| `dim_lokasi` | 19.177 | union kode pos pelanggan, seller, dan geolocation; median lat/lng; mode kota/state |
| `dim_pembayaran` | 9 | kombinasi `payment_type` × bucket cicilan yang benar-benar muncul |
| `dim_status` | 8 | delivered/shipped/canceled/unavailable/invoiced/processing/created/approved |

### 4.2 Fakta

| Fakta | Baris | Grain |
|---|---:|---|
| `fact_penjualan` | 112.650 | `order_id` + `order_item_id` |
| `fact_pesanan` | 99.441 | `order_id` |
| `fact_pembayaran` | 103.886 | `order_id` + `payment_sequential` |
| `fact_ulasan` | 99.224 | `review_id` + `order_id` |

Kolom turunan utama:

- `hari_pengiriman`, `selisih_estimasi_hari`, `hari_terlambat`, `is_terlambat`, `is_tepat_waktu` — dihitung dari **tanggal kalender** (dinormalisasi), bukan timestamp.
- `jumlah_item`, `total_bayar`, `jumlah_pembayaran`, `max_cicilan`, `skor_ulasan_rata`, `jumlah_ulasan`, `ada_komentar`, `is_multi_seller` — agregat tingkat pesanan.
- `installment_bucket`: 1x / 2–3x / 4–6x / 7–12x / >12x.
- `region`: N / NE / CO / SE / S.

### 4.3 Target penjualan

Target dibuat dengan rumus **1,05 × rata-rata realisasi 3 bulan sebelumnya**, mulai April 2017:

```
target(m, k) = 1,05 × mean(realisasi(m−3, k), realisasi(m−2, k), realisasi(m−1, k))
```

- Target total dan target per kategori; target kategori dinormalisasi agar jumlahnya sama dengan target total.
- 854 baris (17 bulan × total + kategori yang memiliki target > 0), disimpan di `target_penjualan.csv` dan tabel `target_penjualan`.
- Target 2018 berkisar R$827.000 (Jan) hingga R$1.017.000 (Jun). Realisasi Jun–Agt 2018 berada di 84–89% target — sinyal perlambatan yang layak ditindaklanjuti.

---

## 5. Load

Warehouse SQLite berisi:

| Tabel | Baris |
|---|---:|
| `dim_waktu` | 1.096 |
| `dim_status` | 8 |
| `dim_pelanggan` | 96.096 |
| `dim_produk` | 32.951 |
| `dim_seller` | 3.095 |
| `dim_lokasi` | 19.177 |
| `dim_pembayaran` | 9 |
| `fact_penjualan` | 112.650 |
| `fact_pesanan` | 99.441 |
| `fact_pembayaran` | 103.886 |
| `fact_ulasan` | 99.224 |
| `target_penjualan` | 854 |

Index dibuat pada seluruh foreign key utama (`waktu_key`, `pelanggan_key`, `produk_key`, `seller_key`, `status_key`, `pembayaran_key`) dan pada `fact_pesanan.order_id`, `fact_pembayaran.order_id`, `fact_ulasan.order_id`.

---

## 6. Validasi

### 6.1 Integritas

| Pemeriksaan | Hasil |
|---|---|
| Orphan `fact_penjualan` → pelanggan/produk/seller/waktu | 0 |
| Orphan `fact_pesanan` → pelanggan | 0 |
| Orphan `fact_pembayaran` → dimensi pembayaran | 0 |
| Orphan `fact_ulasan` → pesanan | 0 |
| Duplikat `order_id`, `customer_id`, `product_id`, `seller_id` | 0 |
| Duplikat grain (`order_id`,`order_item_id`) | 0 |
| Duplikat grain (`order_id`,`payment_sequential`) | 0 |
| Duplikat grain (`review_id`,`order_id`) | 0 |
| Duplikat `review_id` tunggal | 814 baris / 789 review_id (satu ulasan untuk beberapa pesanan) |

### 6.2 Angka kunci (Jan 2017–Agt 2018, delivered)

| Metrik | Nilai |
|---|---|
| Pendapatan (price) | R$13.181.027,13 |
| Pendapatan seluruh dataset delivered | R$13.221.498,11 (selisih = data 2016 dan Sep–Okt 2018) |
| Pesanan delivered | 96.211 |
| AOV | R$137,00 |
| Pelanggan unik | 93.104 |
| Pelanggan repeat | 2.789 (2,996% per `order_id`) |
| On-time rate | 93,21% (6.532 terlambat dari 96.203) |
| Rata-rata hari terlambat (yang terlambat) | 10,62 hari |
| Rata-rata deviasi estimasi | −11,81 hari (lebih cepat) |
| Rata-rata skor ulasan | 4,16 |
| Ulasan rendah (≤2) | 12,76% dari 95.568 ulasan |
| Skor ulasan: tepat waktu vs terlambat | 4,29 vs 2,27 |
| Cancellation rate | 1,19% |
| Credit card (pangsa nilai) | 78,45% |
| Cicilan >1x | 51,45% pesanan |
| AOV 1x vs 7–12x | R$120,21 vs R$332,98 |

### 6.3 Validasi mart

| Mart | Baris | Cek |
|---|---:|---|
| `mart_penjualan_bulanan` | 20 | total = R$13.181.027,13 |
| `mart_kategori_bulanan` | 1.241 | total = R$13.181.027,13 |
| `mart_wilayah` | 27 | total = R$13.181.027,13 |
| `mart_wilayah_kategori` | 1.387 | peringkat kategori per wilayah |
| `mart_produk` | 32.081 | seluruh produk terjual |
| `mart_rfm` | 93.104 | satu baris per pelanggan aktif |
| `mart_kohort` | 400 | 20 kohort × 20 bulan; retensi M+0 = 100% |
| `mart_sla_wilayah` | 27 | on-time, hari terlambat, ulasan per state |
| `mart_delay_review` | 6 | 6 bucket keterlambatan |
| `mart_seller` | 2.945 | seller dengan penjualan; 233 flag pembinaan |
| `mart_metode_bayar` | 4 | credit, boleto, voucher, debit (delivered) |
| `mart_cicilan` | 5 | 1x, 2–3x, 4–6x, 7–12x, >12x |
| `mart_status` | 8 | seluruh status pesanan |
| `mart_ringkasan` | 1 | KPI utama periode |

---

## 7. Log Pembersihan dan Penanganan Anomali

| Temuan | Jumlah | Penanganan |
|---|---:|---|
| `review_id` dipakai lebih dari satu pesanan | 814 baris; 789 review_id | Grain `fact_ulasan` = (`review_id`,`order_id`); tidak ada baris duplikat penuh |
| Pesanan tanpa item | 775 | Tetap di `fact_pesanan`; tidak masuk `fact_penjualan`; tidak dihitung sebagai penjualan |
| Pesanan tanpa pembayaran | 1 | `total_bayar` null; tetap dipertahankan |
| Tanggal tiba null (seluruh dataset) | 2.965 | Dikeluarkan dari KPI pengiriman; 8 di antaranya pesanan delivered pada periode analisis |
| Produk tanpa kategori | 610 | `kategori_en = "Tanpa kategori"`; 1,29% pendapatan |
| Produk tanpa dimensi | 2 | Dibiarkan null; tidak diimputasi |
| Pesanan dengan 2 ulasan | 543 | Skor dirata-ratakan; detail tetap di `fact_ulasan` |
| Pesanan dengan 3 ulasan | 4 | Sama seperti di atas |
| Pesanan dengan pembayaran ganda | 2.961 | Grain `payment_sequential`; nilai dijumlahkan per pesanan |
| Pelanggan dengan beberapa pesanan pada timestamp sama | 236 | Repeat rate dilaporkan 3,0% per `order_id` dan 2,7% per peristiwa pembelian |
| `customer_id` unik per pesanan | 99.441 vs 96.096 `customer_unique_id` | Pelanggan dihitung dengan `customer_unique_id` |
| Geolocation duplikat per kode pos | 1.000.163 baris / 19.015 kode pos | Agregasi median lat/lng dan mode kota/state; 19.177 baris setelah union |
| `payment_type = not_defined` | 3 baris | Dipertahankan di dimensi; tidak muncul di mart pembayaran delivered |
| Pendapatan 2016 dan Sep–Okt 2018 | di luar periode | Tidak dipakai di mart analisis; tetap ada di warehouse |
| Ongkir vs harga | `payment_value` mencakup ongkir | Revenue memakai `price`; GMV memakai `payment_value`; tidak dicampur |

---

## 8. Koreksi Definisi On-Time

Pada verifikasi awal Tahap 1, on-time dihitung dengan membandingkan **timestamp** tiba (misalnya 14:32) dengan tanggal estimasi yang tersimpan pukul **00:00**. Akibatnya, pesanan yang tiba pada tanggal estimasi tetapi setelah tengah malam ikut dihitung terlambat.

ETL menormalkan kedua nilai ke tanggal kalender. Dampaknya:

| Metrik | Definisi lama (timestamp) | Definisi benar (tanggal kalender) |
|---|---:|---:|
| On-time rate | 91,87% | **93,21%** |
| Pesanan terlambat | 7.822 | **6.532** |
| Skor ulasan pesanan terlambat | 2,57 | **2,27** |
| Skor ulasan pesanan tepat waktu | 4,30 | **4,29** |
| AL on-time | 76,01% | **78,59%** |
| MA on-time | 80,36% | **82,54%** |

Dokumen Tahap 1 (`docs/01_kebutuhan_informasi_dan_kpi.md`) sudah diperbarui memakai angka baru. Mart dan dashboard harus memakai definisi tanggal kalender ini.

---

## 9. Keterbatasan yang Terbawa ke Tahap 4

- **Profit tidak dapat dihitung** (tidak ada COGS); analisis memakai pendapatan dan beban ongkir.
- **Tidak ada nama produk**; analisis produk memakai `product_id` pendek dan kategori.
- **Repeat rate rendah (2,7–3,0%)** adalah karakteristik data, bukan kesalahan ETL; kohort akan tampak hampir datar.
- **Kohort right-censored**: kohort 2018 belum punya cukup waktu observasi.
- **On-time bergantung pada kualitas estimasi** yang ditetapkan marketplace; keterlambatan bukan semata-mata kinerja kurir.
- **Tidak ada data pemasaran, stok, dan biaya**, sehingga rekomendasi bersifat arah, bukan ROI.
- **Data 2016 dan Sep–Okt 2018** tidak lengkap; tren dipotong Jan 2017–Agt 2018.

---

## 10. Keluaran dan Langkah Berikutnya

- [x] Skrip ETL: `etl/etl_pipeline.py`
- [x] Skrip mart: `etl/build_marts.py`
- [x] Warehouse: `data/warehouse.db`
- [x] Target: `data/target_penjualan.csv`
- [x] Laporan validasi: `data/validation_report.json`, `data/mart_validation.json`
- [x] 14 mart agregat
- [ ] Tahap 4: analisis deskriptif/diagnostik + 9 visual wajib
- [ ] Tahap 5: dashboard Streamlit 4 halaman + login + rekomendasi
