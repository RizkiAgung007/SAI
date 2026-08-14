-- =============================================================================
-- SAI LOCAL — Langkah 1: Schema lengkap (login → tindak lanjut)
-- Diselaraskan dengan routes/sai_routes.py & login routes.
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- LOGIN (OPS fallback + SAI user + SAP fallback — semua di DB lokal yang sama)
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS auth_user (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    email       VARCHAR(100) NOT NULL UNIQUE,
    in_or_eks   VARCHAR(100) NOT NULL DEFAULT 'Jalin',
    role        VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS sai_user (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    email       VARCHAR(100) NOT NULL UNIQUE,
    in_or_eks   VARCHAR(100) DEFAULT 'Jalin',
    role        VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS users_admin (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    email       VARCHAR(100) NOT NULL UNIQUE,
    in_or_eks   VARCHAR(100) DEFAULT 'Jalin',
    role        VARCHAR(100) NOT NULL
);

-- ---------------------------------------------------------------------------
-- MASTER / LOOKUP
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS sai_par_departement (
    id_dept     SERIAL PRIMARY KEY,
    departement VARCHAR(50) NOT NULL,
    alias       VARCHAR(10) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS sai_par_unit (
    id_unit     SERIAL PRIMARY KEY,
    id_dept     INTEGER NOT NULL REFERENCES sai_par_departement(id_dept),
    nama_unit   VARCHAR(50) NOT NULL,
    nama_dept   VARCHAR(50) NOT NULL,
    nama_pic    VARCHAR(100),
    nomor_tlp   VARCHAR(20),
    email       VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS sai_par_jenis_resiko (
    id              SERIAL PRIMARY KEY,
    jenis_resiko    VARCHAR(20) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS sai_par_kategori_isu (
    id              SERIAL PRIMARY KEY,
    kategori_isu    VARCHAR(20) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS sai_par_rating_resiko (
    id              SERIAL PRIMARY KEY,
    rating_resiko   VARCHAR(20) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS sai_par_status (
    id      SERIAL PRIMARY KEY,
    status  VARCHAR(20) NOT NULL UNIQUE
);

-- ---------------------------------------------------------------------------
-- NAMA PENUGASAN AUDIT (NPA)
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS sai_par_nama_penugasan (
    id_npa                          SERIAL PRIMARY KEY,
    nama_penugasan_audit            VARCHAR(255) NOT NULL,
    auditor                         VARCHAR(100),
    tahun                           VARCHAR(4),
    ketua_tim                       VARCHAR(100),
    update_person                   VARCHAR(100),
    periode_audit_start_date        DATE,
    periode_audit_end_date          DATE,
    pelaksanaan_audit_start_date    DATE,
    pelaksanaan_audit_end_date      DATE,
    created_at                      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sai_par_evidence_npa (
    id_enpa     SERIAL PRIMARY KEY,
    id_npa      INTEGER NOT NULL REFERENCES sai_par_nama_penugasan(id_npa) ON DELETE CASCADE,
    evidence    VARCHAR(255)
);

-- ---------------------------------------------------------------------------
-- KERTAS KERJA (WORKSHEET)
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS worksheet_kertas_kerja_1 (
    id                   SERIAL PRIMARY KEY,
    nama_penugasan_audit VARCHAR(255) NOT NULL,
    tahun                VARCHAR(4) NOT NULL,
    update_person        VARCHAR(100) NOT NULL,
    status               VARCHAR(20) DEFAULT 'On Progress',
    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    start_periode        DATE NOT NULL,
    end_periode          DATE,
    start_pelaksanaan    DATE,
    ketua_tim            VARCHAR(100),
    end_pelaksanaan      DATE
);
-- Urutan SELECT * disesuaikan template: work[1]=nama, work[2]=tahun,
-- work[3]=update_person, work[9]=ketua_tim

CREATE TABLE IF NOT EXISTS sai_par_evidence_kk (
    id_evidence     SERIAL PRIMARY KEY,
    id_worksheet    INTEGER NOT NULL REFERENCES worksheet_kertas_kerja_1(id) ON DELETE CASCADE,
    evidence        VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS sai_par_temuan_audit_1 (
    id_temuan           SERIAL PRIMARY KEY,
    id_worksheet        INTEGER NOT NULL REFERENCES worksheet_kertas_kerja_1(id) ON DELETE CASCADE,
    audit_objektif      VARCHAR(255) NOT NULL,
    audit_prosedur      VARCHAR(255) NOT NULL,
    rating_audit        VARCHAR(20) NOT NULL,
    hasil_pemeriksaan   VARCHAR(255) NOT NULL,
    kodifikasi_temuan   VARCHAR(255) NOT NULL,
    nama_penugasan      VARCHAR(255) NOT NULL,
    tahun               VARCHAR(4) NOT NULL,
    departement         VARCHAR(50) NOT NULL,
    unit                VARCHAR(50) NOT NULL,
    comment             VARCHAR(255) DEFAULT '',
    evidence            VARCHAR(255),
    created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sai_par_evidence_temuan_1 (
    id_evidence     SERIAL PRIMARY KEY,
    id_temuan       INTEGER NOT NULL REFERENCES sai_par_temuan_audit_1(id_temuan) ON DELETE CASCADE,
    evidence        VARCHAR(255)
);

-- ---------------------------------------------------------------------------
-- DRAFT TEMUAN & REKOMENDASI
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS sai_form_draft_temuan (
    nama_penugasan_audit VARCHAR(255),
    ketua_tim            VARCHAR(100),
    update_person        VARCHAR(100),
    kategori_isu         VARCHAR(20),
    jenis_resiko         VARCHAR(20),
    kegiatan             VARCHAR(255),
    hasil_observasi      VARCHAR(255),
    kriteria             VARCHAR(255),
    kondisi              VARCHAR(255),
    penyebab             VARCHAR(255),
    dampak               VARCHAR(255),
    tahun                VARCHAR(4),
    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    id_worksheet         INTEGER NOT NULL REFERENCES worksheet_kertas_kerja_1(id) ON DELETE CASCADE,
    rating_resiko        VARCHAR(20),
    status_draft         VARCHAR(20) DEFAULT 'On Progress',
    id_draft             SERIAL PRIMARY KEY
);
-- Urutan SELECT * disesuaikan template: draft[0]=nama, [1]=ketua, [2]=anggota,
-- [3]=kategori, [13]=id_worksheet, [14]=rating, [15]=status_draft

CREATE TABLE IF NOT EXISTS sai_par_evidence_draft (
    id_evidence     SERIAL PRIMARY KEY,
    id_draft        INTEGER NOT NULL REFERENCES sai_form_draft_temuan(id_draft) ON DELETE CASCADE,
    evidence        VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS sai_par_rekomendasi_draft (
    id_rekomendasi         SERIAL PRIMARY KEY,
    rekomendasi            VARCHAR(255),
    correction_plan        VARCHAR(255),
    target_date_cp         DATE,
    departement_cp         VARCHAR(50),
    unit_cp                VARCHAR(50),
    status_cp              VARCHAR(20) DEFAULT 'Proses',
    corrective_action_plan VARCHAR(255),
    target_date_cap        DATE,
    departement_cap        VARCHAR(50),
    unit_cap               VARCHAR(50),
    status_cap             VARCHAR(20) DEFAULT 'Proses',
    id_draft               INTEGER NOT NULL REFERENCES sai_form_draft_temuan(id_draft) ON DELETE CASCADE,
    comment                VARCHAR(255) DEFAULT '',
    status_rekomendasi     VARCHAR(50) DEFAULT 'On Progress',
    created_at             TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_person          VARCHAR(100),
    status                 VARCHAR(50)
);
-- Urutan SELECT * disesuaikan template/routes:
-- [1]=rekomendasi, [12]=id_draft, [13]=comment
-- Kolom `status` dipakai route /update_status_tindak_lanjut

-- ---------------------------------------------------------------------------
-- PROGRESS & EVIDENCE TINDAK LANJUT
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS sai_par_progress_rekomendasi (
    id_progress     SERIAL PRIMARY KEY,
    id_draft        INTEGER REFERENCES sai_form_draft_temuan(id_draft) ON DELETE CASCADE,
    id_rekomendasi  INTEGER REFERENCES sai_par_rekomendasi_draft(id_rekomendasi) ON DELETE CASCADE,
    progress        VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS sai_par_progress_rekomendasi_cp (
    id_progress     SERIAL PRIMARY KEY,
    id_draft        INTEGER REFERENCES sai_form_draft_temuan(id_draft) ON DELETE CASCADE,
    id_rekomendasi  INTEGER REFERENCES sai_par_rekomendasi_draft(id_rekomendasi) ON DELETE CASCADE,
    progress        VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS sai_par_progress_rekomendasi_cap (
    id_progress     SERIAL PRIMARY KEY,
    id_draft        INTEGER REFERENCES sai_form_draft_temuan(id_draft) ON DELETE CASCADE,
    id_rekomendasi  INTEGER REFERENCES sai_par_rekomendasi_draft(id_rekomendasi) ON DELETE CASCADE,
    progress        VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS sai_par_evidence_cp (
    id_evidence     SERIAL PRIMARY KEY,
    id_rekomendasi  INTEGER NOT NULL REFERENCES sai_par_rekomendasi_draft(id_rekomendasi) ON DELETE CASCADE,
    evidence        VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS sai_par_evidence_cp_close (
    id_evidence     SERIAL PRIMARY KEY,
    id_rekomendasi  INTEGER NOT NULL REFERENCES sai_par_rekomendasi_draft(id_rekomendasi) ON DELETE CASCADE,
    evidence        VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS sai_par_evidence_cap (
    id_evidence     SERIAL PRIMARY KEY,
    id_rekomendasi  INTEGER NOT NULL REFERENCES sai_par_rekomendasi_draft(id_rekomendasi) ON DELETE CASCADE,
    evidence        VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS sai_par_evidence_cap_close (
    id_evidence     SERIAL PRIMARY KEY,
    id_rekomendasi  INTEGER NOT NULL REFERENCES sai_par_rekomendasi_draft(id_rekomendasi) ON DELETE CASCADE,
    evidence        VARCHAR(255)
);

-- ---------------------------------------------------------------------------
-- INDEX (performa query umum)
-- ---------------------------------------------------------------------------

CREATE INDEX IF NOT EXISTS idx_worksheet_update_person ON worksheet_kertas_kerja_1(update_person);
CREATE INDEX IF NOT EXISTS idx_worksheet_status ON worksheet_kertas_kerja_1(status);
CREATE INDEX IF NOT EXISTS idx_draft_worksheet ON sai_form_draft_temuan(id_worksheet);
CREATE INDEX IF NOT EXISTS idx_rekomendasi_draft ON sai_par_rekomendasi_draft(id_draft);
CREATE INDEX IF NOT EXISTS idx_rekomendasi_status ON sai_par_rekomendasi_draft(status_rekomendasi);
CREATE INDEX IF NOT EXISTS idx_unit_email ON sai_par_unit(email);
CREATE INDEX IF NOT EXISTS idx_sai_user_email ON sai_user(email);
CREATE INDEX IF NOT EXISTS idx_auth_user_email ON auth_user(email);

-- Hak akses untuk user aplikasi (jika tabel dibuat via pgAdmin sebagai postgres)
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO sai_local;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO sai_local;
GRANT USAGE ON SCHEMA public TO sai_local;

COMMIT;
