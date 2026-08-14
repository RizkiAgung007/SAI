-- Jalankan di database sai_local sebagai user postgres (Query Tool)
-- Memperbaiki: permission denied for table ... saat app connect sebagai sai_local

GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO sai_local;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO sai_local;
GRANT USAGE ON SCHEMA public TO sai_local;

ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO sai_local;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO sai_local;

-- Ubah owner semua tabel ke sai_local (opsional, lebih aman)
DO $$
DECLARE r RECORD;
BEGIN
    FOR r IN SELECT tablename FROM pg_tables WHERE schemaname = 'public'
    LOOP
        EXECUTE 'ALTER TABLE public.' || quote_ident(r.tablename) || ' OWNER TO sai_local';
    END LOOP;
    FOR r IN SELECT sequence_name FROM information_schema.sequences WHERE sequence_schema = 'public'
    LOOP
        EXECUTE 'ALTER SEQUENCE public.' || quote_ident(r.sequence_name) || ' OWNER TO sai_local';
    END LOOP;
END $$;
