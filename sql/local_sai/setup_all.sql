-- =============================================================================
-- SAI LOCAL — Jalankan semua script sekaligus (setelah 00_create_database.sql)
-- psql -U sai_local -d sai_local -f sql/local_sai/setup_all.sql
-- =============================================================================

\i sql/local_sai/01_schema.sql
\i sql/local_sai/02_seed_lookup.sql
\i sql/local_sai/03_seed_users.sql
\i sql/local_sai/04_seed_demo_flow.sql
