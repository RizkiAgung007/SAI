"""Helper membuka session database SAI/Ops."""
from db_config import SessionSAI, SessionOps


def open_sai_session():
    return SessionSAI()


def open_ops_session():
    return SessionOps()


def execute(db, statement, params=None):
    if params is None:
        return db.execute(statement)
    return db.execute(statement, params)


def commit(db):
    db.commit()


def close(db):
    db.close()
