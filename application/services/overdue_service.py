"""Service overdue — pengecekan tanggal target CP/CAP."""
import time
from datetime import date

from sqlalchemy import text

from application.repositories.base import open_sai_session
from application.repositories import db_gateway as db_gw


def run_check_date():
    while True:
        try:
            correction_date_check()
            corrective_date_check()
        except Exception as e:
            print(f"[sai_otomatic] skip: {e}")
        time.sleep(60)


def correction_date_check():
    db = open_sai_session()
    try:
        result = db_gw.execute(db, text('SELECT * FROM sai_par_rekomendasi_draft')).fetchall()
        for row in result:
            if row.target_date_cp and row.status_cp == 'Proses':
                if row.target_date_cp < date.today():
                    db_gw.execute(db, 
                        text(
                            "UPDATE sai_par_rekomendasi_draft "
                            "SET status_cp = 'Overdue' WHERE id_rekomendasi = :id"
                        ),
                        {'id': row.id_rekomendasi},
                    )
                    db_gw.commit(db)
    finally:
        db_gw.close(db)


def corrective_date_check():
    db = open_sai_session()
    try:
        result = db_gw.execute(db, text('SELECT * FROM sai_par_rekomendasi_draft')).fetchall()
        for row in result:
            if row.target_date_cap and row.status_cap == 'Proses':
                if row.target_date_cap < date.today():
                    db_gw.execute(db, 
                        text(
                            "UPDATE sai_par_rekomendasi_draft "
                            "SET status_cap = 'Overdue' WHERE id_rekomendasi = :id"
                        ),
                        {'id': row.id_rekomendasi},
                    )
                    db_gw.commit(db)
    finally:
        db_gw.close(db)
