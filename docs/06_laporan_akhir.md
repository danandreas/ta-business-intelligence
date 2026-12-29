# Analisis Kinerja Penjualan dan Retensi Pelanggan E-Commerce Berbasis Data Warehouse dan Dashboard Interaktif

**Laporan Project Akhir Business Intelligence**

| Keterangan       | Isi                                                     |
| ---------------- | ------------------------------------------------------- |
| Studi kasus      | Nusa Market — dataset publik Olist Brazilian E-Commerce |
| Periode analisis | Januari 2017 – Agustus 2018 (20 bulan)                  |
| Mata kuliah      | Business Intelligence                                   |
| Program studi    | [Program Studi / Fakultas]                              |
| Perguruan tinggi | Universitas Teknologi Digital Indonesia                 |
| Disusun oleh     | Andreas · Salvina · Annisa                              |
| Tanggal          | [tanggal penyerahan]                                    |

<div style="page-break-after: always;"></div>

---

## 1. Ringkasan Eksekutif

Nusa Market menghadapi empat gejala: pertumbuhan pendapatan tidak sebanding dengan
pertumbuhan pesanan, pelanggan jarang kembali membeli, keterlambatan pengiriman
disertai ulasan rendah di sejumlah wilayah, dan belum adanya satu tampilan terpadu
bagi direksi. Proyek ini menjawab gejala tersebut melalui siklus BI utuh: perumusan
KPI, perancangan star schema, ETL ke SQLite, analisis, dashboard Streamlit empat
halaman, dan rekomendasi keputusan.

**Temuan utama pada 96.211 pesanan _delivered_ (Jan 2017–Agt 2018):**

| Indikator                 |                                 Nilai | Makna bagi manajemen                                                 |
| ------------------------- | ------------------------------------: | -------------------------------------------------------------------- |
| Pendapatan (harga barang) |                          R$13.181.027 | Skala bisnis sudah besar, tetapi pertumbuhan melambat sejak Jun 2018 |
| Pesanan _delivered_       |     96.211 (97,1% dari semua pesanan) | Operasional pesanan relatif sehat                                    |
| AOV                       |                                 R$137 | Nilai keranjang stabil; pertumbuhan datang dari volume               |
| Pelanggan unik            |                                93.104 | Basis pelanggan luas, tetapi hampir seluruhnya sekali beli           |
| Repeat purchase rate      |   3,0% (2,7% per peristiwa pembelian) | Retensi adalah masalah paling mendesak                               |
| On-time delivery          |       93,2% (6.532 pesanan terlambat) | Di bawah target internal 95%; kesenjangan antarwilayah besar         |
| Rata-rata skor ulasan     |         4,16; ulasan ≤2 sebesar 12,8% | Kualitas pengalaman belum konsisten                                  |
| Pencapaian target 2018    | 97,1%; 5 dari 8 bulan di bawah target | Momentum pelemahan nyata, bukan sekadar musim                        |

**Tiga keputusan yang direkomendasikan lebih rinci pada Bagian 9:**

1. **Program pascabeli untuk pembelian kedua** — menargetkan retensi M+1 dari 0,45%
   ke ≥2% dan porsi pendapatan berulang dari 2,7% ke ≥10%.
2. **Renegosiasi SLA logistik di AL, MA, dan SE** serta alarm operasional pada hari
   ke-3 setelah estimasi — menargetkan on-time wilayah tersebut ≥90% dan ulasan ≤2
   turun ke ≤10%.
3. **Revisi target bergulir dan kampanye pemulihan** berbasis kategori unggulan
   (Health & Beauty, Watches & Gifts, Bed Bath & Table) dan wilayah RJ/MG —
   menargetkan pencapaian target ≥100% tiga bulan berturut-turut.

Dua rekomendasi tambahan menyasar kualitas seller besar dan pemanfaatan cicilan
sebagai tuas nilai transaksi.

---

## 2. Latar Belakang dan Rumusan Masalah

### 2.1 Konteks bisnis

Nusa Market adalah marketplace e-commerce yang menghubungkan ribuan seller dengan
pelanggan di banyak wilayah. Dalam dua tahun terakhir jumlah pesanan naik, tetapi
manajemen mengamati gejala berikut:

- pertumbuhan pendapatan tidak sebanding dengan pertumbuhan jumlah pesanan;
- sebagian besar pelanggan hanya membeli satu kali dan tidak kembali;
- keluhan keterlambatan pengiriman dan ulasan rendah meningkat di beberapa wilayah;
- belum ada satu tampilan terpadu yang dapat dipakai direksi untuk memantau kinerja.

### 2.2 Rumusan masalah

1. Kategori produk, wilayah, dan periode mana yang menyumbang pendapatan terbesar,
   dan mana yang menurun?
2. Seberapa besar tingkat pelanggan yang kembali membeli, dan segmen pelanggan mana
   yang paling bernilai?
3. Apakah keterlambatan pengiriman berhubungan dengan skor ulasan pelanggan?
4. Seller mana yang berkinerja baik dan mana yang perlu dibina atau dievaluasi?
5. Metode pembayaran dan cicilan apa yang dominan, dan bagaimana pengaruhnya
   terhadap nilai transaksi?

**Catatan penting:** pertanyaan "profit" pada studi kasus tidak dapat dijawab karena
dataset tidak memuat harga pokok (COGS). Seluruh analisis memakai pendapatan dan
beban ongkir; keterbatasan ini dijelaskan pada Bagian 10 dan tidak disamarkan sebagai
laba.

### 2.3 Batasan

- Dataset publik Olist, 9 file CSV, tanpa data pemasaran, stok, biaya, dan kredit.
- Periode analisis dibatasi Jan 2017–Agt 2018 karena data 2016 dan Sep–Okt 2018
  terlalu tipis/terpotong.
- **Dataset tidak memuat tahun 2014** (rentang data Sep 2016–Okt 2018). Pertanyaan
  "rata-rata penjualan tertinggi tahun 2014" dijawab dengan perbandingan tahun yang
  tersedia, yaitu 2017 vs 2018.
- Basis perhitungan kinerja adalah pesanan berstatus `delivered`.

---

## 3. Kebutuhan Informasi dan KPI

### 3.1 Dari masalah ke keputusan

Setiap KPI diturunkan dari pertanyaan manajemen dan harus berujung pada keputusan,
bukan hanya dipantau. Contoh pemetaan:

| Masalah                 | Kebutuhan informasi                 | KPI utama                                                              | Keputusan yang dipicu                         |
| ----------------------- | ----------------------------------- | ---------------------------------------------------------------------- | --------------------------------------------- |
| Pertumbuhan melambat    | Arah dan pemicu pertumbuhan         | Pendapatan, pesanan, AOV, MoM/YoY, pencapaian target                   | Kapan dan di mana kampanye dijalankan         |
| Pelanggan tidak kembali | Nilai dan keaktifan pelanggan       | Repeat rate, frekuensi, retensi kohort, RFM, porsi pendapatan berulang | Program retensi/win-back                      |
| Keluhan keterlambatan   | Keterkaitan layanan dengan kepuasan | On-time rate, hari terlambat, skor ulasan, ulasan ≤2, SLA wilayah      | Renegosiasi SLA per wilayah                   |
| Seller tidak seragam    | Sebaran kualitas seller             | Scorecard seller (on-time, ulasan, pembatalan), flag pembinaan         | Pembinaan atau evaluasi seller                |
| Kebijakan pembayaran    | Perilaku pembayaran                 | Pangsa metode bayar, porsi cicilan, AOV per bucket                     | Promosi cicilan pada kategori bernilai tinggi |

### 3.2 Kamus KPI (ringkas)

Total **31 KPI** didefinisikan: 14 penjualan, 7 pelanggan, 10 operasional, plus 1
metrik diagnostik. Definisi lengkap ada di `docs/01_kebutuhan_informasi_dan_kpi.md`;
tabel berikut memuat KPI yang tampil di dashboard.

| ID    | KPI                 | Rumus ringkas                                         | Baseline     | Target usulan |
| ----- | ------------------- | ----------------------------------------------------- | ------------ | ------------- |
| S1    | Pendapatan          | Σ harga item pesanan _delivered_                      | R$13,18 juta | Monitoring    |
| S2    | Jumlah pesanan      | COUNT DISTINCT `order_id`                             | 96.211       | Monitoring    |
| S3    | AOV                 | S1 ÷ S2                                               | R$137        | ≥ R$140       |
| S5/S6 | MoM / YoY           | Perubahan pendapatan bulanan / tahunan                | —            | ≥ 0%          |
| S10   | Realisasi vs target | Realisasi ÷ target bulanan                            | 97,1% (2018) | ≥ 100%        |
| S11   | Rasio ongkir        | Ongkir ÷ (harga + ongkir)                             | 14,3%        | ≤ 14%         |
| C2    | Repeat rate         | Pelanggan ≥2 pesanan ÷ pelanggan aktif                | 3,0%         | ≥ 10%         |
| C3    | Frekuensi           | Pesanan ÷ pelanggan aktif                             | 1,03         | ≥ 1,2         |
| C5    | Retensi kohort      | Pelanggan kohort aktif di M+n ÷ ukuran kohort         | M+1 0,45%    | M+3 ≥ 5%      |
| O1    | On-time rate        | Tiba ≤ estimasi (tanggal kalender) ÷ pesanan bernilai | 93,2%        | ≥ 95%         |
| O2    | Hari terlambat      | Rata-rata selisih untuk pesanan terlambat             | 10,6 hari    | ≤ 7 hari      |
| O4    | Skor ulasan         | Rata-rata skor per pesanan                            | 4,16         | ≥ 4,3         |
| O5    | Ulasan rendah       | Skor ≤2 ÷ pesanan berulasan                           | 12,8%        | ≤ 10%         |
| O7    | Pembatalan          | (canceled + unavailable) ÷ semua pesanan              | 1,19%        | ≤ 1%          |

Definisi yang perlu disepakati sejak awal:

- **Repeat** dihitung per `order_id` dan per peristiwa pembelian; angka konservatif
  (per peristiwa) menjadi _headline_ karena 236 pelanggan memiliki beberapa pesanan
  pada timestamp yang sama.
- **RFM** memakai snapshot 31 Agt 2018 dengan skor F 1/2/≥3 karena >95% pelanggan
  hanya satu pesanan.
- **On-time** membandingkan tanggal kalender, bukan timestamp (lihat Bagian 6.4).

---

## 4. Sumber Data

### 4.1 Sumber utama

Brazilian E-Commerce Public Dataset by Olist (Kaggle), sembilan file relasional:

| File                                    |     Baris | Peran                                      |
| --------------------------------------- | --------: | ------------------------------------------ |
| `olist_orders_dataset.csv`              |    99.441 | Fakta header pesanan, status, lima tanggal |
| `olist_order_items_dataset.csv`         |   112.650 | Fakta detail item, harga, ongkir, seller   |
| `olist_order_payments_dataset.csv`      |   103.886 | Fakta pembayaran, metode, cicilan          |
| `olist_order_reviews_dataset.csv`       |    99.224 | Fakta ulasan                               |
| `olist_customers_dataset.csv`           |    99.441 | Dimensi pelanggan (`customer_unique_id`)   |
| `olist_products_dataset.csv`            |    32.951 | Dimensi produk dan kategori                |
| `olist_sellers_dataset.csv`             |     3.095 | Dimensi seller                             |
| `olist_geolocation_dataset.csv`         | 1.000.163 | Dimensi lokasi (kode pos, koordinat)       |
| `product_category_name_translation.csv` |        71 | Terjemahan kategori ke bahasa Inggris      |

### 4.2 Sumber pendukung wajib: target penjualan (data buatan)

Olist tidak memiliki target. Sesuai studi kasus §4.2, dibuat target internal
simulasi dalam `data/target_penjualan.csv` dengan rumus bergulir:

```
target(m, k) = 1,05 × rata-rata(realisasi m−1, m−2, m−3; kategori k)
```

Target berlaku mulai April 2017, mencakup total dan per kategori (854 baris), dan
dinyatakan **simulasi akademik**, bukan rencana resmi perusahaan. Target YoY sengaja
tidak dipakai karena periode 2017 masih _ramp-up_ (Jan 2017 R$111,8 ribu vs Jan 2018
R$924,6 ribu, +727%), sehingga target YoY akan selalu terlampaui dan tidak berguna.

### 4.3 Keterbatasan sumber data yang memengaruhi analisis

| Keterbatasan                           | Dampak                                                                                   | Penanganan                                                 |
| -------------------------------------- | ---------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| Tidak ada COGS                         | Profit/margin tidak dapat dihitung; pertanyaan "profit terbesar" tidak terjawab langsung | Analisis memakai pendapatan dan ongkir; dinyatakan terbuka |
| Tidak ada nama produk                  | Peringkat produk tidak komunikatif                                                       | ID pendek + kategori; keputusan di level kategori          |
| Tidak ada data pemasaran, stok, biaya  | Sebab-akibat tidak dapat dipastikan; CAC/ROAS tidak terukur                              | Rekomendasi bersifat arah, bukan hitungan ROI              |
| Tidak ada data kredit                  | Risiko cicilan tidak terukur                                                             | Cicilan dianalisis dari sisi nilai transaksi saja          |
| Estimasi tiba berasal dari marketplace | On-time bergantung kualitas estimasi                                                     | Dibahas sebagai risiko definisi                            |

---

## 5. Model Data: Star Schema

### 5.1 Prinsip desain

Model dirancang **star schema** dengan empat tabel fakta pada grain berbeda dan
tujuh dimensi konform (dipakai bersama antarfakta). Kunci surrogat dipakai di setiap
dimensi; `order_id` disimpan di fakta untuk penelusuran.

| Tabel             | Tipe    | Grain                                         |   Baris |
| ----------------- | ------- | --------------------------------------------- | ------: |
| `fact_penjualan`  | Fakta   | 1 item dalam 1 pesanan                        | 112.650 |
| `fact_pesanan`    | Fakta   | 1 pesanan                                     |  99.441 |
| `fact_pembayaran` | Fakta   | 1 baris pembayaran (`payment_sequential`)     | 103.886 |
| `fact_ulasan`     | Fakta   | 1 ulasan per pesanan (`review_id`,`order_id`) |  99.224 |
| `dim_waktu`       | Dimensi | 1 tanggal (2016-01-01–2018-12-31)             |   1.096 |
| `dim_pelanggan`   | Dimensi | 1 `customer_unique_id`                        |  96.096 |
| `dim_produk`      | Dimensi | 1 produk                                      |  32.951 |
| `dim_seller`      | Dimensi | 1 seller                                      |   3.095 |
| `dim_lokasi`      | Dimensi | 1 kode pos 5 digit                            |  19.177 |
| `dim_pembayaran`  | Dimensi | 1 kombinasi tipe bayar × bucket cicilan       |       9 |
| `dim_status`      | Dimensi | 1 status pesanan                              |       8 |

![Diagram star schema](02_star_schema.png)

_Gambar 1. Diagram star schema: empat fakta, tujuh dimensi konform._

### 5.2 Alasan empat fakta, bukan satu

Satu fakta penjualan tidak dapat memuat pembayaran (banyak baris per pesanan) dan
ulasan (grain berbeda) tanpa menduplikasi nilai dan merusak agregasi. Pemisahan
fakta menjaga setiap grain bersih:

- **penjualan** menjawab pertanyaan kategori/produk/seller dan pendapatan;
- **pesanan** menyimpan status, tanggal, keterlambatan, dan skor ulasan rata-rata;
- **pembayaran** menjawab metode dan cicilan;
- **ulasan** menyimpan detail ulasan untuk analisis teks/opsional.

### 5.3 Kamus data ringkas

Kamus lengkap (nama kolom, tipe, deskripsi) ada di
`docs/02_star_schema_dan_kamus_data.md`. Kolom turunan kunci:

| Kolom                            | Tabel            | Definisi                                                   |
| -------------------------------- | ---------------- | ---------------------------------------------------------- |
| `hari_pengiriman`                | `fact_pesanan`   | Tanggal tiba − tanggal kirim (hari)                        |
| `selisih_estimasi_hari`          | `fact_pesanan`   | Tanggal tiba − estimasi tiba (hari; negatif = lebih cepat) |
| `is_terlambat`, `is_tepat_waktu` | `fact_pesanan`   | Berbasis tanggal kalender                                  |
| `skor_ulasan_rata`               | `fact_pesanan`   | Rata-rata skor bila pesanan punya >1 ulasan                |
| `installment_bucket`             | `dim_pembayaran` | 1x / 2–3x / 4–6x / 7–12x / >12x                            |
| `region`                         | `dim_lokasi`     | N / NE / CO / SE / S (pemetaan negara bagian Brasil)       |

---

## 6. Proses ETL dan Kualitas Data

### 6.1 Alur

Pipeline `etl/etl_pipeline.py` menjalankan **extract → transform → load → validasi**,
dilanjutkan `etl/build_marts.py` untuk 14 mart agregat. Keluaran disimpan di SQLite
(`data/warehouse.db`) dan `data/mart/*.csv`, dengan laporan validasi JSON.

### 6.2 Extract dan transform

Seluruh sembilan file dimuat dengan pandas; kolom tanggal diparse sebagai datetime
dan kode pos dipertahankan sebagai string 5 digit agar _leading zero_ tidak hilang.
Transformasi utama:

- **Dimensi:** `dim_waktu` date spine 1.096 hari; `dim_pelanggan` ber-grain
  `customer_unique_id` dengan lokasi dari pesanan terakhir; `dim_produk` menerjemahkan
  kategori (610 null → "Tanpa kategori"); `dim_lokasi` menggabungkan kode pos
  pelanggan, seller, dan geolocation dengan median koordinat dan modus kota/state;
  `dim_pembayaran` memuat 9 kombinasi teramati.
- **Fakta:** kolom turunan `hari_pengiriman`, `selisih_estimasi_hari`,
  `hari_terlambat`, `is_terlambat`, `is_tepat_waktu`, `max_cicilan`,
  `skor_ulasan_rata`, dan `is_multi_seller`.
- **Target:** dibuat dengan rumus bergulir 1,05 × rata-rata 3 bulan, dinormalisasi
  agar total kategori sama dengan total bulanan, dibulatkan ke R$1.000.

### 6.3 Validasi integritas

| Pemeriksaan                                                                        | Hasil                                                           |
| ---------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| Orphan foreign key (penjualan, pesanan, pembayaran, ulasan)                        | 0                                                               |
| Duplikat primary key dimensi                                                       | 0                                                               |
| Duplikat grain fakta (`order_id`,`order_item_id`; `order_id`,`payment_sequential`) | 0                                                               |
| Total pendapatan mart bulanan = kategori = wilayah = fakta                         | R$13.181.027,13 (identik)                                       |
| Jumlah baris fakta = baris sumber                                                  | item 112.650; pesanan 99.441; pembayaran 103.886; ulasan 99.224 |

Sebanyak 14 mart tervalidasi; contoh: `mart_penjualan_bulanan` 20 baris,
`mart_kategori_bulanan` 1.241 baris, `mart_rfm` 93.104 baris, `mart_kohort` 400
baris, `mart_seller` 2.945 seller (233 berflag).

### 6.4 Log pembersihan dan penanganan anomali

| Temuan                                                |                                              Jumlah | Penanganan                                                |
| ----------------------------------------------------- | --------------------------------------------------: | --------------------------------------------------------- |
| `review_id` dipakai beberapa pesanan                  |                           814 baris / 789 review_id | Grain komposit (`review_id`,`order_id`)                   |
| Pesanan tanpa item                                    |                                                 775 | Tetap di `fact_pesanan`; tidak dihitung sebagai penjualan |
| Tanggal tiba null                                     | 2.965 (8 di antaranya _delivered_ periode analisis) | Dikeluarkan dari KPI pengiriman                           |
| Produk tanpa kategori                                 |                                                 610 | "Tanpa kategori" (1,29% pendapatan)                       |
| Pesanan dengan >1 ulasan                              |                                                 547 | Skor dirata-ratakan                                       |
| Pembayaran ganda                                      |                                               2.961 | Grain `payment_sequential`; dijumlahkan per pesanan       |
| Pelanggan dengan beberapa pesanan pada timestamp sama |                                                 236 | Repeat rate dilaporkan dua definisi                       |
| Geolocation duplikat                                  |                   1.000.163 baris / 19.015 kode pos | Agregasi median + modus → 19.177 baris                    |

**Koreksi definisi on-time.** Verifikasi awal membandingkan timestamp tiba (mis.
14:32) dengan estimasi pukul 00:00, sehingga pesanan yang tiba pada tanggal estimasi
tetapi setelah tengah malam ikut dihitung terlambat. ETL menormalkan keduanya ke
tanggal kalender:

| Metrik                        | Definisi lama | Definisi benar |
| ----------------------------- | ------------: | -------------: |
| On-time rate                  |        91,87% |     **93,21%** |
| Pesanan terlambat             |         7.822 |      **6.532** |
| Skor ulasan pesanan terlambat |          2,57 |       **2,27** |
| AL on-time                    |        76,01% |     **78,59%** |

---

## 7. Hasil Analisis dan Visualisasi

Periode analisis Jan 2017–Agt 2018, basis pesanan _delivered_. Setiap grafik disertai
angka pendukung dan keputusan yang dipicu. Grafik dihasilkan oleh
`analysis/make_figures.py`.

### 7.1 Tren pendapatan dan jumlah pesanan per bulan (Visual #1)

![Tren pendapatan dan pesanan bulanan](visuals/01_tren_bulanan.png)

**Insight:** Pendapatan tumbuh kuat sepanjang 2017, memuncak November 2017, lalu
melambat pada Jun–Agt 2018.

**Bukti:** Jan 2017 R$111,8 ribu → Mei 2018 R$977,5 ribu (8,7×); puncak Nov 2017
R$987,8 ribu dengan 7.289 pesanan; Jun–Agt 2018 R$856,1 / 868,0 / 838,6 ribu; AOV
relatif stabil R$120–150.

**Rata-rata pendapatan bulanan per tahun:** 2017 (12 bulan) R$496.909; 2018
(Jan–Agt) R$902.266 — tahun berjalan sekitar 1,8× tahun sebelumnya. Karena dataset
tidak memuat 2014, pertanyaan tentang tahun dengan penjualan tertinggi dijawab
dengan perbandingan 2017 vs 2018 ini. Panel angka yang sama tersedia di dashboard
halaman Ringkasan Eksekutif.

**Interpretasi:** Pertumbuhan berasal dari ekspansi volume pesanan, bukan kenaikan
nilai keranjang. Pelemahan 2018 perlu dipisahkan antara faktor musim, habisnya
momentum promosi, dan kapasitas logistik. Dua panel dipakai (bukan dual-axis) agar
perbandingan tidak menyesatkan.

**Keputusan:** Siapkan stok dan kampanye Nov–Des; investigasi penurunan Jun–Agt 2018
sebelum menetapkan target semester berikutnya.

### 7.2 Kontribusi pendapatan per kategori (Visual #2)

![Kontribusi kategori](visuals/02_kategori.png)

**Insight:** Lima kategori menyumbang sekitar 40% pendapatan; Health & Beauty dan
Watches & Gifts memimpin.

**Bukti:** Health & Beauty R$1,23 juta (9,3%); Watches & Gifts R$1,16 juta (8,8%);
Bed, Bath & Table R$1,02 juta (7,8%); Sports & Leisure R$952,8 ribu (7,2%);
Computers Accessories R$888,1 ribu (6,7%); CR10 kategori 62,5%. Bed, Bath & Table
memimpin unit (10.945).

**Interpretasi:** Portofolio cukup terkonsentrasi sehingga gangguan pada lima
kategori teratas langsung terasa. Kategori besar belum tentu paling efisien; karena
margin tidak tersedia, prioritas memakai pendapatan dan ongkir.

**Keputusan:** Prioritaskan stok, kampanye, dan kualitas seller pada lima kategori
teratas; jaga ekor panjang sebagai pelengkap, bukan fokus anggaran.

### 7.3 Sebaran penjualan per wilayah (Visual #3)

![Sebaran wilayah](visuals/03_wilayah.png)

**Insight:** SP, RJ, dan MG menyumbang 63% pendapatan, dengan SP jauh di atas
wilayah lain.

**Bukti:** SP R$5,06 juta (38,4%, AOV R$125); RJ R$1,75 juta (13,3%, AOV R$142);
MG R$1,55 juta (11,8%, AOV R$137); BA AOV tertinggi R$152. Region Southeast 65,4%.

**Interpretasi:** SP adalah mesin volume dengan nilai per pesanan lebih rendah; RJ/MG
memberi nilai per pesanan lebih tinggi dan lebih terukur untuk ekspansi.

**Keputusan:** Pertahankan efisiensi logistik SP; uji kampanye kategori bernilai
tinggi di RJ/MG; perluas logistik ke region lain secara selektif.

### 7.4 Segmentasi pelanggan RFM (Visual #4)

![Segmentasi RFM](visuals/04_rfm.png)

**Insight:** Segmen bernilai tinggi sangat kecil; 62% pelanggan berada di _one-time
low value_ atau _hibernating_.

**Bukti:** 93.104 pelanggan aktif. One-time low value 39,7%; Hibernating 22,6%;
Reguler 19,2%; New/Potensial 15,5%. Champions + Loyal hanya 1,9% pelanggan (3,6%
pendapatan). Hibernating menyumbang 33,7% pendapatan; New/Potensial 29,3%.

**Interpretasi:** Basis pelanggan didominasi pembelian tunggal, tetapi nilai historis
pada segmen Hibernating besar dan dapat digali kembali — biasanya lebih murah
daripada akuisisi baru.

**Keputusan:** Prioritaskan win-back untuk Hibernating bernilai tinggi, program
loyalitas untuk Champions/Loyal, dan hindari belanja retensi pada one-time low value.

### 7.5 Retensi pelanggan per kohort (Visual #5)

![Retensi kohort](visuals/05_kohort.png)

**Insight:** Retensi kohort hampir nol setelah bulan pertama (<1%).

**Bukti:** Rata-rata M+1 0,45%, M+3 0,21%, M+6 0,18%. Kohort Jan 2017 berisi 718
pelanggan; hanya 2 kembali pada M+1 (0,28%). Kohort 2018 _right-censored_.

**Interpretasi:** Pelanggan hampir tidak pernah kembali dalam 12 bulan. Penyebabnya
bisa pengalaman pascabeli, tidak adanya alasan kembali, atau karakter marketplace
sekali beli; data tidak memuat kanal pemasaran sehingga atribusi tidak terukur.

**Keputusan:** Bangun program pascabeli dan jadikan retensi M+1 KPI utama; evaluasi
dampak per kohort, bukan hanya repeat rate total.

### 7.6 Keterlambatan pengiriman dan skor ulasan (Visual #6)

![Keterlambatan vs ulasan](visuals/06_keterlambatan_ulasan.png)

**Insight:** Keterlambatan 4–7 hari menurunkan skor ulasan dari 4,3 ke 2,1.

**Bukti:** Tepat waktu/lebih cepat: skor 4,31, ulasan ≤2 = 8,9%; terlambat 1–3 hari:
3,29 / 32,2%; 4–7 hari: 2,11 / 67,6%; 8–30 hari: 1,65 / 80,7%; >30 hari: 2,06 / 67,7%
(n=328).

**Interpretasi:** Hubungan kuat dan berjenjang; dampak terbesar muncul setelah 3
hari. Dengan on-time 93,2%, masih ada 6.532 pesanan terlambat pada periode ini.

**Keputusan:** Tetapkan SLA per wilayah, alarm operasional saat pesanan melewati
estimasi 3 hari, dan renegosiasi kurir di wilayah on-time rendah.

### 7.7 Peringkat dan kinerja seller (Visual #7)

![Kinerja seller](visuals/07_seller.png)

**Insight:** Sepuluh seller teratas menyumbang 13,3% pendapatan; tiga di antaranya
perlu pembinaan.

**Bukti:** 2.945 seller memiliki penjualan; 233 (7,9%) berflag. Seller teratas
R$226.988 (on-time 89,5%; ulasan 4,15; flag); seller `4a3ca931` R$196.882
(90,3%; 3,85; flag); seller `7c67e144` R$186.570 (90,9%; 3,50; flag). CR10 seller
13,3% — jauh lebih tersebar daripada kategori.

**Interpretasi:** Basis seller tersebar, tetapi beberapa seller besar berkinerja di
bawah ambang. Karena kontribusinya signifikan, pembinaan lebih berdampak daripada
pemutusan hubungan.

**Keputusan:** Jalankan program pembinaan untuk 233 seller berflag, diprioritaskan
menurut pendapatan; tunda sanksi seller kecil sampai sampel cukup.

### 7.8 Metode pembayaran dan cicilan (Visual #8)

![Metode pembayaran dan cicilan](visuals/08_pembayaran.png)

**Insight:** Credit card mendominasi 78% nilai dan 75% pesanan; separuh pesanan
memakai cicilan, dan cicilan panjang bernilai jauh lebih tinggi.

**Bukti:** Credit card 78,45% nilai; boleto 17,97%; voucher 2,23%; debit 1,35%.
Berdasarkan frekuensi pemakaian: credit card 75,31% pesanan, boleto 19,45%,
voucher 3,73%, debit 1,51% — urutan sama dengan pangsa nilai. Cicilan >1× =
51,45% pesanan. AOV per bucket: 1× R$120; 2–3× R$135; 4–6× R$182; 7–12× R$333;
lebih dari 12× R$416.

**Interpretasi:** Cicilan adalah tuas nilai transaksi, bukan sekadar alat bayar.
Namun data tidak memuat default/chargeback sehingga risiko kredit tidak terukur;
boleto tetap penting bagi pelanggan tanpa kartu.

**Keputusan:** Promosikan cicilan pada kategori bernilai tinggi (computers,
furniture), pertahankan boleto, dan pantau risiko di luar dataset.

### 7.9 Realisasi versus target (Visual #9)

![Realisasi vs target](visuals/09_target.png)

**Insight:** Lima dari delapan bulan 2018 berada di bawah target; rata-rata
pencapaian 97%.

**Bukti:** Pencapaian 2018: Jan 111,8%; Feb 89,5%; Mar 110,0%; Apr 102,8%; Mei
101,4%; Jun 84,2%; Jul 88,3%; Agt 88,6%. Target Jun R$1,017 juta — tertinggi —
sementara realisasi R$856,1 ribu.

**Interpretasi:** Target bergulir 3 bulan × 1,05 terlalu agresif saat momentum
melemah, atau memang ada penurunan permintaan. Pembedaan penyebab memerlukan data
kampanye/stok yang tidak tersedia.

**Keputusan:** Revisi target Jun–Agt atau jalankan kampanye pemulihan; gunakan
pencapaian target sebagai KPI manajemen bulanan.

### 7.10 Visual pendukung

| Visual                                                | Insight dan keputusan                                                                                                                                    |
| ----------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Produk terlaris (`10_produk.png`)                     | CR10 produk hanya 3,36% dari 32.081 produk — keputusan kurasi di level kategori, bukan per produk                                                        |
| Bauran kategori × wilayah (`11_wilayah_kategori.png`) | Tiap wilayah punya kategori dominan berbeda (SP Bed Bath 17%, RJ Watches 18%, MG Health & Beauty 18%) — alokasi stok dan kampanye lokal mengikuti bauran |
| SLA per wilayah (`12_sla_wilayah.png`)                | AL 78,6%, MA 82,5%, SE 84,7% vs PR 95,9%, SP 95,5%, MG 95,4% — renegosiasi AL/MA/SE, selidiki PI/CE/BA                                                   |
| Baru vs berulang (`13_baru_berulang.png`)             | Berulang = 3,0% pesanan, 2,7% pendapatan, AOV R$125 vs R$137 — retensi rendah sekaligus bernilai lebih rendah per transaksi                              |

---

## 8. Dashboard Interaktif

### 8.1 Arsitektur dan akses

Dashboard dibangun dengan **Streamlit** (`app/streamlit_app.py`) dan membaca
`data/warehouse_deploy.db` (versi 64 MB dari warehouse). Halaman dilindungi login
sebelum data dimuat (SHA-256 + salt, kredensial di `st.secrets`). Akses:

- **Lokal:** `python -m streamlit run app/streamlit_app.py` → `http://localhost:8501`
- **Publik (opsional):** Streamlit Community Cloud; prosedur di
  `PANDUAN_MENJALANKAN_DAN_DEPLOY.md`
- **Berkas:** aplikasi + database + tangkapan layar tiap halaman (di bawah)

### 8.2 Isi empat halaman

| Halaman             | Isi                                                                                                                                         | Visual wajib |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- | ------------ |
| Ringkasan Eksekutif | Enam kartu KPI + delta vs periode pembanding, rata-rata pendapatan bulanan per tahun, pencapaian target, tren pendapatan & pesanan, bullet target, peringatan dini wilayah/kategori | #1, #9       |
| Penjualan           | KPI penjualan & rasio ongkir, tren, kategori, wilayah, heatmap bauran kategori × wilayah, tabel 20 produk                                   | #2, #3       |
| Pelanggan           | KPI pelanggan, RFM (pangsa pelanggan & pendapatan + tabel), heatmap kohort, tabel baru vs berulang                                          | #4, #5       |
| Operasional         | KPI pengiriman, dua grafik keterlambatan–ulasan, peringkat + tabel seller, metode bayar & cicilan, tabel SLA wilayah                        | #6, #7, #8   |

Kesembilan visual wajib studi kasus tersedia di dashboard. Interaktivitas mencakup
filter global **periode, wilayah, dan kategori**, tooltip pada setiap grafik, serta
pemilihan halaman di sidebar. Tangkapan layar yang perlu disisipkan:

> **[Sisipkan `docs/screenshots/01_login.png` — halaman login]**
> **[Sisipkan `docs/screenshots/02_ringkasan_eksekutif.png` — Ringkasan Eksekutif]**
> **[Sisipkan `docs/screenshots/03_penjualan.png` — Penjualan]**
> **[Sisipkan `docs/screenshots/04_pelanggan.png` — Pelanggan]**
> **[Sisipkan `docs/screenshots/05_operasional.png` — Operasional]**

### 8.3 Kaidah penyajian

Setiap grafik berjudul pesan yang dihitung dari data terfilter (mis. "Pendapatan
turun 3,4% di Agt 2018; puncak Mei 2018"), bersatuan eksplisit (R$, %, hari, skor),
berwarna konsisten (biru = realisasi/utama, oranye = target/peringatan), tanpa grafik
3D, dan diikuti satu kalimat interpretasi serta arah keputusan. Judul dinamis
menghindari klaim statis yang bisa salah saat filter diubah.

### 8.4 Penyegaran data dan pengujian

Penyegaran bersifat **manual**: jalankan `etl/etl_pipeline.py` → `etl/build_marts.py`
→ `etl/make_deploy_db.py`. Waktu pembaruan terakhir ditampilkan di sidebar
("Data diperbarui: …") berdasarkan mtime file warehouse.

Pengujian terprogram dengan `streamlit.testing.v1.AppTest`: login, empat halaman,
filter periode/wilayah/kategori, serta kasus tepi (satu bulan, satu kategori sempit,
satu wilayah, kuartal 2017) — **0 exception**.

---

## 9. Rekomendasi Keputusan

Lima rekomendasi disusun dengan format studi kasus §8: temuan, keputusan, dampak,
dan indikator keberhasilan.

### 9.1 Program pascabeli untuk pembelian kedua

| Komponen  | Isi                                                                                                          |
| --------- | ------------------------------------------------------------------------------------------------------------ |
| Temuan    | Repeat rate 2,7–3,0%; retensi M+1 0,45% dan M+3 0,21%; pendapatan berulang 2,7% dengan AOV R$125 vs R$137    |
| Keputusan | Program pascabeli terstruktur: voucher pembelian kedua, rekomendasi kategori, alur onboarding email/WhatsApp |
| Dampak    | Meningkatkan pembelian kedua dan pendapatan berulang tanpa menambah biaya akuisisi                           |
| Indikator | Retensi M+1 ≥2%; porsi pendapatan berulang ≥10% dalam 6 bulan                                                |

### 9.2 Renegosiasi SLA logistik per wilayah

| Komponen  | Isi                                                                                                                    |
| --------- | ---------------------------------------------------------------------------------------------------------------------- |
| Temuan    | On-time 93,2%, tetapi AL 78,6%, MA 82,5%, SE 84,7%; keterlambatan 4–7 hari menurunkan skor ke 2,11 dan 67,6% ulasan ≤2 |
| Keputusan | Renegosiasi SLA kurir di AL/MA/SE; alarm operasional saat melewati estimasi 3 hari; audit gudang/kurir                 |
| Dampak    | Mengurangi keterlambatan dan ulasan rendah di wilayah prioritas                                                        |
| Indikator | On-time AL/MA/SE ≥90%; ulasan ≤2 turun dari 12,8% ke ≤10%                                                              |

### 9.3 Revisi target dan kampanye pemulihan

| Komponen  | Isi                                                                                                                                          |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| Temuan    | 5 dari 8 bulan 2018 di bawah target; Jun–Agt 84–89%; rata-rata pencapaian 97,1%                                                              |
| Keputusan | Revisi target bergulir; kampanye pemulihan berbasis kategori unggulan (Health & Beauty, Watches & Gifts, Bed Bath & Table) dan wilayah RJ/MG |
| Dampak    | Target lebih realistis dan momentum pendapatan pulih                                                                                         |
| Indikator | Pencapaian target ≥100% tiga bulan berturut-turut                                                                                            |

### 9.4 Pembinaan seller berflag

| Komponen  | Isi                                                                                                              |
| --------- | ---------------------------------------------------------------------------------------------------------------- |
| Temuan    | 233 dari 2.945 seller (7,9%) berflag; tiga di antaranya masuk 10 seller teratas dengan pendapatan R$187–227 ribu |
| Keputusan | Program pembinaan berprioritas pendapatan; pendampingan on-time dan kualitas; sanksi ditunda untuk seller kecil  |
| Dampak    | Memperbaiki on-time dan ulasan pada seller besar yang menyumbang pendapatan signifikan                           |
| Indikator | Seller berflag turun 30%; on-time seller teratas ≥95%                                                            |

### 9.5 Promosi cicilan pada kategori bernilai tinggi

| Komponen  | Isi                                                                                                       |
| --------- | --------------------------------------------------------------------------------------------------------- |
| Temuan    | 51,4% pesanan memakai cicilan; AOV 7–12× R$333 vs 1× R$120; credit card 78,5% nilai                       |
| Keputusan | Promosikan cicilan pada computers dan furniture; pertahankan boleto; pantau risiko kredit di luar dataset |
| Dampak    | Menaikkan AOV tanpa harus menaikkan volume pesanan                                                        |
| Indikator | AOV kategori sasaran +10%; porsi pesanan bercicilan ≥55%                                                  |

**Urutan pelaksanaan usulan:** 0–3 bulan — alarm SLA dan pembinaan seller teratas
(murah, berdampak cepat); 3–6 bulan — program pascabeli dan revisi target; 6–12
bulan — promosi cicilan dan ekspansi wilayah terukur. Setiap inisiatif diukur dengan
indikator di atas agar keputusan berikutnya berbasis bukti.

---

## 10. Keterbatasan

1. **Profit tidak dapat dihitung** karena tidak ada COGS; pertanyaan studi kasus
   tentang profit tidak terjawab langsung. Analisis memakai pendapatan dan ongkir.
2. **Tidak ada nama produk**; peringkat produk memakai ID pendek dan kategori.
3. **Tidak ada data pemasaran, stok, dan biaya**, sehingga hubungan sebab-akibat
   tidak dapat dipastikan dan rekomendasi bersifat arah, bukan ROI.
4. **Tidak ada data kredit** (default/chargeback), sehingga risiko cicilan tidak
   terukur.
5. **Kohort 2018 right-censored**; retensi jangka panjang belum teramati.
6. **On-time bergantung kualitas estimasi** marketplace; koreksi tanggal kalender
   sudah dilakukan, tetapi estimasi yang terlalu longgar dapat menutupi keterlambatan.
7. **RFM memakai snapshot** 31 Agt 2018 dan aturan F khusus karena distribusi sangat
   miring; segmen sensitif terhadap panjang periode filter.
8. **Target adalah simulasi akademik**, bukan rencana resmi; visual target diberi
   label "target simulasi".
9. **Periode 2016 dan Sep–Okt 2018 tidak dianalisis** karena data tipis/terpotong.

---

## 11. Penutup

Siklus BI pada proyek ini menghasilkan satu kebenaran angka yang konsisten dari
sumber sampai dashboard: pendapatan R$13.181.027 pada 96.211 pesanan _delivered_,
dengan empat masalah yang saling terkait — retensi rendah, keterlambatan yang
merusak ulasan, target yang meleset, dan konsentrasi wilayah/kategori. Dashboard
empat halaman membuat masalah tersebut dapat dipantau direksi dalam satu tampilan
dan setiap grafik diarahkan pada keputusan. Langkah berikutnya adalah mengeksekusi
lima rekomendasi dengan indikator yang sudah ditetapkan, lalu memperbarui warehouse
secara berkala agar keputusan berikutnya tetap berbasis data terbaru.

---

## Lampiran A — Struktur Repositori dan Cara Menjalankan

```
TA-BI/
├── datasets/                  # 9 CSV Olist
├── etl/etl_pipeline.py        # extract-transform-load + validasi
├── etl/build_marts.py         # 14 mart agregat
├── etl/make_deploy_db.py      # DB ramping untuk deploy
├── data/warehouse.db          # warehouse SQLite
├── analysis/make_figures.py   # 13 gambar analisis
├── app/                       # dashboard Streamlit + auth
├── docs/                      # dokumen Tahap 1–5 + laporan ini
└── requirements.txt
```

```bash
source .venv/bin/activate
python -I etl/etl_pipeline.py
python -I etl/build_marts.py
python -I etl/make_deploy_db.py
python analysis/make_figures.py
python -m streamlit run app/streamlit_app.py
```

Panduan lengkap (termasuk deploy): `PANDUAN_MENJALANKAN_DAN_DEPLOY.md`.
