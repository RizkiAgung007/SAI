# Sistem Audit Internal (SAI)

Aplikasi web Flask untuk mengelola alur **audit internal**: Nama Penugasan Audit (NPA), kertas kerja, temuan, rekomendasi, tanggapan auditee, hingga tindak lanjut.

Dokumen ini memandu setup **dari nol** sampai aplikasi bisa dibuka di browser.

---

## Daftar isi

1. [Apa yang dibutuhkan](#1-apa-yang-dibutuhkan)
2. [Install Python](#2-install-python)
3. [Install PostgreSQL](#3-install-postgresql)
4. [Ambil source code](#4-ambil-source-code)
5. [Buat virtual environment & install dependency](#5-buat-virtual-environment--install-dependency)
6. [Siapkan database](#6-siapkan-database)
7. [Isi file `.env`](#7-isi-file-env)
8. [Jalankan aplikasi](#8-jalankan-aplikasi)
9. [Login pertama kali](#9-login-pertama-kali)
10. [Cara memakai aplikasi](#10-cara-memakai-aplikasi)
11. [Reset database](#11-reset-database)
12. [Troubleshooting](#12-troubleshooting)

---

## 1. Apa yang dibutuhkan

| Software | Versi | Kegunaan |
|----------|--------|----------|
| Windows 10/11 | — | OS yang dipakai untuk menjalankan panduan ini |
| Python | 3.10 atau lebih baru | Runtime aplikasi |
| PostgreSQL | 13 atau lebih baru | Database |
| Git (opsional) | — | Mengambil source code |

Pastikan komputer terhubung internet saat install software dan dependency Python.

---

## 2. Install Python

1. Unduh installer dari [https://www.python.org/downloads/](https://www.python.org/downloads/).
2. Jalankan installer.
3. **Centang** `Add python.exe to PATH`.
4. Klik **Install Now**.
5. Buka **PowerShell baru**, lalu cek:

```powershell
python --version
pip --version
```

Keduanya harus menampilkan nomor versi, bukan error.

---

## 3. Install PostgreSQL

1. Unduh installer dari [https://www.postgresql.org/download/windows/](https://www.postgresql.org/download/windows/).
2. Jalankan installer. Catat **password user `postgres`** yang Anda buat.
3. Port biarkan `5432`.
4. Setelah selesai, pastikan `psql` bisa dipanggil. Buka PowerShell baru:

```powershell
psql --version
```

Jika perintah tidak dikenali, tambahkan folder `bin` PostgreSQL ke PATH, misalnya:

`C:\Program Files\PostgreSQL\16\bin`

Lalu buka PowerShell baru dan coba `psql --version` lagi.

---

## 4. Ambil source code

Jika memakai Git:

```powershell
git clone <url-repository>
cd "JOSUA SKRIPSI PROJEK"
```

Jika sudah punya folder project, cukup buka folder tersebut di PowerShell:

```powershell
cd "D:\Coding\Jalin\JOSUA SKRIPSI PROJEK"
```

Struktur penting:

```
app.py                 → titik masuk aplikasi
requirements.txt       → dependency Python
.env.example           → contoh konfigurasi
sql/local_sai/         → script database
templates/             → halaman HTML
static/                → CSS, JS, gambar, upload
```

---

## 5. Buat virtual environment & install dependency

Dari folder project:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Jika aktivasi venv ditolak oleh PowerShell, jalankan sekali:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Lalu ulangi `.\venv\Scripts\Activate.ps1`.

Jika berhasil, prompt PowerShell biasanya diawali `(venv)`.

---

## 6. Siapkan database

### 6.1 Buat user dan database

Jalankan sebagai superuser `postgres`. Password yang diminta adalah password `postgres` saat install PostgreSQL:

```powershell
psql -U postgres -f sql/local_sai/00_create_database.sql
```

Script ini membuat:

- user `sai_local` dengan password `sai_local_pass`
- database `sai_local`

### 6.2 Schema, data master, user, dan data demo

```powershell
psql -U sai_local -d sai_local -f sql/local_sai/01_schema.sql
psql -U sai_local -d sai_local -f sql/local_sai/02_seed_lookup.sql
psql -U sai_local -d sai_local -f sql/local_sai/03_seed_users.sql
psql -U sai_local -d sai_local -f sql/local_sai/04_seed_demo_flow.sql
```

Atau sekaligus (setelah database dibuat):

```powershell
Get-ChildItem sql/local_sai/0[1-4]*.sql | ForEach-Object { psql -U sai_local -d sai_local -f $_.FullName }
```

Jika muncul error **permission denied**, jalankan sebagai `postgres`:

```powershell
psql -U postgres -d sai_local -f sql/local_sai/05_grant_permissions.sql
```

---

## 7. Isi file `.env`

Salin contoh konfigurasi:

```powershell
copy .env.example .env
```

Buka `.env` dan sesuaikan. Nilai default sudah cocok dengan script SQL di atas.

| Variabel | Isi default | Keterangan |
|----------|-------------|------------|
| `SAI_LOCAL_HOST` | `localhost` | Host PostgreSQL |
| `SAI_LOCAL_PORT` | `5432` | Port PostgreSQL |
| `SAI_LOCAL_USER` | `sai_local` | User database |
| `SAI_LOCAL_PASSWORD` | `sai_local_pass` | Password database |
| `SAI_LOCAL_DATABASE` | `sai_local` | Nama database |
| `SECRET_KEY` | ganti sendiri | Kunci session Flask |
| `APPROVAL_MODE` | `ON` | Mode approval alur review |
| `ALLOW_DEV_LOGIN` | `1` | Izinkan login lokal tanpa Google |

Untuk **coba aplikasi di komputer sendiri**, cukup set `ALLOW_DEV_LOGIN=1`. Login Google tidak wajib.

Jika ingin login Google, isi `GOOGLE_OAUTH_CLIENT_ID` dan `GOOGLE_OAUTH_CLIENT_SECRET` (lihat [bagian 9.2](#92-opsi-b--login-google-oauth)).

---

## 8. Jalankan aplikasi

Pastikan venv sudah aktif, lalu:

```powershell
python app.py
```

Output yang diharapkan kurang lebih:

```
[SAI] Database -> sai_local
[SAI] Google OAuth redirect -> http://127.0.0.1:8000/login/google/authorized
 * Running on http://0.0.0.0:8000
```

Buka browser:

- [http://127.0.0.1:8000](http://127.0.0.1:8000)
- atau [http://localhost:8000](http://localhost:8000)

Untuk menghentikan server: `Ctrl + C` di PowerShell.

---

## 9. Login pertama kali

Email di database harus **sama persis** dengan email yang dipakai login. User demo sudah di-seed di `sql/local_sai/03_seed_users.sql`.

| Email | Role | Kegunaan |
|-------|------|----------|
| `admin.audit@local.test` | Admin Audit | NPA, setting departemen/unit |
| `anggota@local.test` | Anggota | Kertas kerja, draft temuan |
| `ketua@local.test` | Ketua Tim | Review & approve worksheet |
| `vp.audit@local.test` | VP Audit Internal | Review rekomendasi |
| `monitoring@local.test` | Audit Monitoring | Dashboard monitoring |
| `auditee.ets@local.test` | Auditee | Tanggapan & tindak lanjut |

### 9.1 Opsi A — Login development (paling cepat)

Syarat: `ALLOW_DEV_LOGIN=1` di `.env`.

Contoh, login sebagai Anggota:

[http://127.0.0.1:8000/dev/login?email=anggota@local.test](http://127.0.0.1:8000/dev/login?email=anggota@local.test)

Ganti `email=` sesuai akun di tabel di atas. Setelah berhasil, Anda diarahkan ke **Dashboard Monitoring**.

Jangan aktifkan `ALLOW_DEV_LOGIN` di lingkungan produksi.

### 9.2 Opsi B — Login Google OAuth

1. Buka [Google Cloud Console](https://console.cloud.google.com/).
2. Buat project (atau pilih yang sudah ada).
3. Aktifkan **Google Identity / OAuth**.
4. Buat **OAuth 2.0 Client ID** tipe **Web application**.
5. Tambahkan Authorized redirect URI:

   `http://127.0.0.1:8000/login/google/authorized`

6. Salin Client ID dan Client Secret ke `.env`:

```
GOOGLE_OAUTH_CLIENT_ID=....apps.googleusercontent.com
GOOGLE_OAUTH_CLIENT_SECRET=....
redirect_uri_google_dev=http://127.0.0.1:8000/login/google/authorized
```

7. Email akun Google Anda harus ada di tabel `sai_user` / `auth_user`. Update seed, misalnya:

```sql
UPDATE sai_user SET email = 'email.google.anda@gmail.com' WHERE email = 'anggota@local.test';
UPDATE auth_user SET email = 'email.google.anda@gmail.com' WHERE email = 'admin.sai@local.test';
```

8. Restart `python app.py`, buka halaman utama, klik **Login outside. (Google Account)**.

Login Microsoft/Azure di halaman utama **belum tersedia** (akan diarahkan ke halaman info).

---

## 10. Cara memakai aplikasi

Menu yang muncul tergantung role. Alur kerja utama:

```
Admin Audit     → Nama Penugasan Audit (NPA), Departemen, Unit
Anggota         → Kertas Kerja → Temuan → Draft Temuan → Rekomendasi
Ketua Tim       → Review & approve kertas kerja / rekomendasi
VP Audit        → Review & approve rekomendasi
Auditee         → Tanggapan → Tindak Lanjut
Audit Monitoring→ Dashboard & review tindak lanjut
```

Data demo sudah diisi (`sql/local_sai/04_seed_demo_flow.sql`):

```
NPA (id=1) — Audit IT General Controls Q1 2026
  └─ Worksheet Approved (id=1) — auditor: Budi Anggota
       ├─ Temuan audit (id=1)
       ├─ Draft #1 On Progress (id=1) — untuk uji input
       └─ Draft #2 Submitted (id=2)
            ├─ Rekomendasi #1 → Submitted (menunggu auditee)
            ├─ Rekomendasi #2 → Tanggapan Approved (siap tindak lanjut)
            └─ Rekomendasi #3 → Tindak Lanjut Submitted (siap review auditor)
```

Contoh uji cepat:

1. Login sebagai `anggota@local.test` → buka **Form Kertas Kerja** atau **Form Draft Temuan**.
2. Login sebagai `ketua@local.test` → buka **Form Kertas Kerja (Ketua)** untuk review.
3. Login sebagai `auditee.ets@local.test` → buka **Form Tanggapan** / **Form Draft Tindak Lanjut**.
4. Login sebagai `admin.audit@local.test` → buka **Form Nama Penugasan Audit**.

Logout: buka `/logout`.

---

## 11. Reset database

Jika ingin mengulang dari data bersih:

```powershell
psql -U postgres -c "DROP DATABASE IF EXISTS sai_local;"
psql -U postgres -f sql/local_sai/00_create_database.sql
psql -U sai_local -d sai_local -f sql/local_sai/01_schema.sql
psql -U sai_local -d sai_local -f sql/local_sai/02_seed_lookup.sql
psql -U sai_local -d sai_local -f sql/local_sai/03_seed_users.sql
psql -U sai_local -d sai_local -f sql/local_sai/04_seed_demo_flow.sql
```

---

## 12. Troubleshooting

**`python` tidak dikenali**  
Install ulang Python dan centang *Add to PATH*. Buka PowerShell baru.

**`psql` tidak dikenali**  
Tambahkan `C:\Program Files\PostgreSQL\<versi>\bin` ke PATH Windows.

**Gagal koneksi database / password authentication failed**  
Pastikan PostgreSQL berjalan, database `sai_local` sudah dibuat, dan nilai `SAI_LOCAL_*` di `.env` sama dengan script `00_create_database.sql`.

**permission denied for table ...**  
Jalankan `sql/local_sai/05_grant_permissions.sql` sebagai user `postgres`.

**Google OAuth belum dikonfigurasi**  
Isi `GOOGLE_OAUTH_CLIENT_ID` dan `GOOGLE_OAUTH_CLIENT_SECRET`, atau pakai login development (`ALLOW_DEV_LOGIN=1`).

**Setelah login masuk `/enf` (email not found)**  
Email login tidak ada di `sai_user` / `auth_user`, atau role-nya bukan role SAI. Update email di database agar sama dengan akun yang dipakai login.

**Port 8000 sudah dipakai**  
Tutup proses lama, atau hentikan `python app.py` yang masih berjalan (`Ctrl + C`).

**Upload file**  
Folder unggahan: `static/folder/sai`. Format yang diizinkan antara lain: `pdf`, `docx`, `xlsx`, `jpg`, `png`, `zip`.

---

## Stack teknis

- **Backend:** Flask
- **ORM / DB:** SQLAlchemy + PostgreSQL (`psycopg2`)
- **Auth:** Google OAuth 2.0, plus login development opsional
- **Frontend:** Jinja2 templates + Bootstrap (NiceAdmin)
- **Entry point:** `python app.py` → `http://127.0.0.1:8000`

Detail script SQL ada di [`sql/local_sai/README.md`](sql/local_sai/README.md).
