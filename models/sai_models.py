"""
ORM models SAI — kolom mengikuti sql/local_sai/01_schema.sql.

IndexableMixin membuat objek model tetap bisa diakses seperti hasil SELECT *
lama (row[0], row[1], ...) supaya template/route yang masih pakai index
tidak pecah selama migrasi bertahap.
"""
from datetime import datetime

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class IndexableMixin:
    """Akses kolom via index (urutan tabel) atau nama string."""

    def __getitem__(self, key):
        columns = list(self.__table__.columns.keys())
        if isinstance(key, int):
            if key < 0:
                key += len(columns)
            if key < 0 or key >= len(columns):
                raise IndexError(key)
            return getattr(self, columns[key])
        if isinstance(key, str):
            return getattr(self, key)
        raise TypeError(f'Invalid key type: {type(key)!r}')

    def __iter__(self):
        for col in self.__table__.columns.keys():
            yield getattr(self, col)

    def get(self, key, default=None):
        try:
            return self[key]
        except (AttributeError, IndexError, KeyError):
            return default

    def keys(self):
        return list(self.__table__.columns.keys())

    def __len__(self):
        return len(self.__table__.columns)

    def to_dict(self):
        return {c: getattr(self, c) for c in self.keys()}


# ---------------------------------------------------------------------------
# LOGIN
# ---------------------------------------------------------------------------

class AuthUser(IndexableMixin, Base):
    __tablename__ = 'auth_user'

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), nullable=False, unique=True)
    in_or_eks = Column(String(100), nullable=False, default='Jalin')
    role = Column(String(100), nullable=False)


class SaiUser(IndexableMixin, Base):
    __tablename__ = 'sai_user'

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), nullable=False, unique=True)
    in_or_eks = Column(String(100), default='Jalin')
    role = Column(String(100), nullable=False)


class UsersAdmin(IndexableMixin, Base):
    __tablename__ = 'users_admin'

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), nullable=False, unique=True)
    in_or_eks = Column(String(100), default='Jalin')
    role = Column(String(100), nullable=False)


# ---------------------------------------------------------------------------
# MASTER / LOOKUP
# ---------------------------------------------------------------------------

class SaiParDepartement(IndexableMixin, Base):
    __tablename__ = 'sai_par_departement'

    id_dept = Column(Integer, primary_key=True)
    departement = Column(String(50), nullable=False)
    alias = Column(String(10), nullable=False, unique=True)

    units = relationship('SaiParUnit', back_populates='departement_rel')


class SaiParUnit(IndexableMixin, Base):
    __tablename__ = 'sai_par_unit'

    id_unit = Column(Integer, primary_key=True)
    id_dept = Column(Integer, ForeignKey('sai_par_departement.id_dept'), nullable=False)
    nama_unit = Column(String(50), nullable=False)
    nama_dept = Column(String(50), nullable=False)
    nama_pic = Column(String(100))
    nomor_tlp = Column(String(20))
    email = Column(String(50))

    departement_rel = relationship('SaiParDepartement', back_populates='units')


class SaiParJenisResiko(IndexableMixin, Base):
    __tablename__ = 'sai_par_jenis_resiko'

    id = Column(Integer, primary_key=True)
    jenis_resiko = Column(String(20), nullable=False, unique=True)


class SaiParKategoriIsu(IndexableMixin, Base):
    __tablename__ = 'sai_par_kategori_isu'

    id = Column(Integer, primary_key=True)
    kategori_isu = Column(String(20), nullable=False, unique=True)


class SaiParRatingResiko(IndexableMixin, Base):
    __tablename__ = 'sai_par_rating_resiko'

    id = Column(Integer, primary_key=True)
    rating_resiko = Column(String(20), nullable=False, unique=True)


class SaiParStatus(IndexableMixin, Base):
    __tablename__ = 'sai_par_status'

    id = Column(Integer, primary_key=True)
    status = Column(String(20), nullable=False, unique=True)


# ---------------------------------------------------------------------------
# NPA
# ---------------------------------------------------------------------------

class SaiParNamaPenugasan(IndexableMixin, Base):
    __tablename__ = 'sai_par_nama_penugasan'

    id_npa = Column(Integer, primary_key=True)
    nama_penugasan_audit = Column(String(255), nullable=False)
    auditor = Column(String(100))
    tahun = Column(String(4))
    ketua_tim = Column(String(100))
    update_person = Column(String(100))
    periode_audit_start_date = Column(Date)
    periode_audit_end_date = Column(Date)
    pelaksanaan_audit_start_date = Column(Date)
    pelaksanaan_audit_end_date = Column(Date)
    created_at = Column(DateTime, default=datetime.utcnow)

    evidences = relationship(
        'SaiParEvidenceNpa',
        back_populates='npa',
        cascade='all, delete-orphan',
    )


class SaiParEvidenceNpa(IndexableMixin, Base):
    __tablename__ = 'sai_par_evidence_npa'

    id_enpa = Column(Integer, primary_key=True)
    id_npa = Column(Integer, ForeignKey('sai_par_nama_penugasan.id_npa', ondelete='CASCADE'), nullable=False)
    evidence = Column(String(255))

    npa = relationship('SaiParNamaPenugasan', back_populates='evidences')


# ---------------------------------------------------------------------------
# KERTAS KERJA
# ---------------------------------------------------------------------------

class WorksheetKertasKerja(IndexableMixin, Base):
    __tablename__ = 'worksheet_kertas_kerja_1'

    id = Column(Integer, primary_key=True)
    nama_penugasan_audit = Column(String(255), nullable=False)
    tahun = Column(String(4), nullable=False)
    update_person = Column(String(100), nullable=False)
    status = Column(String(20), default='On Progress')
    created_at = Column(DateTime, default=datetime.utcnow)
    start_periode = Column(Date, nullable=False)
    end_periode = Column(Date)
    start_pelaksanaan = Column(Date)
    ketua_tim = Column(String(100))
    end_pelaksanaan = Column(Date)

    evidences = relationship(
        'SaiParEvidenceKk',
        back_populates='worksheet',
        cascade='all, delete-orphan',
    )
    temuans = relationship(
        'SaiParTemuanAudit',
        back_populates='worksheet',
        cascade='all, delete-orphan',
    )
    drafts = relationship(
        'SaiFormDraftTemuan',
        back_populates='worksheet',
        cascade='all, delete-orphan',
    )


class SaiParEvidenceKk(IndexableMixin, Base):
    __tablename__ = 'sai_par_evidence_kk'

    id_evidence = Column(Integer, primary_key=True)
    id_worksheet = Column(Integer, ForeignKey('worksheet_kertas_kerja_1.id', ondelete='CASCADE'), nullable=False)
    evidence = Column(String(255))

    worksheet = relationship('WorksheetKertasKerja', back_populates='evidences')


class SaiParTemuanAudit(IndexableMixin, Base):
    __tablename__ = 'sai_par_temuan_audit_1'

    id_temuan = Column(Integer, primary_key=True)
    id_worksheet = Column(Integer, ForeignKey('worksheet_kertas_kerja_1.id', ondelete='CASCADE'), nullable=False)
    audit_objektif = Column(String(255), nullable=False)
    audit_prosedur = Column(String(255), nullable=False)
    rating_audit = Column(String(20), nullable=False)
    hasil_pemeriksaan = Column(String(255), nullable=False)
    kodifikasi_temuan = Column(String(255), nullable=False)
    nama_penugasan = Column(String(255), nullable=False)
    tahun = Column(String(4), nullable=False)
    departement = Column(String(50), nullable=False)
    unit = Column(String(50), nullable=False)
    comment = Column(String(255), default='')
    evidence = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)

    worksheet = relationship('WorksheetKertasKerja', back_populates='temuans')
    evidences = relationship(
        'SaiParEvidenceTemuan',
        back_populates='temuan',
        cascade='all, delete-orphan',
    )


class SaiParEvidenceTemuan(IndexableMixin, Base):
    __tablename__ = 'sai_par_evidence_temuan_1'

    id_evidence = Column(Integer, primary_key=True)
    id_temuan = Column(Integer, ForeignKey('sai_par_temuan_audit_1.id_temuan', ondelete='CASCADE'), nullable=False)
    evidence = Column(String(255))

    temuan = relationship('SaiParTemuanAudit', back_populates='evidences')


# ---------------------------------------------------------------------------
# DRAFT & REKOMENDASI
# ---------------------------------------------------------------------------

class SaiFormDraftTemuan(IndexableMixin, Base):
    __tablename__ = 'sai_form_draft_temuan'

    # Urutan kolom harus sama dengan schema (SELECT * lama)
    nama_penugasan_audit = Column(String(255))
    ketua_tim = Column(String(100))
    update_person = Column(String(100))
    kategori_isu = Column(String(20))
    jenis_resiko = Column(String(20))
    kegiatan = Column(String(255))
    hasil_observasi = Column(String(255))
    kriteria = Column(String(255))
    kondisi = Column(String(255))
    penyebab = Column(String(255))
    dampak = Column(String(255))
    tahun = Column(String(4))
    created_at = Column(DateTime, default=datetime.utcnow)
    id_worksheet = Column(Integer, ForeignKey('worksheet_kertas_kerja_1.id', ondelete='CASCADE'), nullable=False)
    rating_resiko = Column(String(20))
    status_draft = Column(String(20), default='On Progress')
    id_draft = Column(Integer, primary_key=True)

    worksheet = relationship('WorksheetKertasKerja', back_populates='drafts')
    evidences = relationship(
        'SaiParEvidenceDraft',
        back_populates='draft',
        cascade='all, delete-orphan',
    )
    rekomendasis = relationship(
        'SaiParRekomendasiDraft',
        back_populates='draft',
        cascade='all, delete-orphan',
    )


class SaiParEvidenceDraft(IndexableMixin, Base):
    __tablename__ = 'sai_par_evidence_draft'

    id_evidence = Column(Integer, primary_key=True)
    id_draft = Column(Integer, ForeignKey('sai_form_draft_temuan.id_draft', ondelete='CASCADE'), nullable=False)
    evidence = Column(String(255))

    draft = relationship('SaiFormDraftTemuan', back_populates='evidences')


class SaiParRekomendasiDraft(IndexableMixin, Base):
    __tablename__ = 'sai_par_rekomendasi_draft'

    id_rekomendasi = Column(Integer, primary_key=True)
    rekomendasi = Column(String(255))
    correction_plan = Column(String(255))
    target_date_cp = Column(Date)
    departement_cp = Column(String(50))
    unit_cp = Column(String(50))
    status_cp = Column(String(20), default='Proses')
    corrective_action_plan = Column(String(255))
    target_date_cap = Column(Date)
    departement_cap = Column(String(50))
    unit_cap = Column(String(50))
    status_cap = Column(String(20), default='Proses')
    id_draft = Column(Integer, ForeignKey('sai_form_draft_temuan.id_draft', ondelete='CASCADE'), nullable=False)
    comment = Column(String(255), default='')
    status_rekomendasi = Column(String(50), default='On Progress')
    created_at = Column(DateTime, default=datetime.utcnow)
    update_person = Column(String(100))
    status = Column(String(50))

    draft = relationship('SaiFormDraftTemuan', back_populates='rekomendasis')


# ---------------------------------------------------------------------------
# PROGRESS & EVIDENCE TINDAK LANJUT
# ---------------------------------------------------------------------------

class SaiParProgressRekomendasi(IndexableMixin, Base):
    __tablename__ = 'sai_par_progress_rekomendasi'

    id_progress = Column(Integer, primary_key=True)
    id_draft = Column(Integer, ForeignKey('sai_form_draft_temuan.id_draft', ondelete='CASCADE'))
    id_rekomendasi = Column(Integer, ForeignKey('sai_par_rekomendasi_draft.id_rekomendasi', ondelete='CASCADE'))
    progress = Column(String(255))


class SaiParProgressRekomendasiCp(IndexableMixin, Base):
    __tablename__ = 'sai_par_progress_rekomendasi_cp'

    id_progress = Column(Integer, primary_key=True)
    id_draft = Column(Integer, ForeignKey('sai_form_draft_temuan.id_draft', ondelete='CASCADE'))
    id_rekomendasi = Column(Integer, ForeignKey('sai_par_rekomendasi_draft.id_rekomendasi', ondelete='CASCADE'))
    progress = Column(String(255))


class SaiParProgressRekomendasiCap(IndexableMixin, Base):
    __tablename__ = 'sai_par_progress_rekomendasi_cap'

    id_progress = Column(Integer, primary_key=True)
    id_draft = Column(Integer, ForeignKey('sai_form_draft_temuan.id_draft', ondelete='CASCADE'))
    id_rekomendasi = Column(Integer, ForeignKey('sai_par_rekomendasi_draft.id_rekomendasi', ondelete='CASCADE'))
    progress = Column(String(255))


class SaiParEvidenceCp(IndexableMixin, Base):
    __tablename__ = 'sai_par_evidence_cp'

    id_evidence = Column(Integer, primary_key=True)
    id_rekomendasi = Column(Integer, ForeignKey('sai_par_rekomendasi_draft.id_rekomendasi', ondelete='CASCADE'), nullable=False)
    evidence = Column(String(255))


class SaiParEvidenceCpClose(IndexableMixin, Base):
    __tablename__ = 'sai_par_evidence_cp_close'

    id_evidence = Column(Integer, primary_key=True)
    id_rekomendasi = Column(Integer, ForeignKey('sai_par_rekomendasi_draft.id_rekomendasi', ondelete='CASCADE'), nullable=False)
    evidence = Column(String(255))


class SaiParEvidenceCap(IndexableMixin, Base):
    __tablename__ = 'sai_par_evidence_cap'

    id_evidence = Column(Integer, primary_key=True)
    id_rekomendasi = Column(Integer, ForeignKey('sai_par_rekomendasi_draft.id_rekomendasi', ondelete='CASCADE'), nullable=False)
    evidence = Column(String(255))


class SaiParEvidenceCapClose(IndexableMixin, Base):
    __tablename__ = 'sai_par_evidence_cap_close'

    id_evidence = Column(Integer, primary_key=True)
    id_rekomendasi = Column(Integer, ForeignKey('sai_par_rekomendasi_draft.id_rekomendasi', ondelete='CASCADE'), nullable=False)
    evidence = Column(String(255))
