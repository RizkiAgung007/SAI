"""Helper query ORM — API tipis di atas session SQLAlchemy."""
from sqlalchemy import func, select

from models.sai_models import (
    SaiFormDraftTemuan,
    SaiParDepartement,
    SaiParEvidenceCap,
    SaiParEvidenceCapClose,
    SaiParEvidenceCp,
    SaiParEvidenceCpClose,
    SaiParEvidenceDraft,
    SaiParEvidenceKk,
    SaiParEvidenceNpa,
    SaiParEvidenceTemuan,
    SaiParJenisResiko,
    SaiParKategoriIsu,
    SaiParNamaPenugasan,
    SaiParProgressRekomendasiCap,
    SaiParProgressRekomendasiCp,
    SaiParRatingResiko,
    SaiParRekomendasiDraft,
    SaiParStatus,
    SaiParTemuanAudit,
    SaiParUnit,
    SaiUser,
    WorksheetKertasKerja,
)


def scalars_all(db, stmt):
    return db.scalars(stmt).all()


def scalars_one_or_none(db, stmt):
    return db.scalars(stmt).first()


# ---- Lookup / master ----

def list_ketua_tim(db):
    return scalars_all(
        db,
        select(SaiUser).where(SaiUser.role == 'Ketua Tim').order_by(SaiUser.name),
    )


def list_ketua_tim_like(db):
    return scalars_all(
        db,
        select(SaiUser).where(SaiUser.role.like('%Ketua Tim%')).order_by(SaiUser.name),
    )


def list_departement(db, exclude_ids=None, order_by_alias=True):
    stmt = select(SaiParDepartement)
    if exclude_ids:
        stmt = stmt.where(SaiParDepartement.id_dept.notin_(tuple(exclude_ids)))
    if order_by_alias:
        stmt = stmt.order_by(SaiParDepartement.alias)
    return scalars_all(db, stmt)


def list_unit(db, exclude_ids=None, nama_dept=None):
    stmt = select(SaiParUnit)
    if exclude_ids:
        stmt = stmt.where(SaiParUnit.id_unit.notin_(tuple(exclude_ids)))
    if nama_dept:
        stmt = stmt.where(SaiParUnit.nama_dept == nama_dept)
    stmt = stmt.order_by(SaiParUnit.nama_unit)
    return scalars_all(db, stmt)


def get_unit_by_email(db, email):
    return scalars_one_or_none(
        db,
        select(SaiParUnit).where(SaiParUnit.email == email),
    )


def list_rating_resiko(db):
    return scalars_all(db, select(SaiParRatingResiko).order_by(SaiParRatingResiko.rating_resiko))


def list_kategori_isu(db):
    return scalars_all(db, select(SaiParKategoriIsu).order_by(SaiParKategoriIsu.kategori_isu))


def list_jenis_resiko(db):
    return scalars_all(db, select(SaiParJenisResiko).order_by(SaiParJenisResiko.jenis_resiko))


def list_status(db):
    return scalars_all(db, select(SaiParStatus).order_by(SaiParStatus.status))


# ---- NPA ----

def list_npa_for_auditor(db, user_name):
    return scalars_all(
        db,
        select(SaiParNamaPenugasan)
        .where(SaiParNamaPenugasan.auditor.like(f'%{user_name}%'))
        .order_by(SaiParNamaPenugasan.id_npa.desc()),
    )


def list_all_npa(db):
    return scalars_all(
        db,
        select(SaiParNamaPenugasan).order_by(SaiParNamaPenugasan.id_npa.desc()),
    )


def get_npa(db, id_npa):
    if id_npa is None or id_npa == '':
        return None
    return db.get(SaiParNamaPenugasan, int(id_npa))


def list_evidence_npa(db, id_npa):
    if id_npa is None or id_npa == '':
        return []
    return scalars_all(
        db,
        select(SaiParEvidenceNpa).where(SaiParEvidenceNpa.id_npa == int(id_npa)),
    )


# ---- Worksheet ----

def list_worksheets_by_person(db, user_name):
    return scalars_all(
        db,
        select(WorksheetKertasKerja)
        .where(WorksheetKertasKerja.update_person == user_name)
        .order_by(WorksheetKertasKerja.tahun.desc()),
    )


def list_worksheets_submitted(db):
    return scalars_all(
        db,
        select(WorksheetKertasKerja)
        .where(WorksheetKertasKerja.status.in_(['Submitted']))
        .order_by(WorksheetKertasKerja.tahun.desc()),
    )


def get_worksheet(db, worksheet_id):
    if worksheet_id is None or worksheet_id == '':
        return None
    return db.get(WorksheetKertasKerja, int(worksheet_id))


def list_evidence_kk(db, id_worksheet):
    if id_worksheet is None or id_worksheet == '':
        return []
    return scalars_all(
        db,
        select(SaiParEvidenceKk).where(SaiParEvidenceKk.id_worksheet == int(id_worksheet)),
    )


def list_temuan_by_worksheet(db, id_worksheet):
    if id_worksheet is None or id_worksheet == '':
        return []
    return scalars_all(
        db,
        select(SaiParTemuanAudit).where(SaiParTemuanAudit.id_worksheet == int(id_worksheet)),
    )


def get_temuan(db, id_temuan):
    if id_temuan is None or id_temuan == '':
        return None
    return db.get(SaiParTemuanAudit, int(id_temuan))


def list_evidence_temuan(db, id_temuan):
    if id_temuan is None or id_temuan == '':
        return []
    return scalars_all(
        db,
        select(SaiParEvidenceTemuan).where(SaiParEvidenceTemuan.id_temuan == int(id_temuan)),
    )


def next_temuan_id(db):
    current = db.scalar(select(func.coalesce(func.max(SaiParTemuanAudit.id_temuan), 0)))
    return int(current or 0) + 1


# ---- Draft / rekomendasi ----

def get_draft(db, id_draft):
    if id_draft is None or id_draft == '':
        return None
    return db.get(SaiFormDraftTemuan, int(id_draft))


def list_evidence_draft(db, id_draft):
    if id_draft is None or id_draft == '':
        return []
    return scalars_all(
        db,
        select(SaiParEvidenceDraft).where(SaiParEvidenceDraft.id_draft == int(id_draft)),
    )


def count_evidence_draft(db, id_draft):
    if id_draft is None or id_draft == '':
        return 0
    return db.scalar(
        select(func.count()).select_from(SaiParEvidenceDraft).where(
            SaiParEvidenceDraft.id_draft == int(id_draft)
        )
    ) or 0


def get_rekomendasi(db, id_rekomendasi):
    if id_rekomendasi is None or id_rekomendasi == '':
        return None
    return db.get(SaiParRekomendasiDraft, int(id_rekomendasi))


def list_rekomendasi_by_draft(db, id_draft):
    if id_draft is None or id_draft == '':
        return []
    return scalars_all(
        db,
        select(SaiParRekomendasiDraft).where(
            SaiParRekomendasiDraft.id_draft == int(id_draft)
        ),
    )


def list_draft_years(db):
    return [
        row[0]
        for row in db.execute(
            select(SaiFormDraftTemuan.tahun)
            .distinct()
            .order_by(SaiFormDraftTemuan.tahun.desc())
        ).all()
        if row[0]
    ]


def count_evidence_cp(db, id_rekomendasi):
    return db.scalar(
        select(func.count()).select_from(SaiParEvidenceCp).where(
            SaiParEvidenceCp.id_rekomendasi == int(id_rekomendasi)
        )
    ) or 0


def count_evidence_cap(db, id_rekomendasi):
    return db.scalar(
        select(func.count()).select_from(SaiParEvidenceCap).where(
            SaiParEvidenceCap.id_rekomendasi == int(id_rekomendasi)
        )
    ) or 0


def count_evidence_cp_close(db, id_rekomendasi):
    return db.scalar(
        select(func.count()).select_from(SaiParEvidenceCpClose).where(
            SaiParEvidenceCpClose.id_rekomendasi == int(id_rekomendasi)
        )
    ) or 0


def count_evidence_cap_close(db, id_rekomendasi):
    return db.scalar(
        select(func.count()).select_from(SaiParEvidenceCapClose).where(
            SaiParEvidenceCapClose.id_rekomendasi == int(id_rekomendasi)
        )
    ) or 0


def list_progress_cp(db, id_rekomendasi):
    return scalars_all(
        db,
        select(SaiParProgressRekomendasiCp).where(
            SaiParProgressRekomendasiCp.id_rekomendasi == int(id_rekomendasi)
        ),
    )


def list_progress_cap(db, id_rekomendasi):
    return scalars_all(
        db,
        select(SaiParProgressRekomendasiCap).where(
            SaiParProgressRekomendasiCap.id_rekomendasi == int(id_rekomendasi)
        ),
    )


def list_evidence_cp(db, id_rekomendasi):
    return scalars_all(
        db,
        select(SaiParEvidenceCp).where(SaiParEvidenceCp.id_rekomendasi == int(id_rekomendasi)),
    )


def list_evidence_cap(db, id_rekomendasi):
    return scalars_all(
        db,
        select(SaiParEvidenceCap).where(SaiParEvidenceCap.id_rekomendasi == int(id_rekomendasi)),
    )


def list_evidence_cp_close(db, id_rekomendasi):
    return scalars_all(
        db,
        select(SaiParEvidenceCpClose).where(
            SaiParEvidenceCpClose.id_rekomendasi == int(id_rekomendasi)
        ),
    )


def list_evidence_cap_close(db, id_rekomendasi):
    return scalars_all(
        db,
        select(SaiParEvidenceCapClose).where(
            SaiParEvidenceCapClose.id_rekomendasi == int(id_rekomendasi)
        ),
    )
