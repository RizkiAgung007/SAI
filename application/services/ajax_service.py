"""Service ajax — logika bisnis endpoint AJAX/dropdown."""
import os
import re
import secrets
import json
import logging
import traceback

from pytz import timezone
from config import Config
from sqlalchemy import func, select, text
from datetime import datetime
from dotenv import load_dotenv
from werkzeug.utils import secure_filename
from flask import session, request, url_for
from config import APPROVAL_MODE
from inactive_data import INACTIVE_DEPARTEMENT_IDS, INACTIVE_UNIT_IDS
from direktorat_config import get_director_access
from models import (
    SaiUser,
    SaiParDepartement,
    SaiParUnit,
    SaiParNamaPenugasan,
    SaiParEvidenceNpa,
    WorksheetKertasKerja,
    SaiParEvidenceKk,
    SaiParTemuanAudit,
    SaiParEvidenceTemuan,
    SaiFormDraftTemuan,
    SaiParEvidenceDraft,
    SaiParRekomendasiDraft,
    SaiParProgressRekomendasiCp,
    SaiParProgressRekomendasiCap,
    SaiParEvidenceCp,
    SaiParEvidenceCpClose,
    SaiParEvidenceCap,
    SaiParEvidenceCapClose,
    SaiParRatingResiko,
    SaiParKategoriIsu,
    SaiParJenisResiko,
    SaiParStatus,
)
from application import http as http_resp
from application.repositories.base import open_sai_session, open_ops_session
from application.repositories import data_access as orm
from application.repositories import db_gateway as db_gw

load_dotenv()

def get_data_npa():
    """API endpoint untuk mendapatkan data NPA berdasarkan ID"""
    
    if 'user' not in session:
        return http_resp.json_data({'error': 'Unauthorized'}, status=401)

    user_info = session['user']
    user_name = user_info.get('name')
    
    print(f"get_data_npa called by: {user_name}")
    print(f"Request args: {dict(request.args)}")
    
    id_npa = request.args.get('id_npa')
    print(f"Received id_npa: '{id_npa}'")
    
    if not id_npa or id_npa.strip() == '':
        print("Error: id_npa parameter missing or empty")
        return http_resp.json_data({'error': 'Parameter id_npa diperlukan'}, status=400)

    # Validasi bahwa id_npa adalah angka untuk keamanan
    try:
        id_npa_int = int(id_npa.strip())
        print(f"Validated id_npa: {id_npa_int}")
    except ValueError:
        print(f"Error: Invalid id_npa format: {id_npa}")
        return http_resp.json_data({'error': 'ID NPA harus berupa angka'}, status=400)

    db = open_sai_session()
    
    try:
        # Query tanpa parameter binding - langsung format ke dalam SQL
        print(f"Executing query for id_npa: {id_npa_int}")
        
        npa_main = orm.get_npa(db, id_npa_int)
        rows = [npa_main] if npa_main else []
        
        print(f"Query executed successfully. Found {len(rows)} records")
        
        if not rows:
            print(f"No data found for id_npa: {id_npa_int}")
            return http_resp.json_data({'error': 'Data tidak ditemukan'}, status=404)

        # Debug: Print struktur row pertama
        if rows:
            print(f"Row structure: {len(rows[0])} columns")
            for i, val in enumerate(rows[0]):
                print(f"  Column {i}: {val} (type: {type(val).__name__})")

        evidence_raw = orm.list_evidence_npa(db, id_npa_int)
        
        print(f"Evidence query executed. Found {len(evidence_raw)} evidence files")
        
        evidence = []
        for evd in evidence_raw:
            if len(evd) > 2 and evd[2]:
                evidence.append(evd[2])

        def _fmt_date(val):
            if not val:
                return ''
            if hasattr(val, 'strftime'):
                return val.strftime('%Y-%m-%d')
            return str(val)[:10]

        # Format response — sai_par_nama_penugasan:
        # [0]=id_npa [1]=nama [2]=auditor [3]=tahun [4]=ketua_tim [5]=update_person
        # [6]=periode_start [7]=periode_end [8]=pelaksanaan_start [9]=pelaksanaan_end [10]=created_at
        data = []
        for row in rows:
            try:
                data_item = {
                    'id_npa': row[0],
                    'nama_penugasan': row[1] if len(row) > 1 and row[1] else '',
                    'auditor': user_name,
                    'tahun': str(row[3]) if len(row) > 3 and row[3] else '',
                    'ketua_tim': row[4] if len(row) > 4 and row[4] else '',
                    'evidence': evidence,
                    'periode_audit_start_date': _fmt_date(row[6] if len(row) > 6 else None),
                    'periode_audit_end_date': _fmt_date(row[7] if len(row) > 7 else None),
                    'pelaksanaan_audit_start_date': _fmt_date(row[8] if len(row) > 8 else None),
                    'pelaksanaan_audit_end_date': _fmt_date(row[9] if len(row) > 9 else None),
                }
                data.append(data_item)
            except Exception as format_error:
                print(f"Error formatting row data: {format_error}")
                continue
        
        print(f"Returning {len(data)} data items")
        
        if not data:
            return http_resp.json_data({'error': 'Gagal memformat data'}, status=500)
            
        return http_resp.json_data(data)
    except Exception as e:
        print(f"Database error in get_data_npa: {str(e)}")
        print(f"Error type: {type(e).__name__}")
        import traceback
        traceback.print_exc()
        return http_resp.json_data({'error': f'Terjadi kesalahan database: {str(e)}'}, status=500)
    
    finally:
        db_gw.close(db)

def get_nama_penugasan_audit():

    years           = request.args.get('years')

    db              = open_sai_session()

    rows = db_gw.scalars(db, select(SaiParNamaPenugasan).where(SaiParNamaPenugasan.tahun == years)).all()
    data            = [{'nama_penugasan' : row.nama_penugasan_audit} for row in rows]
    data_json       = json.dumps(data)

    return (data_json)

def get_nama_penugasan():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    # user_name = 'arik'
    # user_email = 'rengstone10@gmail.com'
    # user_role = 'Auditee'

    years           = request.args.get('years')

    db              = open_sai_session()

    if 'Anggota' in user_role:
        query_nama_penugasan    = text(f"select * from worksheet_kertas_kerja_1 where tahun = '{years}' and update_person = '{user_name}'")
    elif 'Ketua Tim' in user_role:
        query_nama_penugasan    = text(f"select * from worksheet_kertas_kerja_1 where tahun = '{years}' and status in ('Submitted')")
    elif 'admin' in user_role:
        query_nama_penugasan    = text(f"select * from worksheet_kertas_kerja_1 where tahun = '{years}'")
    elif 'Auditee' in user_role :
        query_unit              = text(f"select * from sai_par_unit where email = '{user_email}'")
        unit                    = db_gw.execute(db, query_unit).fetchall()

        query_nama_penugasan    = text(f"select \
                                            sfdt.tahun,\
                                            sfdt.nama_penugasan_audit\
                                        from sai_form_draft_temuan sfdt \
                                        left join sai_par_rekomendasi_draft sprd  \
                                            on sprd.id_draft = sfdt.id_draft \
                                            and sfdt.tahun = '{years}'\
                                            and (sprd.unit_cp = '{unit[0][2]}' or sprd.unit_cap = '{unit[0][2]}')\
                                        group by sfdt.tahun, sfdt.nama_penugasan_audit")
        
        get_data        = db_gw.execute(db, query_nama_penugasan)
        data            = [{'nama_penugasan' : row.nama_penugasan_audit} for row in get_data.fetchall()]
        data_json       = json.dumps(data)

        return (data_json)

    get_data        = db_gw.execute(db, query_nama_penugasan)
    data            = [{'id_worksheet' : row.id, 'nama_penugasan' : row.nama_penugasan_audit} for row in get_data.fetchall()]
    data_json       = json.dumps(data)

    return (data_json)

def get_unit():

    db = open_sai_session()
    try:
        alias = request.args.get('alias')
        units = orm.list_unit(db, nama_dept=alias)
        data = [{'id_unit': row.id_unit, 'nama_unit': row.nama_unit} for row in units]
        return http_resp.json_data(data)
    except Exception as e:
        print(f"Error get_unit: {e}")
        return http_resp.json_data([])
    finally:
        db_gw.close(db)

def get_nama_anggota():

    db = open_sai_session()
    tahun           = request.args.get('tahun')
    nama_penugasan  = request.args.get('nama_penugasan')
    query           = text(f"select update_person from sai_form_draft_temuan where tahun = '{tahun}' and nama_penugasan_audit = '{nama_penugasan}'\
                    order by update_person")
    get_data    = db_gw.execute(db, query)
    data        = [{'update_person' : row.update_person} for row in get_data.fetchall()]
    data_json   = json.dumps(data)
    pure_json   = json.loads(data_json)
    print(pure_json)
    return (pure_json)

def get_penugasan():

    db = open_sai_session()
    tahun           = request.args.get('tahun')
    query           = text(f"select nama_penugasan_audit from sai_form_draft_temuan where tahun = '{tahun}'\
                        group by nama_penugasan_audit order by nama_penugasan_audit")
    get_data        = db_gw.execute(db, query)
    data            = [{'nama_penugasan' : row.nama_penugasan_audit} for row in get_data.fetchall()]
    data_json       = json.dumps(data)
    pure_json       = json.loads(data_json)
    print(pure_json)
    return (pure_json)

def get_judul_kondisi():
    
    db = open_sai_session()
    tahun = request.args.get('tahun')
    nama_penugasan = request.args.get('nama_penugasan')
    nama_anggota = request.args.get('nama_anggota')

    query_text = text(f"""
        SELECT DISTINCT kondisi
        FROM sai_form_draft_temuan
        WHERE tahun = '{tahun}'
        AND nama_penugasan_audit = '{nama_penugasan}'
        And update_person = '{nama_anggota}'
    """)

    result = db_gw.execute(db, query_text).fetchall()
    db_gw.close(db)

    data = [{'kondisi': row[0]} for row in result]
    return http_resp.json_data(data)
def get_auditor():

    db = open_sai_session()
    tahun           = request.args.get('year')
    nama_penugasan  = request.args.get('nama_penugasan')

    query       = text(f"select * from worksheet_kertas_kerja_1 where tahun = '{tahun}' and nama_penugasan_audit = '{nama_penugasan}'")

    get_data    = db_gw.execute(db, query)
    data        = [{'auditor' : row.update_person} for row in get_data.fetchall()]
    data_json   = json.dumps(data)
    pure_json   = json.loads(data_json)
    print(pure_json)
    return (pure_json)

