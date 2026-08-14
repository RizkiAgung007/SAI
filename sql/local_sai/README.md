# Setup Database Lokal SAI

Panduan menjalankan modul **Sistem Audit Internal (SAI)** di PostgreSQL lokal, dari login hingga tindak lanjut.

## Prasyarat

- PostgreSQL 13+ terinstall
- Python + dependency Flask project
- `psql` CLI tersedia

## Langkah 1 — Buat database

```powershell
psql -U postgres -f sql/local_sai/00_create_database.sql
```

## Langkah 2 — Jalankan schema & seed data

```powershell
cd "D:\Coding\Jalin\JOSUA SKRIPSI"

psql -U sai_local -d sai_local -f sql/local_sai/01_schema.sql
psql -U sai_local -d sai_local -f sql/local_sai/02_seed_lookup.sql
psql -U sai_local -d sai_local -f sql/local_sai/03_seed_users.sql
psql -U sai_local -d sai_local -f sql/local_sai/04_seed_demo_flow.sql
```

Atau satu perintah (setelah DB dibuat):

```powershell
Get-ChildItem sql/local_sai/0[1-4]*.sql | ForEach-Object { psql -U sai_local -d sai_local -f $_.FullName }
```

## Langkah 3 — Aktifkan config lokal

1. Salin `.env.local.example` → merge ke `.env`
2. Isi kredensial Google OAuth di `.env` (`GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`)
3. **Penting:** Ganti email di `03_seed_users.sql` (atau update langsung di DB) agar sesuai akun Google Anda:

```sql
UPDATE sai_user SET email = 'email.google.anda@gmail.com' WHERE email = 'anggota@local.test';
UPDATE auth_user SET email = 'email.google.anda@gmail.com' WHERE email = 'admin.sai@local.test';
```

## Langkah 4 — Jalankan aplikasi

```powershell
python app.py
```

Buka `http://localhost:8000` → login OAuth → redirect ke Dashboard Tindak Lanjut.

---

## Akun demo (default)

| Email | Role | Kegunaan |
|-------|------|----------|
| `admin.audit@local.test` | Admin Audit | NPA, Setting Dept/Unit/User |
| `anggota@local.test` | Anggota | Kertas Kerja, Draft Temuan |
| `ketua@local.test` | Ketua Tim | Review & Approve Worksheet |
| `vp.audit@local.test` | VP Audit Internal | Review rekomendasi |
| `monitoring@local.test` | Audit Monitoring | Dashboard monitoring |
| `auditee.ets@local.test` | Auditee | Tanggapan & Tindak Lanjut (unit ETS) |

## Alur demo yang sudah di-seed

```
NPA (id=1)
  └─ Worksheet Approved (id=1) — auditor: Budi Anggota
       ├─ Temuan audit (id=1)
       ├─ Draft #1 On Progress (id=1) — untuk uji input
       └─ Draft #2 Submitted (id=2)
            ├─ Rekomendasi #1 → status Submitted (menunggu auditee)
            ├─ Rekomendasi #2 → Tanggapan Approved (siap tindak lanjut)
            └─ Rekomendasi #3 → Tindak Lanjut Submitted (siap review auditor)
```

## Struktur file SQL

| File | Isi |
|------|-----|
| `00_create_database.sql` | Buat user & database `sai_local` |
| `01_schema.sql` | 22 tabel (login + transaksi + lookup) |
| `02_seed_lookup.sql` | Departement, unit, kategori, status |
| `03_seed_users.sql` | User semua role untuk login |
| `04_seed_demo_flow.sql` | Data demo alur lengkap |

## Config database

Aplikasi memakai `db_config.py` yang terhubung ke database lokal `sai_local` (variabel `SAI_LOCAL_*` di `.env`).

## Reset database

```powershell
psql -U postgres -c "DROP DATABASE IF EXISTS sai_local;"
psql -U postgres -f sql/local_sai/00_create_database.sql
# ulangi langkah 2
```
