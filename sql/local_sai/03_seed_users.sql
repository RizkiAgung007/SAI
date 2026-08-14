-- =============================================================================
-- SAI LOCAL — Langkah 3: User untuk semua role (login)
--
-- PENTING: Ganti email di bawah dengan email Google/Azure Anda agar OAuth login
--          bisa resolve user. Contoh: 'rizki@gmail.com' → email akun OAuth Anda.
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- auth_user  → dicek pertama oleh login (SessionOps)
-- ---------------------------------------------------------------------------
INSERT INTO auth_user (id, name, email, in_or_eks, role) VALUES
    (1, 'Rizki Hardian',   'admin.sai@local.test',       'Jalin', 'admin'),
    (2, 'Maya Kusuma',     'admin.audit@local.test',     'Jalin', 'Admin Audit')
ON CONFLICT (email) DO UPDATE SET
    name = EXCLUDED.name,
    role = EXCLUDED.role;

-- ---------------------------------------------------------------------------
-- sai_user  → dicek kedua oleh login (SessionSAI)
-- Role dipisah koma jika multi-role: 'Anggota, Audit Monitoring'
-- Nama = nama orang biasa (bukan role / angka identitas)
-- ---------------------------------------------------------------------------
INSERT INTO sai_user (id, name, email, in_or_eks, role) VALUES
    (1,  'Budi Santoso',      'anggota@local.test',         'Jalin', 'Anggota'),
    (2,  'Siti Rahayu',       'ketua@local.test',           'Jalin', 'Ketua Tim'),
    (3,  'Andi Wijaya',       'vp.audit@local.test',        'Jalin', 'VP Audit Internal'),
    (4,  'Dewi Lestari',      'monitoring@local.test',      'Jalin', 'Audit Monitoring'),
    (5,  'Rina Putri',        'auditee.ets@local.test',     'Jalin', 'Auditee'),
    (6,  'Agus Pratama',      'auditee.ctm@local.test',     'Jalin', 'Auditee'),
    (7,  'Maya Kusuma',       'admin.audit@local.test',     'Jalin', 'Admin Audit'),
    (8,  'Rizki Hardian',     'admin.sai@local.test',       'Jalin', 'admin'),
    (9,  'Eko Prasetyo',      'anggota2@local.test',        'Jalin', 'Anggota'),
    (10, 'Fitri Handayani',   'ketua2@local.test',          'Jalin', 'Ketua Tim')
ON CONFLICT (email) DO UPDATE SET
    name = EXCLUDED.name,
    role = EXCLUDED.role,
    in_or_eks = EXCLUDED.in_or_eks;

SELECT setval('auth_user_id_seq',       (SELECT COALESCE(MAX(id), 1) FROM auth_user));
SELECT setval('sai_user_id_seq',        (SELECT COALESCE(MAX(id), 1) FROM sai_user));

COMMIT;

-- Verifikasi
-- SELECT name, email, role FROM sai_user ORDER BY id;
-- SELECT name, email, role FROM auth_user ORDER BY id;
