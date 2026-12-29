# Panduan Menjalankan Nusa Market BI di Mac dan Deploy ke Streamlit

Dokumen ini menjelaskan dua hal:

1. Menjalankan dashboard di **Mac lokal** (VS Code / Terminal).
2. **Deploy** dashboard ke **Streamlit Community Cloud**.

Proyek berada di:

```text
/Users/mac/Documents/UTDI/Kuliah/Semester III/Intellegent Bisnis/TA-BI
```

> Path mengandung spasi. Selalu bungkus dengan tanda kutip saat `cd`.

---

## 0. File Penting

| File/Folder | Fungsi | Ikut di-commit? |
|---|---|---|
| `app/streamlit_app.py` | Entry point Streamlit | Ya |
| `app/*.py` | Login, query, chart, halaman | Ya |
| `requirements.txt` | Dependensi Python | Ya |
| `.streamlit/config.toml` | Tema dashboard | Ya |
| `.streamlit/secrets.toml` | Kredensial login | **Tidak** (rahasia) |
| `.streamlit/secrets.toml.example` | Contoh format secrets | Ya |
| `data/warehouse_deploy.db` | Database ringkas untuk dashboard (±64 MB) | **Ya** |
| `data/warehouse.db` | Database penuh untuk ETL/analisis (±96 MB) | Tidak (diabaikan) |
| `data/mart/*.csv` | Mart analisis | Opsional |
| `etl/*.py` | Pipeline ETL | Ya |
| `datasets/` | CSV mentah Olist (±120 MB) | Tidak (diabaikan) |
| `.venv/` | Virtual environment (±573 MB) | Tidak (diabaikan) |
| `docs/` | Dokumen dan gambar | Ya |

Dashboard memakai `data/warehouse_deploy.db` bila ada; jika tidak ada,
fallback ke `data/warehouse.db`.

---

# Bagian A — Menjalankan di Mac Lokal

## A1. Buka proyek di VS Code

1. Buka VS Code.
2. **File → Open Folder**.
3. Pilih folder `TA-BI`.
4. Buka terminal: **Terminal → New Terminal** (`Ctrl + ~`).

## A2. Aktifkan virtual environment

```bash
cd "/Users/mac/Documents/UTDI/Kuliah/Semester III/Intellegent Bisnis/TA-BI"
source .venv/bin/activate
```

Prompt akan diawali `(.venv)`.

Jika `.venv` belum ada:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Jika `.venv` sudah ada tetapi dependensi hilang:

```bash
python -m pip install -r requirements.txt
```

## A3. Siapkan data (sekali saja)

Jika `data/warehouse_deploy.db` sudah ada, lewati langkah ini.

```bash
python -I etl/etl_pipeline.py
python -I etl/build_marts.py
python -I etl/make_deploy_db.py
```

Penjelasan:

- `etl_pipeline.py` membuat `data/warehouse.db` dari CSV di `datasets/`.
- `build_marts.py` membuat mart analisis.
- `make_deploy_db.py` membuat `data/warehouse_deploy.db` (menghapus tabel yang tidak dibaca dashboard, lalu `VACUUM`).

Jika CSV sumber berubah, ulangi ketiga perintah tersebut.

## A4. Pastikan file kredensial ada

Cek:

```bash
ls -la .streamlit/secrets.toml
```

Jika belum ada:

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

Isi `.streamlit/secrets.toml`:

```toml
[auth]
username = "admin"
salt = "nusa-market-2026"
password_hash = "HASH_SHA256"
```

Membuat hash password:

```bash
python - <<'PY'
import hashlib
salt = "nusa-market-2026"
password = "andreas-salvina-annisa"
print(hashlib.sha256((salt + password).encode()).hexdigest())
PY
```

Salin hasilnya ke `password_hash`.

> Jangan commit `.streamlit/secrets.toml`. File itu sudah masuk `.gitignore`.

## A5. Jalankan dashboard

Dari root proyek:

```bash
python -m streamlit run app/streamlit_app.py
```

Streamlit berjalan di:

```text
http://localhost:8501
```

Biasanya browser terbuka otomatis. Jika tidak, buka URL tersebut manual.

Login demo lokal:

| Field | Nilai |
|---|---|
| Username | `admin` |
| Password | `andreas-salvina-annisa` |

## A6. Menghentikan aplikasi

Di terminal:

```text
Ctrl + C
```

## A7. Troubleshooting lokal

| Masalah | Penyebab | Solusi |
|---|---|---|
| `streamlit: command not found` | Venv belum aktif | `source .venv/bin/activate`, lalu ulangi |
| `ModuleNotFoundError: streamlit` | Dependensi belum terpasang | `python -m pip install -r requirements.txt` |
| `FileNotFoundError: warehouse.db` | Database belum dibuat | Jalankan tiga perintah ETL di A3 |
| `KeyError: 'auth'` / halaman login error | `secrets.toml` tidak ada/salah format | Buat dari contoh di A4 |
| `Address already in use` | Port 8501 dipakai proses lain | `python -m streamlit run app/streamlit_app.py --server.port 8502` |
| Halaman login muncul terus | Password/hash tidak cocok | Hitung ulang hash, pastikan salt sama |
| Data tidak berubah setelah ETL | Dashboard memakai deploy DB lama / cache 1 jam | Jalankan `make_deploy_db.py`, lalu **Rerun** atau restart Streamlit |
| Terminal menanyakan email saat pertama jalan | Prompt awal Streamlit | Tekan `Enter` untuk melewati |

---

# Bagian B — Deploy ke Streamlit Community Cloud

## B1. Siapkan repository GitHub

Proyek ini awalnya belum berupa git repository. Buat repo baru di GitHub
(misalnya `nusa-market-bi`), lalu dari root proyek:

```bash
cd "/Users/mac/Documents/UTDI/Kuliah/Semester III/Intellegent Bisnis/TA-BI"

git init
git add .
git status --short
git commit -m "Nusa Market BI: dashboard Streamlit dan data warehouse"
git branch -M main
git remote add origin https://github.com/USERNAME/nusa-market-bi.git
git push -u origin main
```

Sebelum `git add .`, pastikan `.gitignore` sudah mengecualikan:

```text
.venv/
datasets/
data/warehouse.db
.streamlit/secrets.toml
```

File berikut **harus ikut**:

```text
app/
etl/
data/warehouse_deploy.db
requirements.txt
.streamlit/config.toml
README.md
```

Cek file yang akan di-commit:

```bash
git status --short
```

Jika `data/warehouse.db`, `datasets/`, atau `.streamlit/secrets.toml` ikut
terdaftar, jangan lanjut. Periksa `.gitignore`.

Jika file besar sudah terlanjur ter-track:

```bash
git rm --cached data/warehouse.db
git rm --cached -r datasets
git rm --cached .streamlit/secrets.toml
git commit -m "Hapus file besar dan rahasia dari repo"
```

> `data/warehouse_deploy.db` ±64 MB. Ini masih di bawah batas 100 MB per file
> GitHub, sehingga tidak perlu Git LFS.

## B2. Buat aplikasi di Streamlit Community Cloud

1. Buka <https://share.streamlit.io>.
2. Masuk dengan akun GitHub.
3. Klik **Create app** / **New app**.
4. Pilih **Deploy a public app from GitHub** (atau repo private yang sudah diotorisasi).
5. Isi:
   - **Repository**: `USERNAME/nusa-market-bi`
   - **Branch**: `main`
   - **Main file path**: `app/streamlit_app.py`
6. Buka **Advanced settings**:
   - **Python version**: pilih **3.12** (atau versi stabil yang tersedia).
   - **Secrets**: tempel isi secrets:

```toml
[auth]
username = "admin"
salt = "GANTI_SALT"
password_hash = "HASH_SHA256"
```

Jangan memakai password demo untuk aplikasi publik. Ganti username, salt,
dan hash.

7. Klik **Deploy**.

Streamlit akan memasang dependensi dari `requirements.txt`, lalu memberi URL
seperti:

```text
https://nusa-market-bi.streamlit.app
```

## B3. Setelah deploy

- Buka URL aplikasi; halaman login harus muncul lebih dulu.
- Login memakai kredensial yang Anda isi di **Secrets**.
- Jika aplikasi tidur karena tidak diakses, buka URL dan tunggu beberapa detik.
- Setiap `git push` ke `main`, Streamlit Cloud akan melakukan redeploy otomatis.
- Jika ingin memaksa rebuild: menu aplikasi → **Reboot app**.

## B4. Memperbarui data di cloud

ETL **tidak dijalankan di Streamlit Cloud** karena `datasets/` tidak ikut
di-commit. Alurnya:

1. Di Mac, jalankan ulang:

```bash
source .venv/bin/activate
python -I etl/etl_pipeline.py
python -I etl/build_marts.py
python -I etl/make_deploy_db.py
```

2. Commit dan push database deploy:

```bash
git add data/warehouse_deploy.db
git commit -m "Perbarui warehouse deploy"
git push
```

3. Tunggu redeploy; jika perlu **Reboot app**.

## B5. Troubleshooting deploy

| Gejala | Penyebab | Solusi |
|---|---|---|
| `ModuleNotFoundError: No module named 'streamlit'` | `requirements.txt` tidak ada/salah path | Pastikan `requirements.txt` di root repo |
| `ModuleNotFoundError: No module named 'data'` | Main file path salah | Isi `app/streamlit_app.py` |
| `FileNotFoundError: warehouse_deploy.db` | Database deploy tidak ter-commit | `git ls-files data/`; commit `data/warehouse_deploy.db` |
| Halaman error `KeyError: 'auth'` | Secrets belum diisi | Isi **Secrets** di Advanced settings |
| Build gagal saat memasang pandas/numpy | Versi Python terlalu baru/aneh | Pilih Python 3.12, lalu **Reboot app** |
| Aplikasi lambat dibuka pertama kali | Cold start / clone repo 64 MB | Tunggu; kunjungan berikutnya lebih cepat |
| `git push` ditolak karena file >100 MB | File besar ter-track | Pastikan `data/warehouse.db` dan `datasets/` diabaikan |
| Perubahan tidak muncul | Cache data 1 jam / deploy belum selesai | **Reboot app**; cek log build |

## B6. Keamanan

- Login ini adalah **gerbang aplikasi**, bukan pengganti autentikasi server.
- URL Streamlit Community Cloud bersifat publik; siapa pun bisa membuka
  halaman login.
- Jangan menaruh data pribadi mentah di repo/aplikasi.
- Ganti kredensial demo sebelum membagikan tautan.
- Simpan secrets hanya di menu **Secrets**, bukan di kode atau repo.
- Untuk keamanan lebih kuat, gunakan OIDC (`st.login()`) atau reverse proxy
  dengan HTTPS.

---

# Bagian C — Perintah Ringkas

## Lokal

```bash
cd "/Users/mac/Documents/UTDI/Kuliah/Semester III/Intellegent Bisnis/TA-BI"
source .venv/bin/activate
python -m pip install -r requirements.txt
python -I etl/etl_pipeline.py
python -I etl/build_marts.py
python -I etl/make_deploy_db.py
python -m streamlit run app/streamlit_app.py
```

## Deploy (setelah repo GitHub siap)

```bash
git add .
git commit -m "Update dashboard"
git push
```

Lalu buka `https://share.streamlit.io` → app → **Reboot app** bila perlu.

## Membuat hash password

```bash
python - <<'PY'
import hashlib
salt = "GANTI_SALT"
password = "GANTI_PASSWORD"
print(hashlib.sha256((salt + password).encode()).hexdigest())
PY
```

---

# Bagian D — Checklist Sebelum Submit

- [ ] `data/warehouse_deploy.db` ada dan bisa dibuka dashboard.
- [ ] `.streamlit/secrets.toml` **tidak** ikut di repo.
- [ ] `datasets/`, `.venv/`, `data/warehouse.db` tidak ikut di repo.
- [ ] `requirements.txt` ada di root.
- [ ] Main file path di Streamlit Cloud = `app/streamlit_app.py`.
- [ ] Secrets cloud sudah diisi dan password demo sudah diganti.
- [ ] Login berhasil; 4 halaman terbuka.
- [ ] Filter periode/wilayah/kategori berfungsi.
- [ ] Dashboard bisa diakses lewat URL publik.
- [ ] Screenshot manual 5 halaman disimpan di `docs/screenshots/`.
- [ ] Laporan, slide, dan video Tahap 6 selesai.

---

*Panduan screenshot manual ada di `docs/05_dashboard_dan_rekomendasi.md` §7.
Panduan singkat proyek ada di `README.md`.*
