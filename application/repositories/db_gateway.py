"""Gateway eksekusi SQL mentah untuk service."""
from sqlalchemy import text


def execute(db, statement, params=None):
    if params is None:
        return db.execute(statement)
    return db.execute(statement, params)


def execute_text(db, sql: str, params=None):
    return execute(db, text(sql), params)


def scalars(db, statement):
    return db.scalars(statement)


def scalar(db, statement):
    return db.scalar(statement)


def commit(db):
    db.commit()


def rollback(db):
    db.rollback()


def close(db):
    db.close()


def add(db, entity):
    db.add(entity)


def flush(db):
    db.flush()


def delete(db, entity):
    db.delete(entity)


def get(db, model, ident):
    return db.get(model, ident)


def fetchall(result):
    return result.fetchall()


def fetchone(result):
    return result.fetchone()
