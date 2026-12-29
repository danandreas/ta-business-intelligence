# Tahap 1 — Analisis Kebutuhan Informasi dan KPI

**Proyek:** Analisis Kinerja Penjualan dan Retensi Pelanggan E-Commerce Berbasis Data Warehouse dan Dashboard Interaktif (kasus Nusa Market / dataset Olist)
**Dokumen:** Draft untuk bagian "Kebutuhan Informasi dan KPI" pada laporan
**Periode analisis:** 1 Januari 2017 – 31 Agustus 2018 (20 bulan penuh)
**Status:** Desain awal; angka baseline sudah diverifikasi dari dataset

---

## 0. Ruang Lingkup dan Konvensi

| Hal | Keputusan | Alasan |
|---|---|---|
| Periode | Jan 2017 – Agt 2018 | 2016 < 400 pesanan/bulan (masih ramp-up); Sep–Okt 2018 terpotong |
| Populasi KPI penjualan | `order_status = delivered` | Hanya pesanan terealisasi; menghindari canceled/unavailable |
| Basis waktu | `order_purchase_timestamp` | Konsisten untuk tren, kategori, wilayah, kohort |
| Mata uang | Real Brasil (R$) | Tidak dikonversi ke rupiah tanpa sumber kurs |
| Identitas pelanggan | `customer_unique_id` untuk pelanggan unik; `customer_id` hanya unik per pesanan | Menghindari salah hitung jumlah pelanggan |
| Pendapatan (Revenue) | `SUM(order_items.price)` | Nilai barang; **tidak** termasuk ongkir |
| GMV / Nilai Transaksi | `SUM(order_payments.payment_value)` per pesanan | Termasuk ongkir dan voucher; dipakai khusus analisis pembayaran |
| Profit | **Tidak dihitung** | Dataset tidak memiliki COGS/harga pokok (lihat §6) |

> Aturan penting: **Revenue ≠ GMV ≠ payment_value per baris.** Satu pesanan dapat memiliki beberapa baris pembayaran (`payment_sequential`), sehingga nilai pembayaran harus dijumlahkan per `order_id` terlebih dahulu sebelum diagregasi.

---

## 1. Peta Masalah Bisnis → Kebutuhan Informasi → KPI → Keputusan

| # | Masalah / pertanyaan manajemen | Kebutuhan informasi | KPI utama | Keputusan yang didukung |
|---|---|---|---|---|
| 1 | Kategori, wilayah, dan periode mana yang menyumbang pendapatan terbesar dan mana yang menurun? | Tren bulanan, peringkat kategori, peringkat negara bagian, pertumbuhan YoY | S1, S2, S5, S6, S7, S8 | Alokasi stok, anggaran promosi, prioritas kategori |
| 2 | Seberapa besar pelanggan yang kembali membeli, dan segmen mana yang paling bernilai? | Repeat rate, frekuensi, RFM, retensi kohort, porsi pendapatan pelanggan lama | C1–C6 | Program loyalitas, target retensi, alokasi CRM |
| 3 | Apakah keterlambatan pengiriman berhubungan dengan skor ulasan? | On-time rate, hari keterlambatan, skor ulasan per bucket keterlambatan | O1–O5, D1 | Renegosiasi SLA logistik, prioritas perbaikan wilayah |
| 4 | Seller mana yang berkinerja baik dan mana yang perlu dibina? | Scorecard seller: pendapatan, pesanan, on-time, ulasan, pembatalan | O6 | Pembinaan, evaluasi, atau pemutusan seller |
| 5 | Metode pembayaran dan cicilan apa yang dominan, dan pengaruhnya terhadap nilai transaksi? | Pangsa nilai bayar per metode, distribusi cicilan, AOV per bucket cicilan | O8, O9 | Kebijakan promosi cicilan dan metode bayar |
| 6 | Apakah kinerja bulan ini sesuai rencana? | Realisasi bulanan vs target per kategori | S10 | Koreksi target, kampanye pemulihan |
| 7 | Produk apa yang paling tinggi penjualannya, dan apakah penjualan bergantung pada sedikit produk? | Peringkat produk menurut unit dan pendapatan; konsentrasi 10 produk teratas | S12 | Kurasi produk unggulan; fokus keputusan pada kategori karena long tail |
| 8 | Daerah mana yang paling banyak membeli, dan produk apa yang dibeli di sana? | Pendapatan/pesanan per negara bagian; bauran kategori per wilayah | S14, S7 | Kampanye, stok, dan promosi per wilayah |
| 9 | Bagaimana perbandingan pelanggan baru dan pelanggan yang membeli ulang? | Jumlah/porsi pesanan dan pendapatan, serta AOV tiap kelompok | C7, C6 | Program akuisisi vs retensi |
| 10 | Wilayah mana yang perlu renegosiasi SLA logistik? | On-time rate, hari terlambat, dan skor ulasan per negara bagian | O10, O1, O2 | Renegosiasi SLA per wilayah |

---

## 2. Kamus KPI

Semua target di kolom "Arah/target usulan" adalah **usulan manajemen**, bukan angka resmi perusahaan. Baseline dihitung pada periode Jan 2017–Agt 2018.

**Total 31 KPI** (14 penjualan, 7 pelanggan, 10 operasional) + 1 metrik diagnostik.

### 2.1 Kinerja Penjualan

| ID | KPI | Definisi & rumus | Sumber data | Arah/target usulan |
|---|---|---|---|---|
| S1 | Pendapatan (Revenue) | `SUM(price)` item pada pesanan delivered, per bulan pembelian | `order_items.price`, `orders` | Monitoring |
| S2 | Jumlah pesanan | `COUNT(DISTINCT order_id)` pesanan delivered | `orders` | Monitoring |
| S3 | Average Order Value (AOV) | S1 ÷ S2 (nilai barang per pesanan) | turunan | ≥ R$140 (baseline R$137) |
| S4 | GMV | `SUM(payment_value)` per pesanan delivered (termasuk ongkir) | `order_payments` | Monitoring |
| S5 | Pertumbuhan MoM | `(S1_t − S1_t−1) ÷ S1_t−1 × 100%` | turunan | ≥ 0% |
| S6 | Pertumbuhan YoY | `(S1_bulan_ini − S1_bulan_sama_tahun_lalu) ÷ S1_tahun_lalu × 100%` | turunan | ≥ 0% (hanya valid Jan–Agt 2018) |
| S7 | Pangsa kategori | Pendapatan kategori ÷ total pendapatan × 100% | `products.product_category_name` + translation | Monitoring |
| S8 | Konsentrasi 10 kategori (CR10) | Pendapatan 10 kategori teratas ÷ total × 100% | turunan | Monitoring (Pareto) |
| S9 | Konsentrasi 10 seller | Pendapatan 10 seller teratas ÷ total × 100% | `order_items.seller_id` | Monitoring (risiko ketergantungan) |
| S10 | Realisasi vs target | Realisasi bulanan ÷ target bulanan × 100% | file target (§5) | ≥ 100% |
| S11 | Rasio ongkir | `SUM(freight_value) ÷ (SUM(price) + SUM(freight_value))` | `order_items` | ≤ 14% (baseline 14,3%) |
| S12 | Peringkat produk | Top 10 produk menurut pendapatan **dan** unit; CR10 produk = pendapatan 10 produk teratas ÷ total | `order_items` + `products` | Monitoring; long tail (CR10 3,4%) → keputusan di level kategori |
| S13 | Rata-rata pendapatan bulanan per tahun | Total pendapatan tahun ÷ jumlah bulan lengkap pada tahun itu | turunan | Tahun berjalan > tahun sebelumnya |
| S14 | Pangsa wilayah | Pendapatan negara bagian ÷ total pendapatan × 100% | `customers.customer_state` | Monitoring; wilayah prioritas ekspansi |

### 2.2 Pelanggan dan Retensi

| ID | KPI | Definisi & rumus | Sumber data | Arah/target usulan |
|---|---|---|---|---|
| C1 | Pelanggan aktif | `COUNT(DISTINCT customer_unique_id)` dengan ≥1 pesanan delivered pada periode | `customers`, `orders` | Monitoring |
| C2 | Repeat purchase rate | Pelanggan dengan ≥2 pesanan delivered ÷ pelanggan aktif × 100% | turunan | ≥ 10% (baseline 3,0%) |
| C3 | Frekuensi pembelian | Jumlah pesanan delivered ÷ pelanggan aktif | turunan | ≥ 1,2 (baseline 1,03) |
| C4 | Segmentasi RFM | R = hari sejak pembelian terakhir (snapshot 31 Agt 2018); F = jumlah pesanan; M = total pendapatan. Skor 1–5; F memakai aturan 1 / 2 / ≥3 karena >95% pelanggan hanya 1 pesanan | turunan | Segmentasi untuk program loyalitas |
| C5 | Retensi kohort | Kohort = bulan pembelian pertama. Retensi M+n = pelanggan kohort yang membeli lagi pada bulan ke-n ÷ ukuran kohort | turunan | ≥ 5% pada M+3 (aspiratif) |
| C6 | Porsi pendapatan pelanggan lama | Pendapatan dari pelanggan yang sudah pernah membeli sebelumnya ÷ total pendapatan | turunan | ≥ 20% (aspiratif) |
| C7 | Pelanggan baru vs berulang | Per bulan: pelanggan dengan pembelian pertama vs pernah membeli sebelumnya; hitung jumlah, porsi pesanan/pendapatan, dan AOV masing-masing | turunan | Porsi pendapatan berulang ≥ 20% (aspiratif; baseline 2,7%) |

**Definisi repeat yang dipakai:** pesanan berbeda (`order_id`) **dan** peristiwa pembelian berbeda (timestamp unik). Dua definisi dilaporkan karena 236 pelanggan memiliki beberapa pesanan pada timestamp yang sama; angka konservatif (peristiwa pembelian) menjadi headline.

**Aturan RFM (karena distribusi F sangat miring):**

| Segmen | Aturan |
|---|---|
| Champions | F ≥ 2, R tinggi, M tinggi |
| Loyal | F ≥ 2, M menengah/tinggi, R tidak terlalu rendah |
| New / Potensial | F = 1, R tinggi, M tinggi |
| One-time low value | F = 1, R tinggi/sedang, M rendah |
| At risk | F ≥ 2, R rendah |
| Hibernating / Lost | F = 1, R rendah, M rendah |

### 2.3 Operasional, Seller, dan Pembayaran

| ID | KPI | Definisi & rumus | Sumber data | Arah/target usulan |
|---|---|---|---|---|
| O1 | On-time delivery rate | Pesanan delivered dengan tanggal tiba ≤ tanggal estimasi (perbandingan **tanggal kalender**) ÷ pesanan delivered yang memiliki kedua tanggal × 100% | `orders` | ≥ 95% (baseline 93,2%) |
| O2 | Rata-rata hari keterlambatan | `MEAN(actual − estimated)` hanya untuk pesanan terlambat (selisih > 0) | `orders` | ≤ 7 hari (baseline 10,6) |
| O3 | Rata-rata deviasi estimasi | `MEAN(actual − estimated)` seluruh pesanan delivered; negatif = lebih cepat dari estimasi | `orders` | ≤ 0 hari (baseline −11,8) |
| O4 | Rata-rata skor ulasan | Rata-rata `review_score` per pesanan (jika >1 ulasan, dirata-ratakan) | `order_reviews` | ≥ 4,3 (baseline 4,16) |
| O5 | Porsi ulasan rendah | Pesanan dengan skor ≤ 2 ÷ pesanan berulasan × 100% | `order_reviews` | ≤ 10% (baseline 12,7%) |
| O6 | Scorecard seller | Per seller: pendapatan, pesanan, on-time rate, rata-rata ulasan, cancellation rate. Flag "perlu pembinaan" bila ≥30 pesanan dan (on-time < 90% atau ulasan < 4,0) | `order_items`, `orders`, `order_reviews` | ≥ 90% seller aktif sehat |
| O7 | Cancellation rate | (canceled + unavailable) ÷ seluruh pesanan × 100% | `orders` | ≤ 1% (baseline 1,19%) |
| O8 | Pangsa metode pembayaran | `SUM(payment_value)` per `payment_type` ÷ total GMV × 100% (eksklusif, berjumlah 100%) | `order_payments` | Monitoring |
| O9 | Cicilan & AOV per bucket | Bucket = maksimum `payment_installments` per pesanan: 1x, 2–3x, 4–6x, 7–12x, >12x. Hitung porsi pesanan dan AOV tiap bucket | `order_payments` | Monitoring |
| O10 | Kinerja SLA per wilayah | Per negara bagian: on-time rate, rata-rata hari terlambat, rata-rata skor ulasan; tampilkan wilayah dengan ≥300 pesanan | `orders`, `customers`, `order_reviews` | On-time ≥95% di semua wilayah; wilayah <85% masuk daftar renegosiasi |

### 2.4 Metrik diagnostik (bukan KPI kartu)

| ID | Metrik | Definisi | Kegunaan |
|---|---|---|---|
| D1 | Hubungan keterlambatan–ulasan | Rata-rata skor ulasan per bucket keterlambatan: ≤ −7, −7…0, 1–3, 4–7, 8–30, >30 hari | Dasar visual #6 dan rekomendasi SLA |

---

## 3. Data yang Disajikan per Halaman Dashboard

### Halaman 1 — Ringkasan Eksekutif

| Elemen | Isi |
|---|---|
| Kartu KPI | Pendapatan (S1) + MoM/YoY, Pesanan (S2), AOV (S3), Repeat rate (C2), On-time rate (O1), Skor ulasan (O4) |
| Perbandingan periode | Kartu dengan delta vs bulan sebelumnya dan vs bulan sama tahun lalu |
| Visual #1 | Tren pendapatan dan jumlah pesanan bulanan (line, dual axis) |
| Visual #9 | Realisasi vs target bulanan (bullet chart) + persentase pencapaian |
| Panel peringatan | 3 wilayah dengan on-time terendah; 3 kategori dengan penurunan YoY terbesar |

### Halaman 2 — Penjualan

| Elemen | Isi |
|---|---|
| Visual #1 (besar) | Tren pendapatan, pesanan, dan AOV bulanan; filter periode |
| Visual #2 | Kontribusi pendapatan per kategori (bar terurut + treemap opsional) |
| Visual #3 | Sebaran penjualan per negara bagian (choropleth atau bar) |
| Tabel pendukung | Top 10 kategori dan top 10 seller menurut pendapatan, lengkap dengan MoM/YoY |
| Tabel produk | Top 10 produk menurut pendapatan dan unit; tampilkan ID pendek + kategori (nama produk tidak tersedia) |
| Matriks wilayah × kategori | 3 kategori teratas per negara bagian; dasar kampanye lokal |
| Filter | Periode, negara bagian, kategori |

### Halaman 3 — Pelanggan

| Elemen | Isi |
|---|---|
| Kartu | Pelanggan aktif (C1), repeat rate (C2), frekuensi (C3), porsi pendapatan pelanggan lama (C6) |
| Visual #4 | RFM: scatter Recency vs Monetary, warna = segmen; tabel jumlah pelanggan dan pendapatan per segmen |
| Visual #5 | Heatmap retensi kohort (baris = kohort bulan pertama, kolom = M+0…M+n) |
| Visual pendukung | Stacked bar pelanggan baru vs berulang per bulan + tabel perbandingan AOV kedua kelompok |
| Tabel pendukung | Segmen pelanggan: jumlah, pendapatan, AOV, recency median |

### Halaman 4 — Operasional

| Elemen | Isi |
|---|---|
| Kartu | On-time rate (O1), rata-rata keterlambatan (O2), porsi ulasan rendah (O5), cancellation rate (O7) |
| Visual #6 | Boxplot/bar skor ulasan per bucket keterlambatan (D1) |
| Visual #7 | Peringkat seller: bar pendapatan + tabel indikator (on-time, ulasan, pembatalan) dengan flag pembinaan |
| Visual #8 | Komposisi metode pembayaran (donut) dan distribusi cicilan (stacked bar) + AOV per bucket |
| Visual tambahan | Peta/tabel SLA per negara bagian: on-time rate, rata-rata hari terlambat, skor ulasan; sorot 5 wilayah terburuk |
| Filter | Periode, negara bagian, kategori, seller |

**Pemetaan 9 visual wajib:** #1 halaman 1–2, #2 halaman 2, #3 halaman 2, #4 halaman 3, #5 halaman 3, #6 halaman 4, #7 halaman 4, #8 halaman 4, #9 halaman 1.

**Aturan penyajian:** setiap grafik diberi judul yang menyatakan insight (bukan sekadar nama variabel), satuan eksplisit (R$, pesanan, hari, %), warna konsisten antargrafik, tanpa grafik 3D, dan disertai satu kalimat interpretasi.

---

## 4. Kebutuhan Dimensi dan Filter

| Dimensi | Atribut minimum | Sumber |
|---|---|---|
| Waktu | tanggal, hari, minggu, bulan, kuartal, tahun, nama bulan, akhir pekan | `orders.order_purchase_timestamp` |
| Pelanggan | `customer_unique_id`, `customer_id`, kota, negara bagian, kode pos | `customers` |
| Produk | `product_id` (hash), kategori Portugis, kategori Inggris, berat, dimensi; **nama produk tidak tersedia** | `products` + translation |
| Seller | `seller_id`, kota, negara bagian, kode pos | `sellers` |
| Lokasi | kode pos, kota, negara bagian, region, lat/lng | `customers`, `sellers`, `geolocation` (agregasi) |
| Pembayaran | tipe pembayaran, bucket cicilan | `order_payments` |
| Status | status pesanan | `orders` |

**Filter minimal dashboard:** periode, wilayah (negara bagian), kategori.
**Filter tambahan:** seller, metode pembayaran, bucket cicilan.
**Drill-down:** negara bagian → kota; kategori → produk (opsional, kartu produk sangat banyak).

**Catatan identitas:** `customer_id` di Olist unik per pesanan; pelanggan sebenarnya dihitung dengan `customer_unique_id`. Ada 236 pelanggan dengan beberapa pesanan pada timestamp yang sama — untuk retensi, hitung peristiwa pembelian (timestamp unik), bukan per `order_id`.

**Catatan untuk Tahap 2 (star schema):**
- Fakta penjualan berbutir **satu baris per item pesanan**, sedangkan pembayaran, ulasan, dan tanggal pengiriman berbutir **pesanan**. Karena itu pembayaran sebaiknya menjadi **fact terpisah** (butir `payment_sequential`) atau bridge, bukan kolom di fakta penjualan — agar tidak terjadi duplikasi nilai saat join.
- Ulasan dan metrik pengiriman dapat ditempatkan pada fact header pesanan atau dimensi pesanan (degenerate dimension), bukan diulang per item.

---

## 5. Sumber Pendukung Wajib: Target Penjualan (Data Buatan)

Dataset Olist tidak memiliki target. Sesuai `case.docx` §4.2, dibuat **target internal simulasi** dalam CSV.

**Rumus target bergulir (rolling target):**

```
target(m, k) = 1,05 × rata-rata(realisasi(m−3, k), realisasi(m−2, k), realisasi(m−1, k))
```

- `m` = bulan, `k` = kategori; berlaku mulai April 2017 (butuh 3 bulan histori). Jan–Mar 2017 = kosong.
- Target total bulanan dihitung dari total pendapatan; target kategori dinormalisasi agar jumlahnya sama dengan target total.
- Pembulatan ke R$1.000 terdekat.
- Nilai 1,05 = asumsi target pertumbuhan 5% di atas rata-rata 3 bulan sebelumnya.

**Mengapa bukan target YoY:** periode 2017 masih ramp-up. Jan 2017 Rp111,8 ribu vs Jan 2018 Rp924,6 ribu (**+727%**), sehingga target “tahun lalu × 1,15” akan selalu terlampaui dan tidak berguna untuk pengambilan keputusan. Target bergulir menghasilkan pencapaian yang bervariasi (mis. Jun–Agt 2018 sekitar 84–89%), sehingga dashboard benar-benar memicu tindakan.

**Skema file `target_penjualan.csv`:**

| Kolom | Tipe | Keterangan |
|---|---|---|
| `periode` | teks `YYYY-MM` | Bulan target |
| `kategori` | teks | Nama kategori Inggris; `ALL` untuk total |
| `target_revenue` | desimal | Target pendapatan (R$) |
| `metode` | teks | `rolling_3m_x1.05` |
| `versi` | teks | Tanggal pembuatan file |

**Pengungkapan wajib di laporan:** target adalah simulasi akademik berbasis histori, bukan rencana resmi Nusa Market. Visual #9 harus mencantumkan label "target simulasi".

---

## 6. Keterbatasan Data yang Memengaruhi KPI

| Keterbatasan | Dampak | Penanganan |
|---|---|---|
| Tidak ada COGS/harga pokok | **Profit dan margin tidak dapat dihitung**; rumusan masalah "profit terbesar" tidak dapat dijawab langsung | Laporkan pendapatan dan beban ongkir; jika terpaksa, gunakan skenario margin asumsi yang diberi label jelas — jangan menyebutnya profit aktual |
| `customer_unique_id` jarang berulang | Repeat rate hanya 3,0%; kohort hampir kosong | Laporkan apa adanya sebagai temuan utama; jangan “memperbaiki” dengan mengarang pelanggan |
| Data 2016 sangat tipis | Tren 2016 menyesatkan | Mulai analisis Jan 2017 |
| Sep–Okt 2018 terpotong | Penurunan di ujung grafik artefak, bukan kinerja | Potong di Agt 2018; beri catatan pada grafik |
| Pembayaran bisa multi-metode | Pangsa per pesanan bisa berjumlah >100% | Gunakan pangsa **nilai bayar** (eksklusif) |
| 1,29% pendapatan tanpa kategori produk | Kategori "tanpa kategori" bisa masuk top 10 | Kelompokkan sebagai "Tanpa kategori" dan beri catatan |
| Geolocation ~1 juta baris, duplikat kode pos | Peta bisa bias | Agregasi per kode pos/negara bagian; peta pada level negara bagian |
| Tidak ada data pemasaran, stok, dan biaya | CAC, ROAS, perputaran stok tidak dapat dihitung | Nyatakan sebagai keterbatasan; rekomendasi bersifat arah, bukan hitungan ROI |
| Ulasan 99,3% tercakup | 0,7% pesanan tanpa skor | Kecualikan dari KPI ulasan, laporkan cakupan |
| Tidak ada data 2014 | Pertanyaan "penjualan tertinggi tahun 2014" tidak dapat dijawab | Ganti dengan perbandingan 2017 vs 2018 (8 bulan) dan bulan puncak |
| Tidak ada nama produk | Peringkat produk sulit dibaca manajer | Tampilkan ID pendek + kategori; utamakan analisis kategori |
| Long tail: 32.081 produk, CR10 hanya 3,4% | Peringkat produk per item tidak stabil | Keputusan pada level kategori; produk unggulan hanya contoh |
| 236 pelanggan punya beberapa pesanan pada timestamp sama | Repeat rate bisa overstated bila memakai `order_id` | Laporkan 3,0% (order_id) dan 2,7% (peristiwa pembelian); headline 2,7% |

---

## 7. Baseline Angka (Hasil Verifikasi Dataset)

Periode Jan 2017 – Agt 2018, pesanan delivered kecuali dinyatakan lain.

| Metrik | Nilai |
|---|---|
| Pesanan (semua status) | 99.092 |
| Pesanan delivered | 96.211 (97,1%) |
| Pendapatan (price) | R$13.181.027 |
| Ongkos kirim | R$2.192.093 (14,3% dari price + freight) |
| GMV (payment_value) | R$15.375.875 |
| AOV (price) | R$137,00 |
| Pelanggan unik | 93.104 |
| Pelanggan repeat | 2.789 (3,0%) per `order_id`; 2.553 (2,7%) per peristiwa pembelian |
| Frekuensi pembelian | 1,03 pesanan/pelanggan |
| On-time rate | 93,21% (6.532 terlambat dari 96.203) |
| Rata-rata keterlambatan (pesanan terlambat) | 10,6 hari |
| Rata-rata deviasi estimasi (semua) | −11,8 hari (lebih cepat) |
| Cakupan ulasan | 99,33% |
| Rata-rata skor ulasan | 4,16 |
| Ulasan rendah (≤2) | 12,76% |
| Skor ulasan: tepat waktu vs terlambat | 4,29 vs 2,27 |
| Cancellation rate (canceled + unavailable) | 1,19% |
| Metode bayar (pangsa nilai) | credit card 78,45%; boleto 17,97%; voucher 2,23%; debit 1,35% |
| Cicilan (pangsa pesanan) | 1x 48,55%; 2–3x 22,97%; 4–6x 16,30%; 7–12x 11,99%; >12x 0,19% |
| AOV per bucket cicilan | 1x R$120; 2–3x R$135; 4–6x R$182; 7–12x R$333; >12x R$416 |
| Puncak pendapatan | Nov 2017: R$987.765 (Black Friday) |

### 7.1 Baseline KPI Tambahan (Produk, Wilayah, Pelanggan Baru vs Berulang)

**Rata-rata pendapatan bulanan per tahun**

| Tahun | Bulan lengkap | Total pendapatan | Rata-rata per bulan |
|---|---|---|---|
| 2017 | 12 | R$5.962.902 | R$496.909 |
| 2018 (Jan–Agt) | 8 | R$7.218.125 | R$902.266 |

Catatan: 2016 dan Sep–Okt 2018 tidak dipakai (data tipis/terpotong). Karena itu pertanyaan "tahun 2014" diarahkan menjadi perbandingan 2017 vs 2018.

**Produk dan kategori**

| Ukuran | Nilai |
|---|---|
| Jumlah produk unik | 32.081 |
| CR10 produk (pangsa pendapatan 10 produk teratas) | 3,36% — sangat long tail |
| Top produk (pendapatan) | `bb50f2e2` health_beauty R$63.560; `6cdd5384` health_beauty R$53.652; `d6160fb7` computers R$45.949 |
| Top produk (unit) | `aca2eb7d` furniture_decor 520; `422879e1` garden_tools 484; `99a4788c` bed_bath_table 477 |

| Kategori | Pangsa pendapatan | Unit |
|---|---|---|
| health_beauty | 9,0% | 9.422 |
| watches_gifts | 9,0% | 5.855 |
| bed_bath_table | 8,0% | 10.945 |
| sports_leisure | 7,0% | 8.414 |
| computers_accessories | 7,0% | 7.632 |
| CR10 kategori | 62,47% | — |

**Wilayah**

| Negara bagian | Pangsa pendapatan | AOV |
|---|---|---|
| SP | 38,36% | R$125 |
| RJ | 13,29% | R$142 |
| MG | 11,75% | R$137 |
| RS | 5,51% | R$136 |
| PR | 5,04% | R$135 |

Tiga kategori teratas: SP — bed_bath_table, health_beauty, watches_gifts; RJ — watches_gifts, bed_bath_table, health_beauty; MG — health_beauty, bed_bath_table, watches_gifts.

**SLA per wilayah (hanya negara bagian dengan ≥300 pesanan)**

| Wilayah | On-time | Rata-rata hari terlambat | Skor ulasan |
|---|---|---|---|
| AL | 78,59% | 9,5 | 3,86 |
| MA | 82,54% | 10,5 | 3,83 |
| PI | 86,11% | 13,4 | 3,99 |
| CE | 86,19% | 15,2 | 3,94 |
| SE | 84,68% | 16,2 | 3,90 |
| BA | 87,82% | 12,0 | 3,93 |
| PR (terbaik) | 95,94% | 8,3 | 4,24 |
| MG | 95,41% | 8,4 | 4,19 |
| SP | 95,50% | 8,3 | 4,25 |

**Pelanggan baru vs berulang**

| Kelompok | Pesanan | Porsi pesanan | Porsi pendapatan | AOV |
|---|---|---|---|---|
| Baru | 93.359 | 97,04% | 97,3% | R$137,4 |
| Berulang | 2.852 | 2,96% | 2,7% | R$125,0 |

Pelanggan berulang membelanjakan lebih sedikit per pesanan daripada pelanggan baru — retensi rendah sekaligus bernilai lebih rendah per transaksi.

**Temuan awal yang mengarahkan dashboard:**
1. Repeat rate 2,7–3,0% sangat rendah; porsi pendapatan pelanggan berulang hanya 2,7%, dan AOV mereka lebih rendah (R$125 vs R$137) — masalah retensi nyata dan bernilai lebih rendah per transaksi.
2. Keterlambatan berhubungan kuat dengan ulasan: 4,29 (tepat waktu) vs 2,27 (terlambat); keterlambatan 4–7 hari menurunkan skor ke 2,11, dan 8–30 hari ke 1,65.
3. Pengguna cicilan panjang memiliki AOV jauh lebih tinggi (7–12x: R$333 vs 1x: R$120), sehingga cicilan berpotensi menjadi tuas nilai transaksi.
4. Konsentrasi wilayah tinggi: SP 38,4%, RJ 13,3%, MG 11,8% (total 63,4%); produk sangat long tail (CR10 3,4% dari 32.081 produk) — keputusan lebih tepat di level kategori/wilayah, bukan per produk.
5. Kesenjangan SLA ant arwilayah: AL 78,6% vs PR 95,9% on-time; tiga wilayah <86% (AL, MA, SE), tiga lainnya 86–88% — dasar renegosiasi SLA per wilayah.
6. Rata-rata pendapatan bulanan 2018 (R$902 rb) jauh di atas 2017 (R$497 rb), dengan puncak Nov 2017 (Black Friday).

---

## 8. Checklist Keluaran Tahap 1

- [x] Peta masalah bisnis → kebutuhan informasi → KPI → keputusan (10 pertanyaan, termasuk produk, wilayah, pelanggan baru vs berulang, SLA per wilayah)
- [x] Kamus 31 KPI (14 penjualan, 7 pelanggan, 10 operasional) + 1 metrik diagnostik
- [x] Definisi operasional, rumus, sumber, dan target usulan
- [x] Rencana data per halaman dashboard dan pemetaan 9 visual wajib
- [x] Rancangan sumber pendukung target penjualan (CSV simulasi)
- [x] Daftar keterbatasan data dan baseline angka
- [ ] Konfirmasi dosen/kelompok atas asumsi target dan definisi profit (jika diminta)
- [ ] Lanjut Tahap 2: star schema dan kamus data

---

*Dokumen ini menjadi acuan Tahap 2 (model data), Tahap 3 (ETL), dan Tahap 4 (analisis/visualisasi). Setiap perubahan definisi KPI harus diperbarui di sini agar konsisten dengan dashboard.*
