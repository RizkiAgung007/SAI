"""Kepemilikan pengisian CP/CAP berdasarkan unit auditee."""
from __future__ import annotations

from typing import Any


def _norm(value: Any) -> str:
    return (str(value) if value is not None else '').strip().lower()


def _roles(user_role) -> list[str]:
    if user_role is None:
        return []
    if isinstance(user_role, (list, tuple, set)):
        return [str(r).strip() for r in user_role if str(r).strip()]
    return [str(user_role).strip()]


def resolve_cp_cap_rights(db, orm, user_email, user_role, rekomendasi) -> dict:
    """Tentukan hak edit CP/CAP untuk user terhadap satu rekomendasi.

    - Auditee: hanya sisi yang unit-nya cocok dengan unit_cp / unit_cap.
    - Bukan Auditee (reviewer/admin): tidak edit lewat form auditee → keduanya False
      kecuali role admin yang jarang memakai form ini; untuk safety Auditee-only True path.
    - Jika unit CP = unit CAP = unit user → boleh keduanya.
    """
    unit_cp = getattr(rekomendasi, 'unit_cp', None)
    unit_cap = getattr(rekomendasi, 'unit_cap', None)
    if rekomendasi is not None and not hasattr(rekomendasi, 'unit_cp'):
        # tuple/indexable fallback: [4]=dept_cp [5]=unit_cp [9]=dept_cap [10]=unit_cap
        try:
            unit_cp = rekomendasi[5]
            unit_cap = rekomendasi[10]
        except Exception:
            pass

    roles = _roles(user_role)
    is_auditee = any(r.lower() == 'auditee' for r in roles)

    result = {
        'can_edit_cp': False,
        'can_edit_cap': False,
        'user_unit': None,
        'unit_cp': (str(unit_cp).strip() if unit_cp else '') or '',
        'unit_cap': (str(unit_cap).strip() if unit_cap else '') or '',
        'is_auditee': is_auditee,
    }

    if not is_auditee:
        # Form tanggapan/tindak lanjut auditee: non-auditee tidak mengisi
        return result

    pic = orm.get_unit_by_email(db, (user_email or '').strip())
    if not pic:
        # fallback case-insensitive
        from sqlalchemy import func, select
        from models import SaiParUnit
        email = (user_email or '').strip().lower()
        pic = db.scalars(
            select(SaiParUnit).where(func.lower(SaiParUnit.email) == email)
        ).first()

    if not pic:
        return result

    user_unit = (pic.nama_unit or '').strip()
    result['user_unit'] = user_unit
    u = _norm(user_unit)

    if result['unit_cp'] and u == _norm(result['unit_cp']):
        result['can_edit_cp'] = True
    if result['unit_cap'] and u == _norm(result['unit_cap']):
        result['can_edit_cap'] = True

    return result


def side_cp_complete(plan, target_date, evidence_count: int, has_new: bool = False) -> bool:
    return bool((plan or '').strip() and target_date and ((evidence_count or 0) > 0 or has_new))


def side_cap_complete(plan, target_date, evidence_count: int, has_new: bool = False) -> bool:
    return bool((plan or '').strip() and target_date and ((evidence_count or 0) > 0 or has_new))


def progress_side_complete(progress, evidence_count: int, has_new: bool = False) -> bool:
    text = '' if progress is None else str(progress).strip()
    return bool(text and ((evidence_count or 0) > 0 or has_new))
