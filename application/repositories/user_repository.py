"""Repository user — auth_user, sai_user, dan PIC unit."""
from sqlalchemy import select

from db_config import SessionSAI, SessionOps
from models import AuthUser, SaiUser, SaiParUnit
from models import orm_helpers as orm


def find_auth_user_by_email(email):
    db = SessionOps()
    try:
        return db.scalars(select(AuthUser).where(AuthUser.email == email)).first()
    finally:
        db.close()


def find_sai_user_by_email(email):
    db = SessionSAI()
    try:
        return db.scalars(select(SaiUser).where(SaiUser.email == email)).first()
    finally:
        db.close()


def find_pic_unit_by_email(email):
    db = SessionSAI()
    try:
        return db.scalars(select(SaiParUnit).where(SaiParUnit.email == email)).first()
    finally:
        db.close()


def list_ketua_tim(db):
    return orm.list_ketua_tim(db)


def list_ketua_tim_like(db):
    return orm.list_ketua_tim_like(db)
