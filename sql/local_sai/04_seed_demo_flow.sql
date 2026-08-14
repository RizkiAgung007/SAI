-- =============================================================================
-- SAI LOCAL — Langkah 4: Data demo alur lengkap
-- Login → NPA → Kertas Kerja → Draft Temuan → Rekomendasi → Auditee → Tindak Lanjut
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- 1. NAMA PENUGASAN AUDIT
-- ---------------------------------------------------------------------------
INSERT INTO sai_par_nama_penugasan (
    id_npa, nama_penugasan_audit, auditor, tahun, ketua_tim,
    update_person, periode_audit_start_date, periode_audit_end_date,
    pelaksanaan_audit_start_date, pelaksanaan_audit_end_date, created_at
) VALUES (
    1,
    'Audit IT General Controls Q1 2026',
    'Budi Anggota,Eko Anggota 2',
    '2026',
    'Siti Ketua Tim',
    'Admin Audit SAI',
    '2026-01-01', '2026-03-31',
    '2026-01-15', '2026-02-28',
    '2026-01-15 08:00:00'
) ON CONFLICT (id_npa) DO NOTHING;

INSERT INTO sai_par_evidence_npa (id_enpa, id_npa, evidence) VALUES
    (1, 1, '20260115080000-surat_penugasan.pdf')
ON CONFLICT (id_enpa) DO NOTHING;

-- ---------------------------------------------------------------------------
-- 2. KERTAS KERJA (sudah Approved — siap buat draft temuan)
-- ---------------------------------------------------------------------------
INSERT INTO worksheet_kertas_kerja_1 (
    id, nama_penugasan_audit, tahun, update_person, ketua_tim, status,
    created_at, start_periode, end_periode, start_pelaksanaan, end_pelaksanaan
) VALUES (
    1,
    'Audit IT General Controls Q1 2026',
    '2026',
    'Budi Anggota',
    'Siti Ketua Tim',
    'Approved',
    '2026-01-20 10:00:00',
    '2026-01-01', '2026-03-31',
    '2026-01-15', '2026-02-28'
) ON CONFLICT (id) DO NOTHING;

INSERT INTO sai_par_evidence_kk (id_evidence, id_worksheet, evidence) VALUES
    (1, 1, '20260120100000-worksheet-evidence.pdf')
ON CONFLICT (id_evidence) DO NOTHING;

-- ---------------------------------------------------------------------------
-- 3. TEMUAN AUDIT (di kertas kerja)
-- ---------------------------------------------------------------------------
INSERT INTO sai_par_temuan_audit_1 (
    id_temuan, id_worksheet, audit_objektif, audit_prosedur,
    rating_audit, hasil_pemeriksaan, kodifikasi_temuan,
    nama_penugasan, tahun, departement, unit, comment, evidence, created_at
) VALUES (
    1, 1,
    'Memastikan kontrol akses sistem terkelola dengan baik',
    'Review user access list dan sampling approval matrix',
    'High',
    'Ditemukan akun inactive masih aktif',
    'TEM-2026-001',
    'Audit IT General Controls Q1 2026', '2026',
    'ETS', 'Core Banking', '', NULL,
    '2026-01-22 14:00:00'
) ON CONFLICT (id_temuan) DO NOTHING;

INSERT INTO sai_par_evidence_temuan_1 (id_evidence, id_temuan, evidence) VALUES
    (1, 1, '20260122140000-screenshot-access-list.png')
ON CONFLICT (id_evidence) DO NOTHING;

-- ---------------------------------------------------------------------------
-- 4. DRAFT TEMUAN #1 — On Progress (untuk testing input auditor)
-- ---------------------------------------------------------------------------
INSERT INTO sai_form_draft_temuan (
    id_draft, id_worksheet, nama_penugasan_audit, ketua_tim, update_person,
    kategori_isu, jenis_resiko, kegiatan, hasil_observasi,
    kriteria, kondisi, penyebab, dampak, tahun, rating_resiko,
    status_draft, created_at
) VALUES (
    1, 1,
    'Audit IT General Controls Q1 2026', 'Siti Ketua Tim', 'Budi Anggota',
    'Technology', 'IT',
    'Review Access Management',
    'Akun user resign masih aktif di 3 sistem',
    'Kebijakan IAM mensyaratkan revoke akses H+1 setelah offboarding',
    '5 akun ex-employee masih aktif',
    'Proses offboarding tidak terintegrasi dengan IAM',
    'Risiko unauthorized access dan pelanggaran data',
    '2026', 'High',
    'On Progress',
    '2026-02-01 09:00:00'
) ON CONFLICT (id_draft) DO NOTHING;

INSERT INTO sai_par_evidence_draft (id_evidence, id_draft, evidence) VALUES
    (1, 1, '20260201090000-draft-evidence-1.pdf')
ON CONFLICT (id_evidence) DO NOTHING;

-- ---------------------------------------------------------------------------
-- 5. DRAFT TEMUAN #2 — Submitted + Rekomendasi (alur auditee & tindak lanjut)
-- ---------------------------------------------------------------------------
INSERT INTO sai_form_draft_temuan (
    id_draft, id_worksheet, nama_penugasan_audit, ketua_tim, update_person,
    kategori_isu, jenis_resiko, kegiatan, hasil_observasi,
    kriteria, kondisi, penyebab, dampak, tahun, rating_resiko,
    status_draft, created_at
) VALUES (
    2, 1,
    'Audit IT General Controls Q1 2026', 'Siti Ketua Tim', 'Budi Anggota',
    'Compliance', 'Kepatuhan',
    'Review Change Management',
    'Perubahan produksi tanpa CR ticket',
    'Semua perubahan prod wajib melalui CAB approval',
    '2 perubahan tanpa CR ticket ditemukan',
    'Tim dev bypass process saat hotfix',
    'Risiko downtime dan audit finding regulator',
    '2026', 'Medium',
    'Submitted',
    '2026-02-05 11:00:00'
) ON CONFLICT (id_draft) DO NOTHING;

-- Rekomendasi #1 — menunggu tanggapan auditee
INSERT INTO sai_par_rekomendasi_draft (
    id_rekomendasi, id_draft, rekomendasi,
    correction_plan, target_date_cp, departement_cp, unit_cp, status_cp,
    corrective_action_plan, target_date_cap, departement_cap, unit_cap, status_cap,
    comment, status_rekomendasi, created_at, update_person
) VALUES (
    1, 2,
    'Segera revoke semua akun ex-employee dan implementasi automated deprovisioning',
    NULL, NULL, 'ETS', 'Core Banking', 'Proses',
    NULL, NULL, 'ETS', 'Core Banking', 'Proses',
    '', 'Submitted',
    '2026-02-05 11:30:00', 'Budi Anggota'
) ON CONFLICT (id_rekomendasi) DO NOTHING;

-- Rekomendasi #2 — sudah ditanggapi auditee, siap tindak lanjut
INSERT INTO sai_par_rekomendasi_draft (
    id_rekomendasi, id_draft, rekomendasi,
    correction_plan, target_date_cp, departement_cp, unit_cp, status_cp,
    corrective_action_plan, target_date_cap, departement_cap, unit_cap, status_cap,
    comment, status_rekomendasi, created_at, update_person
) VALUES (
    2, 2,
    'Wajibkan CR ticket untuk setiap deployment produksi',
    'Audit ulang 2 deployment dan buat CR retroaktif',
    '2026-03-15', 'ETS', 'Core Banking', 'Proses',
    'Integrasi pipeline CI/CD dengan ITSM untuk block deploy tanpa CR',
    '2026-06-30', 'ETS', 'Core Banking', 'Proses',
    '', 'Tanggapan Approved',
    '2026-02-10 14:00:00', 'Budi Anggota'
) ON CONFLICT (id_rekomendasi) DO NOTHING;

INSERT INTO sai_par_evidence_cp (id_evidence, id_rekomendasi, evidence) VALUES
    (1, 2, '20260210140000-cr-retroaktif.pdf')
ON CONFLICT (id_evidence) DO NOTHING;

INSERT INTO sai_par_evidence_cap (id_evidence, id_rekomendasi, evidence) VALUES
    (1, 2, '20260210140000-rencana-integrasi-cicd.pdf')
ON CONFLICT (id_evidence) DO NOTHING;

-- Rekomendasi #3 — tindak lanjut sudah disubmit auditee
INSERT INTO sai_par_rekomendasi_draft (
    id_rekomendasi, id_draft, rekomendasi,
    correction_plan, target_date_cp, departement_cp, unit_cp, status_cp,
    corrective_action_plan, target_date_cap, departement_cap, unit_cap, status_cap,
    comment, status_rekomendasi, created_at, update_person
) VALUES (
    3, 2,
    'Lakukan quarterly access review untuk semua privileged account',
    'Revoke 5 akun inactive dan dokumentasikan hasil review',
    '2026-02-28', 'ETS', 'Core Banking', 'Proses',
    'Otomatisasi quarterly access review via IAM tool',
    '2026-05-31', 'ETS', 'Core Banking', 'Proses',
    '', 'Tindak Lanjut Submitted',
    '2026-02-15 09:00:00', 'Budi Anggota'
) ON CONFLICT (id_rekomendasi) DO NOTHING;

INSERT INTO sai_par_progress_rekomendasi_cp (id_progress, id_draft, id_rekomendasi, progress) VALUES
    (1, 2, 3, '5 akun inactive sudah di-revoke pada 20 Feb 2026')
ON CONFLICT (id_progress) DO NOTHING;

INSERT INTO sai_par_progress_rekomendasi_cap (id_progress, id_draft, id_rekomendasi, progress) VALUES
    (1, 2, 3, 'POC integrasi IAM dengan ServiceNow dimulai')
ON CONFLICT (id_progress) DO NOTHING;

INSERT INTO sai_par_evidence_cp_close (id_evidence, id_rekomendasi, evidence) VALUES
    (1, 3, '20260220090000-bukti-revoke-akun.pdf')
ON CONFLICT (id_evidence) DO NOTHING;

INSERT INTO sai_par_evidence_cap_close (id_evidence, id_rekomendasi, evidence) VALUES
    (1, 3, '20260220090000-poc-iam-servicenow.pdf')
ON CONFLICT (id_evidence) DO NOTHING;

INSERT INTO sai_par_progress_rekomendasi (id_progress, id_draft, id_rekomendasi, progress) VALUES
    (1, 2, 3, 'Review auditor: progress CP sudah sesuai target')
ON CONFLICT (id_progress) DO NOTHING;

-- ---------------------------------------------------------------------------
-- Reset sequences agar insert berikutnya tidak bentrok
-- ---------------------------------------------------------------------------
SELECT setval('sai_par_nama_penugasan_id_npa_seq',        (SELECT COALESCE(MAX(id_npa), 1)        FROM sai_par_nama_penugasan));
SELECT setval('sai_par_evidence_npa_id_enpa_seq',         (SELECT COALESCE(MAX(id_enpa), 1)       FROM sai_par_evidence_npa));
SELECT setval('worksheet_kertas_kerja_1_id_seq',         (SELECT COALESCE(MAX(id), 1)           FROM worksheet_kertas_kerja_1));
SELECT setval('sai_par_evidence_kk_id_evidence_seq',     (SELECT COALESCE(MAX(id_evidence), 1)   FROM sai_par_evidence_kk));
SELECT setval('sai_par_temuan_audit_1_id_temuan_seq',    (SELECT COALESCE(MAX(id_temuan), 1)     FROM sai_par_temuan_audit_1));
SELECT setval('sai_par_evidence_temuan_1_id_evidence_seq', (SELECT COALESCE(MAX(id_evidence), 1) FROM sai_par_evidence_temuan_1));
SELECT setval('sai_form_draft_temuan_id_draft_seq',      (SELECT COALESCE(MAX(id_draft), 1)      FROM sai_form_draft_temuan));
SELECT setval('sai_par_evidence_draft_id_evidence_seq',  (SELECT COALESCE(MAX(id_evidence), 1)   FROM sai_par_evidence_draft));
SELECT setval('sai_par_rekomendasi_draft_id_rekomendasi_seq', (SELECT COALESCE(MAX(id_rekomendasi), 1) FROM sai_par_rekomendasi_draft));
SELECT setval('sai_par_progress_rekomendasi_id_progress_seq',    (SELECT COALESCE(MAX(id_progress), 1) FROM sai_par_progress_rekomendasi));
SELECT setval('sai_par_progress_rekomendasi_cp_id_progress_seq', (SELECT COALESCE(MAX(id_progress), 1) FROM sai_par_progress_rekomendasi_cp));
SELECT setval('sai_par_progress_rekomendasi_cap_id_progress_seq',(SELECT COALESCE(MAX(id_progress), 1) FROM sai_par_progress_rekomendasi_cap));
SELECT setval('sai_par_evidence_cp_id_evidence_seq',       (SELECT COALESCE(MAX(id_evidence), 1) FROM sai_par_evidence_cp));
SELECT setval('sai_par_evidence_cap_id_evidence_seq',      (SELECT COALESCE(MAX(id_evidence), 1) FROM sai_par_evidence_cap));
SELECT setval('sai_par_evidence_cp_close_id_evidence_seq', (SELECT COALESCE(MAX(id_evidence), 1) FROM sai_par_evidence_cp_close));
SELECT setval('sai_par_evidence_cap_close_id_evidence_seq',(SELECT COALESCE(MAX(id_evidence), 1) FROM sai_par_evidence_cap_close));

COMMIT;

-- ---------------------------------------------------------------------------
-- Ringkasan demo flow
-- ---------------------------------------------------------------------------
-- Login sebagai:
--   anggota@local.test      → Kertas Kerja, Draft Temuan (id_draft=1 On Progress)
--   ketua@local.test        → Review Kertas Kerja
--   auditee.ets@local.test  → Draft Temuan Auditee (rekomendasi id=1,2,3)
--   monitoring@local.test   → Dashboard Tindak Lanjut
--   admin.audit@local.test  → Nama Penugasan Audit, Setting
