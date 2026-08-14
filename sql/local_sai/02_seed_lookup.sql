-- =============================================================================
-- SAI LOCAL — Langkah 2: Data lookup (departement, unit, kategori, status)
-- =============================================================================

BEGIN;

-- Departement (hindari ID di inactive_data.py: 3,7,8,13,14,15,16,17,19)
INSERT INTO sai_par_departement (id_dept, departement, alias) VALUES
    (1,  'Enterprise Technology Services', 'ETS'),
    (2,  'Card Transaction Management',    'CTM'),
    (4,  'Information Technology',         'ITGM'),
    (5,  'Human Capital Management',       'HCM'),
    (6,  'Finance Accounting Tax',         'FAT'),
    (9,  'Internal Audit',                 'IA'),
    (10, 'Corporate Services',             'CS'),
    (11, 'Procurement',                    'PROC'),
    (12, 'Business Development Operation', 'BDO')
ON CONFLICT (id_dept) DO NOTHING;

SELECT setval('sai_par_departement_id_dept_seq', (SELECT COALESCE(MAX(id_dept), 1) FROM sai_par_departement));

-- Unit (hindari ID di inactive_data.py)
INSERT INTO sai_par_unit (id_unit, id_dept, nama_unit, nama_dept, nama_pic, nomor_tlp, email) VALUES
    (1,  1, 'Core Banking',           'ETS',  'PIC ETS Core',    '08123456001', 'auditee.ets@local.test'),
    (2,  1, 'Network Infrastructure', 'ETS',  'PIC ETS Network', '08123456002', 'auditee.network@local.test'),
    (3,  2, 'Switching Ops',          'CTM',  'PIC CTM Switch',  '08123456003', 'auditee.ctm@local.test'),
    (10, 4, 'App Development',        'ITGM', 'PIC IT Dev',      '08123456010', 'auditee.itgm@local.test'),
    (20, 5, 'Payroll & Benefits',     'HCM',  'PIC HCM',         '08123456020', 'auditee.hcm@local.test')
ON CONFLICT (id_unit) DO NOTHING;

SELECT setval('sai_par_unit_id_unit_seq', (SELECT COALESCE(MAX(id_unit), 1) FROM sai_par_unit));

-- Lookup temuan
INSERT INTO sai_par_jenis_resiko (jenis_resiko) VALUES
    ('Strategis'),
    ('Operasional'),
    ('Keuangan'),
    ('Kepatuhan'),
    ('IT')
ON CONFLICT (jenis_resiko) DO NOTHING;

INSERT INTO sai_par_kategori_isu (kategori_isu) VALUES
    ('Proses'),
    ('People'),
    ('Technology'),
    ('Governance'),
    ('Compliance')
ON CONFLICT (kategori_isu) DO NOTHING;

INSERT INTO sai_par_rating_resiko (rating_resiko) VALUES
    ('Low'),
    ('Medium'),
    ('High'),
    ('Critical')
ON CONFLICT (rating_resiko) DO NOTHING;

INSERT INTO sai_par_status (status) VALUES
    ('On Progress'),
    ('Submitted'),
    ('Approved'),
    ('Rejected'),
    ('Proses'),
    ('Overdue'),
    ('Closed'),
    ('Selesai'),
    ('On Progress CP'),
    ('On Progress CAP')
ON CONFLICT (status) DO NOTHING;

COMMIT;
