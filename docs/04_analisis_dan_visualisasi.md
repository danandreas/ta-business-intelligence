# Tahap 4 — Analisis dan Visualisasi

**Proyek:** Analisis Kinerja Penjualan dan Retensi Pelanggan E-Commerce (Nusa Market / Olist)
**Periode:** Januari 2017 – Agustus 2018 (20 bulan)
**Basis:** pesanan `delivered`, kecuali dinyatakan lain
**Sumber grafik:** `analysis/make_figures.py` → `docs/visuals/*.png`

---

## Ringkasan Temuan

1. **Pendapatan tumbuh kuat, lalu melambat.** Pendapatan naik dari R$111,8 ribu (Jan 2017) ke puncak R$987,8 ribu (Nov 2017), tetapi Jun–Agt 2018 turun ke R$839–868 ribu. Lima dari delapan bulan 2018 berada di bawah target; rata-rata pencapaian 97%.
2. **Retensi adalah masalah utama.** Repeat rate hanya 2,7–3,0%; retensi kohort setelah bulan pertama <1%. Pelanggan berulang hanya 3,0% pesanan dan 2,7% pendapatan, dengan AOV lebih rendah (R$125 vs R$137).
3. **Keterlambatan merusak ulasan.** On-time 93,2%, tetapi pesanan yang terlambat 4–7 hari hanya berbobot skor 2,11; 8–30 hari 1,65. Keterlambatan >3 hari menaikkan porsi ulasan ≤2 menjadi 67–81%.
4. **Konsentrasi tinggi, baik wilayah maupun kategori.** SP menyumbang 38,4% pendapatan; SP+RJ+MG = 63,4%. Sepuluh kategori teratas = 62,5%, sedangkan sepuluh produk teratas hanya 3,4% — keputusan produk lebih tepat di level kategori.
5. **Cicilan adalah tuas nilai transaksi.** 51,4% pesanan memakai cicilan; AOV 7–12x = R$333 vs 1x = R$120. Credit card menguasai 78,5% nilai bayar.
6. **Kualitas seller bervariasi.** 233 dari 2.945 seller (7,9%) berflag pembinaan; tiga di antaranya masuk 10 seller teratas menurut pendapatan.

---

## 1. Tren Pendapatan dan Jumlah Pesanan per Bulan

![Tren pendapatan dan pesanan bulanan](visuals/01_tren_bulanan.png)

**Insight:** Pendapatan dan pesanan tumbuh kuat sepanjang 2017, memuncak pada Nov 2017 (Black Friday), lalu melambat pada Jun–Agt 2018.

**Bukti angka:**
- Pendapatan Jan 2017 R$111,8 ribu → Mei 2018 R$977,5 ribu (8,7x).
- Puncak Nov 2017: R$987,8 ribu dan 7.289 pesanan.
- Jun–Agt 2018: R$856,1 ribu; R$868,0 ribu; R$838,6 ribu — di bawah Mei 2018.

**Interpretasi:** Pertumbuhan 2017 sebagian besar berasal dari ekspansi basis pesanan, bukan kenaikan AOV (AOV relatif stabil R$120–150). Pelemahan 2018 perlu dipisahkan antara musim, kehabisan momentum promosi, dan keterbatasan kapasitas logistik.

**Keputusan yang didukung:** Siapkan stok dan kampanye untuk Nov–Des; investigasi penyebab penurunan Jun–Agt 2018 sebelum menetapkan target semester berikutnya.

**Catatan metode:** Dua panel dengan skala masing-masing — bukan dual-axis — agar perbandingan tidak menyesatkan.

---

## 2. Kontribusi Pendapatan per Kategori Produk

![Kontribusi kategori](visuals/02_kategori.png)

**Insight:** Lima kategori menyumbang 40% pendapatan; Health & Beauty dan Watches & Gifts memimpin.

**Bukti angka:**
- Health & Beauty R$1,23 juta (9,3%); Watches & Gifts R$1,16 juta (8,8%); Bed, Bath & Table R$1,02 juta (7,8%); Sports & Leisure R$952,8 ribu (7,2%); Computers Accessories R$888,1 ribu (6,7%).
- CR10 kategori = 62,5% dari total pendapatan.
- Bed, Bath & Table memimpin unit (10.945), diikuti Health & Beauty (9.422 unit).

**Interpretasi:** Portofolio pendapatan cukup terkonsentrasi; gangguan pada lima kategori teratas akan langsung terasa. Namun kategori besar belum tentu paling efisien — data tidak memiliki margin, jadi prioritas harus memakai pendapatan dan ongkir, bukan profit.

**Keputusan yang didukung:** Prioritaskan stok, kampanye, dan kualitas seller pada lima kategori teratas; jaga kategori ekor panjang sebagai pelengkap, bukan fokus anggaran.

---

## 3. Sebaran Penjualan per Wilayah

![Sebaran wilayah](visuals/03_wilayah.png)

**Insight:** SP, RJ, dan MG menyumbang 63% pendapatan, dengan SP jauh di atas wilayah lain.

**Bukti angka:**
- SP R$5,06 juta (38,4%); RJ R$1,75 juta (13,3%); MG R$1,55 juta (11,8%).
- AOV SP R$125 — lebih rendah dari RJ R$142, MG R$137, BA R$152.
- Region Southeast = 65,4% pendapatan; South 14,4%; Northeast 11,3%; Central-West 6,4%; North 2,5%.

**Interpretasi:** SP adalah mesin volume, tetapi nilai per pesanan lebih rendah — kemungkinan karena kompetisi dan bauran kategori. RJ/MG memberi nilai per pesanan lebih tinggi dan layak menjadi target ekspansi yang lebih terukur.

**Keputusan yang didukung:** Pertahankan SP dengan efisiensi logistik; uji kampanye berbasis kategori bernilai tinggi di RJ/MG; perluas logistik di luar Jawa–Sumatera (region lain) secara selektif.

---

## 4. Segmentasi Pelanggan (RFM)

![Segmentasi RFM](visuals/04_rfm.png)

**Insight:** Segmen bernilai tinggi sangat kecil; 62% pelanggan berada di one-time low value atau hibernating.

**Bukti angka:**
- 93.104 pelanggan aktif; One-time low value 39,7%; Hibernating 22,6%; Reguler 19,2%; New/Potensial 15,5%.
- Champions + Loyal = 1,9% pelanggan, tetapi 3,6% pendapatan.
- Hibernating menyumbang 33,7% pendapatan — pelanggan lama bernilai tinggi yang sudah tidak aktif.
- New/Potensial menyumbang 29,3% pendapatan.

**Interpretasi:** Basis pelanggan didominasi pembelian tunggal. Namun Hibernating yang besar menunjukkan ada nilai historis yang bisa digali kembali; ini lebih murah daripada akuisisi baru. Segmentasi F memakai aturan 1 / 2 / ≥3 karena >95% pelanggan hanya satu pesanan.

**Keputusan yang didukung:** Prioritaskan win-back untuk Hibernating bernilai tinggi; program loyalitas untuk Champions/Loyal; jangan habiskan anggaran retensi pada one-time low value.

---

## 5. Retensi Pelanggan per Kohort

![Retensi kohort](visuals/05_kohort.png)

**Insight:** Retensi kohort nyaris nol setelah bulan pertama (<1%).

**Bukti angka:**
- Rata-rata retensi M+1 = 0,45%; M+3 = 0,21%; M+6 = 0,18%.
- Kohort Jan 2017: 718 pelanggan; hanya 2 pelanggan kembali pada M+1 (0,28%).
- Kohort 2018 belum punya cukup waktu observasi (right-censored).

**Interpretasi:** Ini bukan sekadar “repeat rate rendah”; pelanggan hampir tidak pernah kembali dalam 12 bulan. Penyebabnya bisa berupa pengalaman pascabeli, tidak adanya alasan kembali, atau karakteristik marketplace satu kali beli. Data tidak memiliki kanal pemasaran, jadi atribusi akuisisi tidak bisa diukur.

**Keputusan yang didukung:** Bangun program pascabeli (voucher pembelian kedua, rekomendasi kategori) dan ukur retensi M+1 sebagai KPI utama; evaluasi dampak per kohort, bukan hanya total repeat rate.

---

## 6. Hubungan Keterlambatan Pengiriman dan Skor Ulasan

![Keterlambatan vs ulasan](visuals/06_keterlambatan_ulasan.png)

**Insight:** Keterlambatan 4–7 hari menurunkan skor ulasan dari 4,3 ke 2,1.

**Bukti angka:**
- Tepat waktu/lebih cepat: skor 4,31; ulasan ≤2 = 8,9%.
- Terlambat 1–3 hari: skor 3,29; ulasan ≤2 = 32,2%.
- Terlambat 4–7 hari: skor 2,11; ulasan ≤2 = 67,6%.
- Terlambat 8–30 hari: skor 1,65; ulasan ≤2 = 80,7%.
- Terlambat >30 hari: skor 2,06; ulasan ≤2 = 67,7% (sampel 328).

**Interpretasi:** Hubungannya kuat dan berjenjang. Dampak terbesar terjadi setelah 3 hari; keterlambatan sangat panjang sedikit “membaik” karena komposisi pesanan/penanganan khusus, tetapi tetap buruk. On-time 93,2% berarti masih ada 6.532 pesanan terlambat pada periode ini.

**Keputusan yang didukung:** Tetapkan SLA per wilayah, alarm operasional saat pesanan melewati estimasi 3 hari, dan renegosiasi kontrak kurir di wilayah dengan on-time rendah.

---

## 7. Peringkat dan Kinerja Seller

![Kinerja seller](visuals/07_seller.png)

**Insight:** 10 seller teratas menyumbang 13,3% pendapatan; tiga di antaranya perlu pembinaan.

**Bukti angka:**
- 2.945 seller memiliki penjualan; 233 (7,9%) berflag pembinaan.
- Seller teratas: R$226.988 (on-time 89,5%; ulasan 4,15; flag).
- Seller #4a3ca931: R$196.882; on-time 90,3%; ulasan 3,85; flag.
- Seller #7c67e144: R$186.570; on-time 90,9%; ulasan 3,50; flag.
- CR10 seller = 13,3% — jauh lebih terdesentralisasi daripada kategori.

**Interpretasi:** Basis seller cukup tersebar, tetapi beberapa seller besar berkinerja di bawah ambang. Karena mereka menyumbang pendapatan signifikan, pembinaan berdampak lebih besar daripada memutus hubungan.

**Keputusan yang didukung:** Program pembinaan untuk 233 seller berflag, diprioritaskan berdasarkan pendapatan; tunda sanksi untuk seller kecil sampai ada cukup sampel.

---

## 8. Komposisi Metode Pembayaran dan Cicilan

![Metode pembayaran dan cicilan](visuals/08_pembayaran.png)

**Insight:** Credit card mendominasi 78% nilai; separuh pesanan memakai cicilan, dan cicilan panjang bernilai jauh lebih tinggi.

**Bukti angka:**
- Credit card 78,45% nilai; boleto 17,97%; voucher 2,23%; debit card 1,35%.
- Cicilan >1x = 51,45% pesanan; 1x = 48,55%.
- AOV: 1x R$120; 2–3x R$135; 4–6x R$182; 7–12x R$333; >12x R$416.

**Interpretasi:** Cicilan bukan hanya alat pembayaran, tetapi tuas nilai transaksi. Namun data tidak memiliki default/chargeback, sehingga risiko kredit tidak bisa diukur. Boleto tetap penting untuk pelanggan tanpa kartu kredit.

**Keputusan yang didukung:** Promosikan cicilan pada kategori bernilai tinggi (mis. computers, furniture), pertahankan boleto, dan pantau risiko pembayaran di luar dataset.

---

## 9. Realisasi versus Target

![Realisasi vs target](visuals/09_target.png)

**Insight:** Lima dari delapan bulan 2018 berada di bawah target; rata-rata pencapaian 97%.

**Bukti angka:**
- Jan 2018 111,8%; Feb 89,5%; Mar 110,0%; Apr 102,8%; Mei 101,4%; Jun 84,2%; Jul 88,3%; Agt 88,6%.
- Rata-rata pencapaian 97,08%.
- Target Juni R$1,017 juta — tertinggi — sementara realisasi R$856,1 ribu.

**Interpretasi:** Target bergulir 3 bulan × 1,05 terlalu agresif saat momentum melemah; atau ada penurunan permintaan nyata. Perlu dipisahkan dengan data kampanye/stok yang tidak tersedia.

**Keputusan yang didukung:** Revisi target Jun–Agt atau jalankan kampanye pemulihan; gunakan pencapaian target sebagai KPI manajemen bulanan.

---

## Visual Pendukung

### 10. Produk Terlaris dan Long Tail

![Produk terlaris](visuals/10_produk.png)

**Insight:** 10 produk teratas hanya 3,4% pendapatan. Produk teratas: Health & Beauty R$63,6 ribu (ID `bb50f2e2`), Health & Beauty R$53,7 ribu (`6cdd5384`), Computers R$45,9 ribu (`d6160fb7`). Nama produk tidak tersedia; keputusan kurasi sebaiknya di level kategori.

### 11. Bauran Kategori per Wilayah

![Bauran kategori per wilayah](visuals/11_wilayah_kategori.png)

**Insight:** Bauran kategori berbeda: SP 17% Bed, Bath & Table; RJ 18% Watches & Gifts; MG 18% Health & Beauty; BA dan DF 18–20% Watches & Gifts. Gunakan untuk kampanye lokal dan alokasi stok per wilayah.

### 12. SLA per Wilayah

![SLA per wilayah](visuals/12_sla_wilayah.png)

**Insight:** AL 78,6%, MA 82,5%, SE 84,7%, PI 86,1%, CE 86,2%, BA 87,8% — jauh di bawah target 95%. PR 95,9%, SP 95,5%, MG 95,4% menjadi benchmark. Prioritaskan renegosiasi SLA untuk AL, MA, dan SE; selidiki PI/CE/BA.

### 13. Pelanggan Baru vs Berulang

![Pelanggan baru vs berulang](visuals/13_baru_berulang.png)

**Insight:** Pelanggan baru = 97,0% pesanan dan 97,3% pendapatan; pelanggan berulang = 3,0% pesanan dan 2,7% pendapatan. AOV berulang R$125 vs baru R$137. Retensi rendah sekaligus bernilai lebih rendah per transaksi.

---

## Sintesis: Tiga Rekomendasi Keputusan

| Temuan (didukung data) | Keputusan | Dampak yang diharapkan | Indikator keberhasilan |
|---|---|---|---|
| Retensi kohort <1% setelah bulan pertama; pelanggan berulang hanya 2,7% pendapatan | Bangun program pascabeli: voucher pembelian kedua, rekomendasi kategori, dan alur onboarding | Meningkatkan pembelian kedua dan pendapatan berulang | Retensi M+1 naik dari 0,45% ke ≥2%; porsi pendapatan berulang ≥10% |
| Pesanan terlambat 4–7 hari berbobot ulasan 2,11; AL/MA/SE on-time <86% | Renegosiasi SLA per wilayah; alarm operasional pada hari ke-3 setelah estimasi | Mengurangi keterlambatan dan ulasan rendah | On-time AL/MA/SE ≥90%; ulasan ≤2 turun dari 12,8% ke ≤10% |
| 5/8 bulan 2018 di bawah target; Jun–Agt 2018 84–89% | Revisi target bergulir dan jalankan kampanye pemulihan berbasis kategori unggulan | Menyelaraskan target dengan kapasitas dan permintaan | Pencapaian target ≥100% selama 3 bulan berturut-turut |

---

## Keterbatasan Analisis

- **Profit tidak dapat dihitung** karena tidak ada COGS; seluruh analisis memakai pendapatan dan ongkir.
- **Tidak ada nama produk**; peringkat produk memakai ID dan kategori.
- **Tidak ada data pemasaran, stok, dan biaya**, sehingga hubungan sebab-akibat tidak dapat dipastikan.
- **Kohort 2018 right-censored**; retensi jangka panjang belum teramati.
- **On-time memakai tanggal kalender** dan bergantung pada kualitas estimasi marketplace.
- **RFM** memakai snapshot 31 Agt 2018 dan aturan F khusus karena distribusi sangat miring.

---

## Checklist Visual Wajib

- [x] #1 Tren pendapatan dan pesanan bulanan — `01_tren_bulanan.png`
- [x] #2 Kontribusi kategori — `02_kategori.png`
- [x] #3 Sebaran wilayah — `03_wilayah.png`
- [x] #4 Segmentasi RFM — `04_rfm.png`
- [x] #5 Retensi kohort — `05_kohort.png`
- [x] #6 Keterlambatan vs ulasan — `06_keterlambatan_ulasan.png`
- [x] #7 Peringkat seller — `07_seller.png`
- [x] #8 Metode pembayaran dan cicilan — `08_pembayaran.png`
- [x] #9 Realisasi vs target — `09_target.png`
- [x] Pendukung: produk, wilayah×kategori, SLA wilayah, baru vs berulang
