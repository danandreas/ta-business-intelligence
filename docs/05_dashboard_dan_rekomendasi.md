# Tahap 5 — Dashboard Streamlit dan Rekomendasi Keputusan

**Status:** Dashboard 4 halaman + login sudah diimplementasikan dan diuji secara terprogram.
**Screenshot:** **diambil manual oleh pengguna** (instruksi di §7); tidak disertakan di dokumen ini.
**File aplikasi:** `app/streamlit_app.py`, `app/auth.py`, `app/data.py`, `app/charts.py`, `app/views.py`
**Konfigurasi:** `.streamlit/config.toml`, `.streamlit/secrets.toml`

---

## 1. Ringkasan

Dashboard dibangun dengan **Streamlit** dan membaca `data/warehouse_deploy.db`
(database ringkas 64 MB; fallback ke `data/warehouse.db` bila file deploy belum ada).
Empat halaman memenuhi spesifikasi `case.docx` §7:

| Halaman | Isi |
|---|---|
| Ringkasan Eksekutif | 6 kartu KPI + perbandingan periode, tren pendapatan/pesanan, bullet target, peringatan dini wilayah & kategori |
| Penjualan | Tren, kontribusi kategori, sebaran wilayah, bauran wilayah×kategori, tabel produk terlaris |
| Pelanggan | RFM (pangsa pelanggan & pendapatan), tabel segmen, heatmap kohort, baru vs berulang |
| Operasional | Keterlambatan–ulasan, peringkat/tabel seller, metode bayar & cicilan, SLA wilayah |

Filter global: **periode**, **wilayah**, **kategori**. Default periode **2018** agar
perbandingan dengan 2017 tersedia; slider dapat digeser ke 2017–2018.

---

## 2. Cara Menjalankan (sisi pengguna)

Dari root proyek:

```bash
source .venv/bin/activate
python -I etl/etl_pipeline.py      # jika warehouse belum ada / data berubah
python -I etl/build_marts.py
python -I etl/make_deploy_db.py    # database ringkas untuk dashboard
streamlit run app/streamlit_app.py
```

Buka `http://localhost:8501`.

**Akun demo lokal:**

| Field | Nilai |
|---|---|
| Username | `admin` |
| Password | `andreas-salvina-annisa` |

Kredensial disimpan sebagai hash di `.streamlit/secrets.toml`, bukan plaintext di kode.
Ganti sebelum membagikan aplikasi.

---

## 3. Arsitektur Login

- `app/auth.py` memanggil `require_login()` **sebelum** `load_data()` dan sebelum halaman dirender.
- Jika belum login, hanya form yang tampil; `st.stop()` menghentikan eksekusi.
- Verifikasi memakai `hmac.compare_digest` terhadap SHA-256(`salt` + password).
- Sesi disimpan di `st.session_state["auth_ok"]`; sesi browser baru harus login ulang.
- Tombol **Keluar** menghapus session state.
- Untuk produksi, gunakan `bcrypt`/Argon2 atau OIDC (`st.login()`) dan HTTPS.
- Ini gerbang aplikasi, bukan pengganti keamanan server; jangan menaruh data pribadi mentah.

**Mengganti password:**

```bash
python - <<'PY'
import hashlib
salt = "GANTI_SALT"
password = "GANTI_PASSWORD"
print(hashlib.sha256((salt + password).encode()).hexdigest())
PY
```

Salin hash ke `.streamlit/secrets.toml`:

```toml
[auth]
username = "GANTI_USERNAME"
salt = "GANTI_SALT"
password_hash = "HASIL_HASH"
```

Untuk Streamlit Community Cloud, isi nilai yang sama di menu **Secrets**.
Jangan commit `.streamlit/secrets.toml` (sudah ada di `.gitignore`).

---

## 4. Isi Halaman

### 4.1 Ringkasan Eksekutif

- KPI: pendapatan, pesanan, AOV, repeat rate, on-time, skor ulasan.
- Delta vs periode sebelumnya **hanya ditampilkan bila periode pembanding tercakup data 2017+**;
  untuk default 2018, pembanding adalah Jan–Agt 2017.
- Pencapaian target (bulan yang memiliki target).
- Rata-rata pendapatan bulanan per tahun (2017 vs 2018) dari **seluruh periode**
  dengan filter wilayah/kategori aktif (tidak terpengaruh slider periode), plus
  catatan bahwa dataset tidak memuat 2014.
- Tren pendapatan vs target dan tren pesanan (dua panel terpisah, bukan dual-axis).
- Bullet chart realisasi vs target.
- Peringatan dini: 5 wilayah on-time terendah dan 5 kategori dengan penurunan terbesar.

### 4.2 Penjualan

- KPI pendapatan, pesanan, AOV, item, rasio ongkir.
- Tren pendapatan/pesanan.
- Bar kategori dan bar wilayah.
- Heatmap bauran kategori per wilayah.
- Tabel 20 produk teratas (ID dipendekkan; nama produk tidak tersedia).

### 4.3 Pelanggan

- KPI pelanggan aktif, repeat rate, frekuensi, pendapatan berulang.
- RFM: pangsa pelanggan dan pangsa pendapatan per segmen + tabel.
- Heatmap retensi kohort (M+0 tidak ditampilkan; maksimum M+12).
- Tabel pelanggan baru vs berulang (pesanan, pendapatan, AOV).
- Catatan: repeat rate bergantung pada periode filter.

### 4.4 Operasional

- KPI on-time, rata-rata hari terlambat, ulasan ≤2, pembatalan.
- Dua grafik keterlambatan–ulasan (skor dan porsi ulasan rendah).
- Bar 10 seller teratas + tabel 30 seller dengan flag pembinaan.
- Metode pembayaran (pangsa nilai **dan** pangsa pesanan) dan distribusi cicilan + AOV per bucket.
- Tabel SLA per wilayah (on-time, hari terlambat, ulasan, % terlambat).

### 4.5 Kaidah Penyajian Grafik

Sesuai kaidah visualisasi pada studi kasus (§6), setiap grafik di dashboard memakai:

- **Judul berupa pesan (insight), bukan label.** Contoh: "Pendapatan turun 3,4% di
  Agt 2018; puncak Mei 2018" — bukan "Pendapatan bulanan".
- **Angka pada judul dihitung dari data terfilter**, sehingga judul ikut berubah
  saat filter periode/wilayah/kategori diganti; tidak ada klaim statis yang bisa
  menjadi salah.
- **Satu kalimat interpretasi + arah keputusan** di bawah setiap grafik/tabel
  (`st.caption`), misalnya: "Ulasan buruk terkonsentrasi pada pesanan telat —
  intervensi proaktif menekan dampaknya."
- Satuan eksplisit (R$, %, hari, skor), warna konsisten (biru = realisasi/utama,
  oranye = target/peringatan), tanpa grafik 3D atau pie.

---

## 5. Sumber Data dan Penyegaran

- Dashboard membaca `data/warehouse_deploy.db` (fallback `data/warehouse.db`).
- Penyegaran bersifat **manual**: jalankan ulang `etl/etl_pipeline.py`,
  `etl/build_marts.py`, lalu `etl/make_deploy_db.py`.
- Cache data Streamlit berlaku 1 jam (`@st.cache_data(ttl=3600)`); setelah ETL, klik **Rerun**
  atau restart aplikasi.
- Sidebar menampilkan waktu modifikasi warehouse.
- Target penjualan adalah **simulasi akademik** (1,05 × rata-rata 3 bulan sebelumnya).

---

## 6. Pengujian yang Sudah Dilakukan

Menggunakan `streamlit.testing.v1.AppTest`:

- Login dengan kredensial demo berhasil.
- Empat halaman dirender tanpa exception.
- Filter periode 2018-06–2018-08 + wilayah SE/S + kategori health_beauty berhasil.
- Edge case satu bulan (2017-01) + kategori computers berhasil.
- Jumlah chart/dataframe per halaman sesuai.

Yang **belum** diuji otomatis: tampilan visual di browser, responsivitas layar kecil,
dan deployment cloud. Screenshot manual akan menutup bagian visual.

---

## 7. Screenshot Manual (tugas pengguna)

Jalankan aplikasi, lalu ambil **5 screenshot full-page** pada lebar ≥1440 px:

| No | File | Halaman | Yang harus terlihat |
|---|---|---|---|
| 1 | `docs/screenshots/01_login.png` | Login | Form username/password sebelum masuk |
| 2 | `docs/screenshots/02_ringkasan_eksekutif.png` | Ringkasan Eksekutif | 6 KPI, tren, bullet target, peringatan |
| 3 | `docs/screenshots/03_penjualan.png` | Penjualan | Tren, kategori, wilayah, heatmap, tabel produk |
| 4 | `docs/screenshots/04_pelanggan.png` | Pelanggan | RFM, kohort, baru vs berulang |
| 5 | `docs/screenshots/05_operasional.png` | Operasional | Keterlambatan–ulasan, seller, pembayaran, SLA |

Langkah:

1. Buka `http://localhost:8501`; screenshot halaman login **sebelum** mengisi form.
2. Login; halaman default Ringkasan Eksekutif.
3. Gunakan radio **Halaman** di sidebar; tunggu grafik selesai render.
4. Ambil full-page screenshot (Chrome DevTools → **Capture full size screenshot**,
   atau ekstensi GoFullPage).
5. Simpan dengan nama di atas; masukkan ke laporan/dokumen.

Tidak perlu mengirim screenshot ke saya; cukup lampirkan ke laporan.

---

## 8. Rekomendasi Keputusan

### 8.1 Retensi pelanggan

| Komponen | Isi |
|---|---|
| Temuan | Repeat rate 2,7–3,0%; retensi kohort M+1 0,45%, M+3 0,21%; pelanggan berulang hanya 2,7% pendapatan dan AOV R$125 vs R$137 |
| Keputusan | Program pascabeli: voucher pembelian kedua, rekomendasi kategori, email/WhatsApp onboarding |
| Dampak | Menaikkan pembelian kedua dan pendapatan berulang |
| Indikator | Retensi M+1 ≥2%; porsi pendapatan berulang ≥10% dalam 6 bulan |

### 8.2 SLA logistik per wilayah

| Komponen | Isi |
|---|---|
| Temuan | On-time 93,2%, tetapi AL 78,6%, MA 82,5%, SE 84,7%; keterlambatan 4–7 hari menurunkan skor ke 2,11 dan 67,6% ulasan ≤2 |
| Keputusan | Renegosiasi SLA dengan kurir di AL/MA/SE; alarm operasional saat pesanan melewati estimasi 3 hari; audit gudang/kurir |
| Dampak | Mengurangi keterlambatan dan ulasan rendah |
| Indikator | On-time AL/MA/SE ≥90%; ulasan ≤2 turun dari 12,8% ke ≤10% |

### 8.3 Target dan momentum penjualan

| Komponen | Isi |
|---|---|
| Temuan | 5 dari 8 bulan 2018 di bawah target; Jun–Agt 2018 84–89%; rata-rata pencapaian 2018 97,1% |
| Keputusan | Revisi target bergulir; kampanye pemulihan berbasis kategori unggulan (Health & Beauty, Watches, Bed & Bath) dan wilayah RJ/MG |
| Dampak | Target lebih realistis dan momentum pulih |
| Indikator | Pencapaian target ≥100% selama 3 bulan berturut-turut |

### 8.4 Pembinaan seller

| Komponen | Isi |
|---|---|
| Temuan | 233 dari 2.945 seller (7,9%) berflag; tiga di antaranya masuk 10 seller teratas (pendapatan R$187–227 ribu) |
| Keputusan | Program pembinaan untuk seller berflag, prioritas berdasarkan pendapatan; tunda sanksi untuk seller kecil |
| Dampak | Memperbaiki on-time dan ulasan pada seller besar |
| Indikator | Seller berflag turun 30%; on-time seller teratas ≥95% |

### 8.5 Promosi cicilan

| Komponen | Isi |
|---|---|
| Temuan | 51,4% pesanan memakai cicilan; AOV 7–12x R$333 vs 1x R$120; credit card 78,5% nilai |
| Keputusan | Promosikan cicilan pada kategori bernilai tinggi (computers, furniture); pertahankan boleto |
| Dampak | Menaikkan AOV tanpa menaikkan volume pesanan |
| Indikator | AOV kategori sasaran +10%; porsi cicilan ≥55% |

---

## 9. Keterbatasan

- Profit tidak dapat dihitung (tidak ada COGS); rekomendasi berbasis pendapatan/ongkir.
- Tidak ada nama produk; analisis produk memakai ID dan kategori.
- Tidak ada data pemasaran, stok, biaya, dan default pembayaran; sebab-akibat tidak dapat dipastikan.
- Kohort 2018 right-censored.
- Repeat rate bergantung pada periode filter.
- On-time memakai tanggal kalender dan kualitas estimasi marketplace.
- Login app-level bukan pengganti keamanan server.

---

## 10. Checklist Tahap 5

- [x] Dashboard Streamlit 4 halaman
- [x] Login username/password sebelum konten
- [x] Filter periode, wilayah, kategori
- [x] Kartu KPI + perbandingan periode
- [x] Tren, kategori, wilayah, RFM, kohort, keterlambatan–ulasan, seller, pembayaran, target
- [x] Judul grafik berupa pesan insight (dihitung dari filter aktif) + caption interpretasi/keputusan
- [x] Lima rekomendasi keputusan dengan indikator
- [x] Uji AppTest login + 4 halaman + filter
- [ ] Screenshot manual (pengguna)
- [ ] Deployment cloud (opsional)
- [ ] Tahap 6: laporan, slide, video
