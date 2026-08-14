-- =============================================================================
-- SAI LOCAL — Langkah 0: Buat database & user PostgreSQL
-- Jalankan sebagai superuser (postgres), di luar transaksi aplikasi.
--
--   psql -U postgres -f sql/local_sai/00_create_database.sql
-- =============================================================================

-- Sesuaikan password sebelum dijalankan di mesin Anda
CREATE USER sai_local WITH PASSWORD 'sai_local_pass';

CREATE DATABASE sai_local
    OWNER sai_local
    ENCODING 'UTF8'
    TEMPLATE template0;

GRANT ALL PRIVILEGES ON DATABASE sai_local TO sai_local;

-- Koneksi ke database baru lalu jalankan script 01–04:
--   psql -U sai_local -d sai_local -f sql/local_sai/01_schema.sql
--   psql -U sai_local -d sai_local -f sql/local_sai/02_seed_lookup.sql
--   psql -U sai_local -d sai_local -f sql/local_sai/03_seed_users.sql
--   psql -U sai_local -d sai_local -f sql/local_sai/04_seed_demo_flow.sql
