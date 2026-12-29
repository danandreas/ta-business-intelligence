# Tahap 2 — Perancangan Data Warehouse: Star Schema dan Kamus Data

**Proyek:** Analisis Kinerja Penjualan dan Retensi Pelanggan E-Commerce (Nusa Market / Olist)
**Model:** Star schema dengan satu fakta utama (penjualan) dan tiga fakta pendukung (pesanan, pembayaran, ulasan)
**Target implementasi:** SQLite (`warehouse.db`) + Streamlit
**Status:** Desain final Tahap 2; siap dipakai pada Tahap 3 (ETL)

---

## 1. Prinsip Desain

| Prinsip | Keputusan |
|---|---|
| Fakta utama | `fact_penjualan`, grain **satu baris per item pesanan** (`order_id` + `order_item_id`) |
| Fakta pendukung | `fact_pesanan` (header pesanan), `fact_pembayaran` (per baris pembayaran), `fact_ulasan` (per ulasan) |
| Dimensi | Waktu, Pelanggan, Produk, Seller, Lokasi, Pembayaran, Status |
| Surrogate key | Setiap dimensi memakai integer key; natural key tetap disimpan untuk audit |
| SCD | Type 1 (data historis statis; tidak ada kebutuhan melacak perubahan atribut) |
| Konvensi nama | `dim_*`, `fact_*`, snake_case, key berakhiran `_key`, natural key berakhiran `_id` |
| Zona waktu | Tidak ada konversi; timestamp dataset dianggap waktu lokal Brasil |

**Mengapa pembayaran dipisah:** satu pesanan dapat memiliki beberapa baris pembayaran (`payment_sequential`). Jika metode pembayaran dipaksakan ke `fact_penjualan` (grain item), nilai pembayaran akan terduplikasi setiap kali pesanan memiliki lebih dari satu item. Karena itu pembayaran menjadi fakta sendiri.

**Mengapa pesanan dan ulasan dipisah:** tanggal pengiriman, status, dan skor ulasan berbutir **pesanan**, bukan item. Menaruhnya di `fact_penjualan` akan menggandakan nilainya pada pesanan multi-item.

---

## 2. Daftar Tabel dan Grain

| Tabel | Tipe | Grain | Perkiraan baris (seluruh dataset) |
|---|---|---|---|
| `fact_penjualan` | Fakta | 1 baris = 1 item dalam 1 pesanan | 112.650 |
| `fact_pesanan` | Fakta | 1 baris = 1 pesanan | 99.441 |
| `fact_pembayaran` | Fakta | 1 baris = 1 pembayaran (`payment_sequential`) | 103.886 |
| `fact_ulasan` | Fakta | 1 baris = 1 ulasan per pesanan | 99.224 |
| `dim_waktu` | Dimensi | 1 baris = 1 tanggal | ±1.100 hari |
| `dim_pelanggan` | Dimensi | 1 baris = 1 pelanggan unik (`customer_unique_id`) | 96.096 |
| `dim_produk` | Dimensi | 1 baris = 1 produk | 32.951 |
| `dim_seller` | Dimensi | 1 baris = 1 seller | 3.095 |
| `dim_lokasi` | Dimensi | 1 baris = 1 kode pos (5 digit) | 19.177 |
| `dim_pembayaran` | Dimensi | 1 baris = kombinasi tipe bayar + bucket cicilan | 9 kombinasi teramati |
| `dim_status` | Dimensi | 1 baris = 1 status pesanan | 8 |

---

## 3. Diagram Model

```mermaid
erDiagram
    DIM_WAKTU ||--o{ FACT_PENJUALAN : waktu_key
    DIM_WAKTU ||--o{ FACT_PESANAN : waktu_pesan_key
    DIM_PELANGGAN ||--o{ FACT_PENJUALAN : pelanggan_key
    DIM_PELANGGAN ||--o{ FACT_PESANAN : pelanggan_key
    DIM_PELANGGAN ||--o{ FACT_PEMBAYARAN : pelanggan_key
    DIM_PELANGGAN ||--o{ FACT_ULASAN : pelanggan_key
    DIM_PRODUK ||--o{ FACT_PENJUALAN : produk_key
    DIM_SELLER ||--o{ FACT_PENJUALAN : seller_key
    DIM_LOKASI ||--o{ FACT_PENJUALAN : lokasi_pelanggan_key
    DIM_LOKASI ||--o{ FACT_PENJUALAN : lokasi_seller_key
    DIM_LOKASI ||--o{ FACT_PESANAN : lokasi_pelanggan_key
    DIM_STATUS ||--o{ FACT_PENJUALAN : status_key
    DIM_STATUS ||--o{ FACT_PESANAN : status_key
    DIM_PEMBAYARAN ||--o{ FACT_PEMBAYARAN : pembayaran_key

    FACT_PENJUALAN {
        int penjualan_key PK
        text order_id
        int order_item_id
        int waktu_key FK
        int pelanggan_key FK
        int produk_key FK
        int seller_key FK
        int lokasi_pelanggan_key FK
        int lokasi_seller_key FK
        int status_key FK
        real harga
        real ongkir
        int kuantitas
        real nilai_total
    }
    FACT_PESANAN {
        int pesanan_key PK
        text order_id
        int waktu_pesan_key FK
        int pelanggan_key FK
        int status_key FK
        int lokasi_pelanggan_key FK
        int hari_pengiriman
        int selisih_estimasi_hari
        int is_terlambat
        real total_bayar
        real skor_ulasan_rata
    }
    FACT_PEMBAYARAN {
        int pembayaran_fakta_key PK
        text order_id
        int payment_sequential
        int pembayaran_key FK
        real nilai_bayar
        int cicilan
    }
    FACT_ULASAN {
        int ulasan_key PK
        text review_id
        text order_id
        int skor
        int ada_komentar
    }
```

![Star schema Nusa Market](02_star_schema.png)

*Gambar: star schema dengan satu fakta utama dan tiga fakta pendukung.*

**Role-playing dimension:** `dim_lokasi` dipakai dua kali di `fact_penjualan` (lokasi pelanggan dan lokasi seller) dan sekali di `fact_pesanan`. `dim_waktu` dipakai beberapa kali di `fact_pesanan` (pesan, setujui, kirim, tiba, estimasi).

---

## 4. Kamus Data Dimensi

### 4.1 `dim_waktu`

| Kolom | Tipe | Null | Deskripsi | Sumber/aturan |
|---|---|---|---|---|
| `waktu_key` | INTEGER | tidak | PK, format `YYYYMMDD` | date spine |
| `tanggal` | DATE | tidak | Tanggal lengkap | date spine |
| `tahun` | INTEGER | tidak | Tahun | turunan |
| `kuartal` | INTEGER | tidak | Kuartal 1–4 | turunan |
| `bulan` | INTEGER | tidak | Bulan 1–12 | turunan |
| `nama_bulan` | TEXT | tidak | Nama bulan (Indonesia) | turunan |
| `tahun_bulan` | TEXT | tidak | `YYYY-MM` untuk sumbu grafik | turunan |
| `hari` | INTEGER | tidak | Tanggal dalam bulan | turunan |
| `nama_hari` | TEXT | tidak | Nama hari | turunan |
| `minggu_iso` | INTEGER | tidak | Minggu ISO 1–53 | turunan |
| `is_akhir_pekan` | INTEGER | tidak | 1 = Sabtu/Minggu | turunan |
| `is_libur` | INTEGER | tidak | 1 = hari libur nasional; default 0 | kalender libur (opsional) |

### 4.2 `dim_pelanggan`

Grain: satu baris per `customer_unique_id`. `customer_id` di sumber unik per pesanan, sehingga tidak boleh dipakai sebagai identitas pelanggan.

| Kolom | Tipe | Null | Deskripsi | Sumber/aturan |
|---|---|---|---|---|
| `pelanggan_key` | INTEGER | tidak | PK surrogate | generated |
| `customer_unique_id` | TEXT | tidak | Natural key pelanggan | `customers` |
| `customer_id_pertama` | TEXT | tidak | `customer_id` pada pesanan pertama | `customers` + `orders` |
| `kota_terakhir` | TEXT | ya | Kota pada pesanan terakhir | `customers` |
| `negara_bagian_terakhir` | TEXT | ya | Negara bagian pada pesanan terakhir | `customers` |
| `kode_pos_terakhir` | TEXT | ya | Kode pos 5 digit | `customers` |
| `region_terakhir` | TEXT | ya | Region makro Brasil | mapping state |
| `pembelian_pertama` | DATETIME | ya | Waktu pembelian pertama (delivered) | `orders` |
| `pembelian_terakhir` | DATETIME | ya | Waktu pembelian terakhir (delivered) | `orders` |
| `jumlah_pesanan` | INTEGER | tidak | Jumlah pesanan delivered | turunan |

### 4.3 `dim_produk`

| Kolom | Tipe | Null | Deskripsi | Sumber/aturan |
|---|---|---|---|---|
| `produk_key` | INTEGER | tidak | PK surrogate | generated |
| `product_id` | TEXT | tidak | Natural key produk | `products` |
| `kategori_pt` | TEXT | ya | Kategori asli (Portugis) | `products.product_category_name` |
| `kategori_en` | TEXT | ya | Kategori Inggris | translation; jika kosong → `Tanpa kategori` |
| `berat_g` | REAL | ya | Berat produk (gram) | `products` |
| `panjang_cm` | REAL | ya | Panjang (cm) | `products` |
| `tinggi_cm` | REAL | ya | Tinggi (cm) | `products` |
| `lebar_cm` | REAL | ya | Lebar (cm) | `products` |
| `foto_qty` | INTEGER | ya | Jumlah foto | `products` |
| `nama_panjang` | INTEGER | ya | Panjang nama produk (karakter) | `products` |
| `deskripsi_panjang` | INTEGER | ya | Panjang deskripsi (karakter) | `products` |
| `kategori_null` | INTEGER | tidak | 1 = kategori tidak tersedia | turunan |

Catatan: nama kolom sumber memang `product_name_lenght` dan `product_description_lenght` (salah eja di dataset); di kamus ini dinormalisasi menjadi `nama_panjang` dan `deskripsi_panjang`.

### 4.4 `dim_seller`

| Kolom | Tipe | Null | Deskripsi | Sumber/aturan |
|---|---|---|---|---|
| `seller_key` | INTEGER | tidak | PK surrogate | generated |
| `seller_id` | TEXT | tidak | Natural key seller | `sellers` |
| `kode_pos` | TEXT | tidak | Kode pos 5 digit | `sellers` |
| `kota` | TEXT | tidak | Kota seller | `sellers` |
| `negara_bagian` | TEXT | tidak | Negara bagian seller | `sellers` |
| `region` | TEXT | tidak | Region makro Brasil | mapping state |

### 4.5 `dim_lokasi`

Grain: kode pos 5 digit. Geolocation sumber memiliki 1.000.163 baris untuk 19.015 kode pos, sehingga harus diagregasi. Setelah digabung dengan kode pos pelanggan dan seller (termasuk yang tidak ada di geolocation), dimensi berisi 19.177 baris.

| Kolom | Tipe | Null | Deskripsi | Sumber/aturan |
|---|---|---|---|---|
| `lokasi_key` | INTEGER | tidak | PK surrogate | generated |
| `kode_pos` | TEXT | tidak | Kode pos 5 digit (leading zero dipertahankan) | customers/sellers/geolocation |
| `kota` | TEXT | ya | Kota dominan (mode) | geolocation |
| `negara_bagian` | TEXT | ya | Negara bagian dominan | geolocation |
| `region` | TEXT | ya | Region makro Brasil | mapping state |
| `lat` | REAL | ya | Median lintang titik pada kode pos | geolocation |
| `lng` | REAL | ya | Median bujur titik pada kode pos | geolocation |
| `jumlah_titik` | INTEGER | tidak | Jumlah baris geolocation untuk kode pos | turunan |

### 4.6 `dim_pembayaran`

Grain: kombinasi `payment_type` + `installment_bucket` yang benar-benar muncul.

| Kolom | Tipe | Null | Deskripsi | Sumber/aturan |
|---|---|---|---|---|
| `pembayaran_key` | INTEGER | tidak | PK surrogate | generated |
| `payment_type` | TEXT | tidak | credit_card, boleto, voucher, debit_card, not_defined | `order_payments` |
| `installment_bucket` | TEXT | tidak | `1x`, `2-3x`, `4-6x`, `7-12x`, `>12x` | turunan |
| `is_cicilan` | INTEGER | tidak | 1 jika cicilan > 1 | turunan |
| `deskripsi` | TEXT | tidak | Label tampilan untuk dashboard | turunan |

### 4.7 `dim_status`

| Kolom | Tipe | Null | Deskripsi | Sumber/aturan |
|---|---|---|---|---|
| `status_key` | INTEGER | tidak | PK surrogate | generated |
| `order_status` | TEXT | tidak | Status asli | `orders` |
| `kelompok_status` | TEXT | tidak | `selesai` (delivered), `dalam_proses`, `gagal` | mapping |
| `is_delivered` | INTEGER | tidak | 1 = delivered | turunan |
| `is_canceled` | INTEGER | tidak | 1 = canceled/unavailable | turunan |

---

## 5. Kamus Data Fakta

### 5.1 `fact_penjualan` — grain item pesanan

| Kolom | Tipe | Null | Deskripsi | Sumber/aturan |
|---|---|---|---|---|
| `penjualan_key` | INTEGER | tidak | PK surrogate | generated |
| `order_id` | TEXT | tidak | ID pesanan (degenerate dimension) | `order_items` |
| `order_item_id` | INTEGER | tidak | Urutan item dalam pesanan | `order_items` |
| `waktu_key` | INTEGER | tidak | FK tanggal pembelian | `orders.order_purchase_timestamp` |
| `batas_kirim_key` | INTEGER | tidak | FK tanggal batas kirim | `order_items.shipping_limit_date` |
| `pelanggan_key` | INTEGER | tidak | FK pelanggan unik | `customers.customer_unique_id` |
| `produk_key` | INTEGER | tidak | FK produk | `order_items.product_id` |
| `seller_key` | INTEGER | tidak | FK seller | `order_items.seller_id` |
| `lokasi_pelanggan_key` | INTEGER | tidak | FK lokasi pengiriman | `customers.customer_zip_code_prefix` |
| `lokasi_seller_key` | INTEGER | tidak | FK lokasi seller | `sellers.seller_zip_code_prefix` |
| `status_key` | INTEGER | tidak | FK status pesanan | `orders.order_status` |
| `harga` | REAL | tidak | Harga item (R$) | `order_items.price` |
| `ongkir` | REAL | tidak | Ongkos kirim item (R$) | `order_items.freight_value` |
| `kuantitas` | INTEGER | tidak | Jumlah unit; dataset tidak punya kolom qty, 1 baris = 1 unit | konstanta 1 |
| `nilai_total` | REAL | tidak | `harga + ongkir` | turunan |

**Ukuran aditif:** `harga`, `ongkir`, `kuantitas`, `nilai_total`.
**Jangan** menjumlahkan `nilai_total` dengan `fact_pesanan.total_bayar` — keduanya sumber berbeda.

### 5.2 `fact_pesanan` — grain pesanan

| Kolom | Tipe | Null | Deskripsi | Sumber/aturan |
|---|---|---|---|---|
| `pesanan_key` | INTEGER | tidak | PK surrogate | generated |
| `order_id` | TEXT | tidak | ID pesanan | `orders` |
| `waktu_pesan_ts` | DATETIME | tidak | Timestamp pembelian (untuk membedakan pesanan pada hari yang sama) | `orders.order_purchase_timestamp` |
| `waktu_pesan_key` | INTEGER | tidak | FK tanggal pembelian | `order_purchase_timestamp` |
| `waktu_disetujui_key` | INTEGER | ya | FK tanggal approval | `order_approved_at` |
| `waktu_kirim_key` | INTEGER | ya | FK tanggal diserahkan ke kurir | `order_delivered_carrier_date` |
| `waktu_tiba_key` | INTEGER | ya | FK tanggal diterima pelanggan | `order_delivered_customer_date` |
| `waktu_estimasi_key` | INTEGER | tidak | FK tanggal estimasi tiba | `order_estimated_delivery_date` |
| `pelanggan_key` | INTEGER | tidak | FK pelanggan unik | `customers` |
| `status_key` | INTEGER | tidak | FK status | `orders` |
| `lokasi_pelanggan_key` | INTEGER | tidak | FK lokasi pengiriman | `customers` |
| `hari_pengiriman` | INTEGER | ya | `tiba − pesan` dalam hari | turunan |
| `selisih_estimasi_hari` | INTEGER | ya | `tiba − estimasi`; negatif = lebih cepat | turunan |
| `hari_terlambat` | INTEGER | ya | `max(0, selisih_estimasi_hari)` | turunan |
| `is_terlambat` | INTEGER | ya | 1 jika tiba > estimasi | turunan |
| `is_tepat_waktu` | INTEGER | ya | 1 jika tiba ≤ estimasi | turunan |
| `jumlah_item` | INTEGER | tidak | Jumlah baris item | `order_items` |
| `total_bayar` | REAL | ya | Jumlah `payment_value` per pesanan | `order_payments` |
| `jumlah_pembayaran` | INTEGER | tidak | Jumlah baris pembayaran | turunan |
| `max_cicilan` | INTEGER | tidak | Cicilan maksimum per pesanan | `order_payments` |
| `skor_ulasan_rata` | REAL | ya | Rata-rata skor ulasan pesanan | `order_reviews` |
| `jumlah_ulasan` | INTEGER | tidak | Jumlah ulasan pesanan | turunan |
| `ada_komentar` | INTEGER | tidak | 1 jika ada komentar/judul | turunan |
| `is_multi_seller` | INTEGER | tidak | 1 jika pesanan melibatkan >1 seller | turunan |

Catatan: `total_bayar`, `skor_ulasan_rata`, dan metrik pengiriman adalah **agregat tingkat pesanan**. Untuk analisis detail, gunakan `fact_pembayaran` dan `fact_ulasan`.

### 5.3 `fact_pembayaran` — grain baris pembayaran

| Kolom | Tipe | Null | Deskripsi | Sumber/aturan |
|---|---|---|---|---|
| `pembayaran_fakta_key` | INTEGER | tidak | PK surrogate | generated |
| `order_id` | TEXT | tidak | ID pesanan | `order_payments` |
| `payment_sequential` | INTEGER | tidak | Urutan pembayaran | `order_payments` |
| `waktu_key` | INTEGER | tidak | FK tanggal pembelian | `orders` |
| `pelanggan_key` | INTEGER | tidak | FK pelanggan unik | `customers` |
| `pembayaran_key` | INTEGER | tidak | FK tipe bayar + bucket cicilan | `dim_pembayaran` |
| `nilai_bayar` | REAL | tidak | Nilai pembayaran (R$) | `payment_value` |
| `cicilan` | INTEGER | tidak | Jumlah cicilan baris ini | `payment_installments` |

**Ukuran aditif:** `nilai_bayar`. Jangan menghitung pangsa metode dari jumlah baris; gunakan pangsa nilai.

### 5.4 `fact_ulasan` — grain ulasan per pesanan

| Kolom | Tipe | Null | Deskripsi | Sumber/aturan |
|---|---|---|---|---|
| `ulasan_key` | INTEGER | tidak | PK surrogate | generated |
| `review_id` | TEXT | tidak | ID ulasan asli | `order_reviews` |
| `order_id` | TEXT | tidak | ID pesanan | `order_reviews` |
| `waktu_ulasan_key` | INTEGER | tidak | FK tanggal ulasan dibuat | `review_creation_date` |
| `pelanggan_key` | INTEGER | tidak | FK pelanggan unik | `orders` + `customers` |
| `skor` | INTEGER | tidak | Skor 1–5 | `review_score` |
| `ada_judul` | INTEGER | tidak | 1 jika judul tidak null | turunan |
| `ada_komentar` | INTEGER | tidak | 1 jika komentar tidak null | turunan |
| `lama_respons_hari` | INTEGER | tidak | `review_answer_timestamp − review_creation_date` | turunan |

Grain unik adalah **(`review_id`, `order_id`)**, bukan `review_id` saja: 789 `review_id` dipakai untuk lebih dari satu pesanan (1.603 baris), dan tidak ada baris yang benar-benar duplikat.

---

## 6. Aturan Transformasi

| Kolom/aturan | Rumus |
|---|---|
| `hari_pengiriman` | `date_diff('day', order_purchase_timestamp, order_delivered_customer_date)` |
| `selisih_estimasi_hari` | `date_diff('day', order_estimated_delivery_date, order_delivered_customer_date)`; negatif = lebih cepat |
| `hari_terlambat` | `GREATEST(0, selisih_estimasi_hari)` |
| `is_terlambat` | `1` jika tanggal tiba > tanggal estimasi (keduanya dinormalisasi ke tanggal kalender), selain itu `0`; null jika tanggal tiba null |
| `is_tepat_waktu` | `1` jika tanggal tiba ≤ tanggal estimasi (keduanya dinormalisasi ke tanggal kalender); null jika tanggal tiba null |
| `installment_bucket` | 1 → `1x`; 2–3 → `2-3x`; 4–6 → `4-6x`; 7–12 → `7-12x`; >12 → `>12x` |
| `kategori_en` | join translation; null → `Tanpa kategori`; kategori tanpa terjemahan → nama Portugis |
| `region` | mapping state: N/NE/CO/SE/S (tabel §6.1) |
| `kode_pos` | konversi ke string 5 digit dengan leading zero (`str.zfill(5)`) |
| `total_bayar` | `SUM(payment_value)` per `order_id` |
| `skor_ulasan_rata` | `AVG(review_score)` per `order_id` |
| `jumlah_ulasan` | `COUNT(*)` per `order_id` |
| `ada_komentar` | 1 jika `review_comment_message` atau `review_comment_title` tidak null |
| `is_multi_seller` | 1 jika `COUNT(DISTINCT seller_id)` per pesanan > 1 |
| `pembelian_pertama/terakhir` | `MIN/MAX(order_purchase_timestamp)` per `customer_unique_id` pada pesanan delivered |
| `jumlah_pesanan` | `COUNT(DISTINCT order_id)` per `customer_unique_id` pada pesanan delivered |

### 6.1 Mapping Region Brasil

| Region | Negara bagian |
|---|---|
| N (North) | AC, AP, AM, PA, RO, RR, TO |
| NE (Northeast) | AL, BA, CE, MA, PB, PE, PI, RN, SE |
| CO (Central-West) | DF, GO, MT, MS |
| SE (Southeast) | ES, MG, RJ, SP |
| S (South) | PR, RS, SC |

---

## 7. Kualitas Data dan Penanganan

| Temuan | Jumlah | Dampak | Aturan ETL |
|---|---|---|---|
| Orphan key (item/payment/review → order, order → customer) | 0 | Tidak ada | Tidak perlu tindakan |
| Duplikat primary key dimensi | 0 | Tidak ada | Tetap validasi saat load |
| `review_id` berulang | 814 baris; 789 review_id | Grain ulasan bukan review_id tunggal | Pakai (`review_id`, `order_id`) |
| Pesanan tanpa item | 775 | Tidak masuk penjualan | Tetap di `fact_pesanan`; jangan dihitung sebagai penjualan |
| Pesanan tanpa pembayaran | 1 | `total_bayar` null | Left join; laporkan sebagai anomali |
| Tanggal tiba null | 2.965 (seluruh dataset) | KPI pengiriman tidak bisa dihitung | Kecualikan dari numerator/denominator O1–O3 |
| Kategori produk null | 610 produk | 1,29% pendapatan | `Tanpa kategori`; jangan dibuang |
| Dimensi produk null | 2 produk | Tidak material | Biarkan null; jangan imputasi |
| Komentar ulasan null | 58.247 pesan, 87.656 judul | Normal | Flag `ada_komentar`, bukan missing error |
| Geolocation duplikat per kode pos | 1.000.163 baris / 19.015 kode pos | Map bias jika join mentah | Agregasi median lat/lng, mode kota/state; union zip pelanggan/seller menghasilkan 19.177 baris |
| `customer_id` unik per pesanan | 99.441 customer_id vs 96.096 unique_id | Salah hitung pelanggan | Gunakan `customer_unique_id` |
| Beberapa pesanan pada timestamp sama | 236 pelanggan | Repeat rate berbeda 3,0% vs 2,7% | Laporkan dua definisi; headline 2,7% |
| Ulasan ganda per pesanan | 543 pesanan (2 ulasan), 4 pesanan (3 ulasan) | Skor ganda | Agregasi rata-rata di `fact_pesanan` |
| Pembayaran ganda per pesanan | 2.961 pesanan | Nilai ganda jika join mentah | Grain `payment_sequential`; agregasi per order |
| `payment_type = not_defined` | 3 baris | Kecil | Pertahankan sebagai kategori tersendiri |

---

## 8. Pemetaan KPI → Tabel

| KPI | Tabel utama | Kolom/ekspresi kunci |
|---|---|---|
| S1 Pendapatan | `fact_penjualan` + `dim_waktu` | `SUM(harga)` filter status delivered |
| S2 Jumlah pesanan | `fact_pesanan` | `COUNT(order_id)` filter delivered |
| S3 AOV | S1 ÷ S2 | turunan |
| S4 GMV | `fact_pembayaran` | `SUM(nilai_bayar)` per pesanan |
| S5–S6 MoM/YoY | `fact_penjualan` + `dim_waktu` | pendapatan per `tahun_bulan` |
| S7–S8 Kategori/CR10 | `fact_penjualan` + `dim_produk` | `SUM(harga)` per `kategori_en` |
| S9 Konsentrasi seller | `fact_penjualan` + `dim_seller` | `SUM(harga)` per `seller_key` |
| S10 Realisasi target | `fact_penjualan` + `target_penjualan.csv` | join `tahun_bulan` + kategori |
| S11 Rasio ongkir | `fact_penjualan` | `SUM(ongkir) ÷ (SUM(harga) + SUM(ongkir))` |
| S12 Peringkat produk | `fact_penjualan` + `dim_produk` | `SUM(harga)`, `COUNT(*)` per `product_id` |
| S13 Rata-rata bulanan per tahun | `fact_penjualan` + `dim_waktu` | `SUM(harga) ÷ COUNT(DISTINCT bulan)` |
| S14 Pangsa wilayah | `fact_penjualan` + `dim_lokasi` | `SUM(harga)` per `negara_bagian` |
| C1 Pelanggan aktif | `dim_pelanggan` / `fact_pesanan` | `COUNT(DISTINCT customer_unique_id)` |
| C2 Repeat rate | `fact_pesanan` + `dim_pelanggan` | pelanggan dengan `COUNT(order_id) ≥ 2` |
| C3 Frekuensi | `fact_pesanan` | pesanan delivered ÷ pelanggan aktif |
| C4 RFM | mart `mart_rfm` | R, F, M per `pelanggan_key` |
| C5 Retensi kohort | `fact_pesanan` + `dim_pelanggan` | kohort = bulan pembelian pertama |
| C6 Porsi pendapatan pelanggan lama | `fact_pesanan` + `fact_penjualan` | pendapatan pesanan setelah pembelian pertama |
| C7 Baru vs berulang | `fact_pesanan` + `dim_pelanggan` | flag pembelian pertama; AOV per kelompok |
| O1 On-time rate | `fact_pesanan` | `AVG(is_tepat_waktu)` pada pesanan dengan tanggal tiba |
| O2 Rata-rata hari terlambat | `fact_pesanan` | `AVG(hari_terlambat)` pada `is_terlambat = 1` |
| O3 Deviasi estimasi | `fact_pesanan` | `AVG(selisih_estimasi_hari)` |
| O4 Skor ulasan | `fact_pesanan` / `fact_ulasan` | `AVG(skor_ulasan_rata)` / `AVG(skor)` |
| O5 Ulasan rendah | `fact_pesanan` | porsi `skor_ulasan_rata ≤ 2` |
| O6 Scorecard seller | `fact_penjualan` + `fact_pesanan` + `dim_seller` | pendapatan, pesanan, on-time, ulasan per seller |
| O7 Cancellation rate | `fact_pesanan` + `dim_status` | porsi `is_canceled = 1` |
| O8 Pangsa metode bayar | `fact_pembayaran` + `dim_pembayaran` | `SUM(nilai_bayar)` per `payment_type` |
| O9 Cicilan & AOV | `fact_pembayaran` + `fact_pesanan` | porsi pesanan per bucket, AOV per bucket |
| O10 SLA per wilayah | `fact_pesanan` + `dim_lokasi` | on-time, hari terlambat, skor per `negara_bagian` |

---

## 9. Rencana Implementasi (SQLite + Streamlit)

### 9.1 Struktur file

```
TA-BI/
├── data/
│   ├── warehouse.db          # tabel dimensi + fakta
│   └── mart/                 # CSV agregat untuk dashboard
├── etl/
│   ├── 01_extract.py
│   ├── 02_transform.py
│   ├── 03_load.py
│   └── build_marts.py
├── app/
│   ├── streamlit_app.py
│   └── auth.py
└── docs/
```

### 9.2 Login Streamlit

Gerbang login dipasang **sebelum** query data dijalankan, sehingga halaman dashboard tidak tampil sebelum autentikasi. Kredensial disimpan di `.streamlit/secrets.toml` (lokal) atau menu Secrets di Streamlit Community Cloud — **jangan** ditulis di kode atau di-commit.

```python
# app/auth.py
import hashlib, hmac, streamlit as st

def _hash(password: str, salt: str) -> str:
    return hashlib.sha256((salt + password).encode()).hexdigest()

def require_login():
    if st.session_state.get("authenticated"):
        return
    st.title("Nusa Market — Dashboard BI")
    with st.form("login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Masuk")
    if submitted:
        expected_user = st.secrets["auth"]["username"]
        expected_hash = st.secrets["auth"]["password_hash"]
        salt = st.secrets["auth"]["salt"]
        if username == expected_user and hmac.compare_digest(
            _hash(password, salt), expected_hash
        ):
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("Username atau password salah.")
    st.stop()
```

Aturan:
- Gunakan hash (SHA-256 + salt atau bcrypt), bukan password plaintext.
- `st.session_state` berlaku per sesi browser; membuka sesi baru berarti login ulang.
- Untuk banyak pengguna, simpan mapping `username -> hash` di secrets dan verifikasi dengan `bcrypt.checkpw`.
- Opsi lebih kuat: `st.login()` (OIDC Google/Microsoft) jika tersedia di versi Streamlit yang dipakai; cocok jika dashboard dipublikasikan.
- Ini gerbang aplikasi, bukan pengganti keamanan server. Untuk demo kampus, cukup; jangan menyimpan data pribadi mentah di aplikasi.

### 9.3 Query dan performa

- Buat index pada seluruh foreign key (`waktu_key`, `pelanggan_key`, `produk_key`, `seller_key`, `pembayaran_key`) dan pada `fact_pesanan(order_id)`.
- Dashboard membaca **mart agregat**, bukan join fakta mentah setiap kali halaman dibuka.
- Gunakan `st.cache_data` untuk query yang mahal; sertakan parameter filter pada cache key.

---

## 10. Checklist Tahap 2

- [x] Grain setiap fakta ditetapkan
- [x] Tujuh dimensi dan empat fakta didefinisikan
- [x] Kamus data kolom, tipe, nullability, dan sumber
- [x] Aturan transformasi dan mapping region
- [x] Penanganan 814 duplikasi review, 775 pesanan tanpa item, 2.965 tanggal tiba null
- [x] Pemetaan 31 KPI ke tabel/kolom
- [ ] Implementasi fisik di SQLite (Tahap 3)
- [ ] Validasi jumlah baris setelah load (Tahap 3)
- [ ] Membangun mart agregat (Tahap 3–4)

---

*Dokumen ini menjadi acuan Tahap 3 (ETL). Setiap perubahan grain atau definisi kolom harus diperbarui di sini agar kamus data dan dashboard tidak menyimpang.*
