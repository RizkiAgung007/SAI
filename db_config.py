"""Koneksi database PostgreSQL lokal — modul SAI saja."""
from flask import Blueprint
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from urllib.parse import quote_plus
from psycopg2 import pool as pg_pool
import os

from models.sai_models import Base  # noqa: F401 — register metadata

load_dotenv()

db_config = Blueprint('db_config', __name__)

LOCAL_HOST = os.getenv('SAI_LOCAL_HOST', 'localhost')
LOCAL_PORT = os.getenv('SAI_LOCAL_PORT', '5432')
LOCAL_USER = os.getenv('SAI_LOCAL_USER', 'sai_local')
LOCAL_PASSWORD_RAW = os.getenv('SAI_LOCAL_PASSWORD', 'sai_local_pass')
LOCAL_PASSWORD = quote_plus(LOCAL_PASSWORD_RAW)
LOCAL_DATABASE = os.getenv('SAI_LOCAL_DATABASE', 'sai_local')

LOCAL_DB_URL = (
    f'postgresql://{LOCAL_USER}:{LOCAL_PASSWORD}'
    f'@{LOCAL_HOST}:{LOCAL_PORT}/{LOCAL_DATABASE}'
)

_engine = create_engine(LOCAL_DB_URL, pool_size=10, max_overflow=5)

SessionSAI = sessionmaker(bind=_engine)
SessionOps = SessionSAI
SessionDoj = SessionSAI
SessionProc = SessionSAI
session_sap = SessionSAI
session_JIVA = SessionSAI
session_tms = SessionSAI
engine_sai = _engine
engine_ops = _engine

_pool = pg_pool.SimpleConnectionPool(
    2, 10,
    host=LOCAL_HOST,
    port=LOCAL_PORT,
    user=LOCAL_USER,
    password=LOCAL_PASSWORD_RAW,
    database=LOCAL_DATABASE,
)


def get_db_ops():
    return _pool.getconn()


def release_db_ops(conn):
    return _pool.putconn(conn)


def get_db_doj():
    return _pool.getconn()


def release_db_doj(conn):
    return _pool.putconn(conn)
