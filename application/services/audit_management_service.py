"""Service audit management — logika bisnis penugasan dan master data."""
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

def nama_penugasan_audit():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    data = db_gw.scalars(db, select(SaiParNamaPenugasan).order_by(SaiParNamaPenugasan.nama_penugasan_audit)).all()

    years = []
    for dt in data:
        years.append(dt[3])
    years = list(set(years))
    years.sort(reverse=True)

    print(data)

    ketua = orm.list_ketua_tim_like(db)
    tim = db_gw.scalars(db, select(SaiUser).where(SaiUser.role.like('%Anggota%')).order_by(SaiUser.name)).all()

    if request.method == 'POST':
        tahun           = request.form.get('tahun')
        nama_penugasan  = request.form.get('nama_penugasan')

        stmt = select(SaiParNamaPenugasan)
        if tahun is not None and nama_penugasan is None:
            stmt = stmt.where(SaiParNamaPenugasan.tahun == tahun)
        elif tahun is not None and nama_penugasan is not None:
            stmt = stmt.where(
                SaiParNamaPenugasan.tahun == tahun,
                SaiParNamaPenugasan.nama_penugasan_audit == nama_penugasan,
            )
        
        npa = db_gw.scalars(db, stmt).all()
        return http_resp.template('/menu_sai/nama_penugasan_audit.html', years = years, tim = tim, npa = npa, ketua = ketua, user_name = user_name, user_email = user_email, role = user_role)
    else:
        if request.args.get('id_npa'):
            id_npa = request.args.get('id_npa')
            npa_obj = orm.get_npa(db, id_npa)
            npa = [npa_obj] if npa_obj else []
        else :
            npa = None
        return http_resp.template('/menu_sai/nama_penugasan_audit.html', years = years, tim = tim, npa = npa, ketua = ketua, user_name = user_name, user_email = user_email, role = user_role)

def tambah_nama_penugasan_audit():
    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()
    
    try:
        from application.evidence_required import require_upload

        # Validasi mandatory evidence di sisi server
        evidence = request.files.getlist('evidence')
        bad = require_upload(evidence, 'Gagal! File Evidence wajib diisi.')
        if bad:
            db_gw.close(db)
            return bad

        next_id = (db_gw.scalar(db, select(func.coalesce(func.max(SaiParNamaPenugasan.id_npa), 0))) or 0) + 1

        auditor_raw = request.form.getlist('auditor')
        auditor = ','.join(auditor_raw)

        npa_row = SaiParNamaPenugasan(
            id_npa=next_id,
            nama_penugasan_audit=request.form.get('nama_penugasan'),
            auditor=auditor,
            tahun=request.form.get('tahun'),
            ketua_tim=request.form.get('ketua_tim'),
            periode_audit_start_date=request.form.get('start_periode'),
            periode_audit_end_date=request.form.get('end_periode'),
            pelaksanaan_audit_start_date=request.form.get('start_pelaksanaan'),
            pelaksanaan_audit_end_date=request.form.get('end_pelaksanaan'),
            created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            update_person=user_name,
        )
        db_gw.add(db, npa_row)
        db_gw.commit(db)

        id_npa = npa_row.id_npa
        
        upload_dir = os.path.dirname(Config.UPLOAD_FOLDER_SAI)
        if not os.path.exists(upload_dir):
            os.makedirs(upload_dir)
        
        # simpan evidence dipastikan tereksekusi karena sudah divalidasi di atas
        next_evidence_id = (db_gw.scalar(db, select(func.coalesce(func.max(SaiParEvidenceNpa.id_enpa), 0))) or 0) + 1
        
        filetime = str(datetime.now().strftime('%Y%m%d%H%M%S'))

        for file in evidence:
            if file.filename != '':
                filename = secure_filename(filetime + '-' + file.filename)
                filepath = os.path.join(Config.UPLOAD_FOLDER_SAI, filename)
                
                file_dir = os.path.dirname(filepath)
                if not os.path.exists(file_dir):
                    os.makedirs(file_dir)
                
                file.save(filepath)

                db_gw.add(db, SaiParEvidenceNpa(id_enpa=next_evidence_id, evidence=filename, id_npa=id_npa))
                next_evidence_id += 1
                    
        db_gw.commit(db)
        db_gw.close(db)
        return http_resp.redirect_to('sai_routes.nama_penugasan_audit')
    except Exception as e:
        db_gw.rollback(db)
        db_gw.close(db)
        print(f"Kesalahan: {str(e)}")
        return f"Terjadi kesalahan: {str(e)}", 500

def ensure_dir_exists(directory):
    if not os.path.exists(directory):
        os.makedirs(directory)

def form_edit_nama_penugasan_audit():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_npa = request.args.get('id_npa')

    npa_obj = orm.get_npa(db, id_npa)
    npa = [npa_obj] if npa_obj else []
    ketua = orm.list_ketua_tim_like(db)
    tim = db_gw.scalars(db, select(SaiUser).where(SaiUser.role.like('%Anggota%')).order_by(SaiUser.name)).all()
    evidence = orm.list_evidence_npa(db, id_npa)

    if request.method == 'POST':

        id_npa      = request.form.get('id_npa')
        auditor_raw = request.form.getlist('auditor')
        auditor     = ','.join(auditor_raw)
        query = text('update sai_par_nama_penugasan set nama_penugasan_audit = :nama_penugasan, auditor = :auditor, tahun = :tahun\
                    , ketua_tim = :ketua_tim, periode_audit_start_date = :start_periode, periode_audit_end_date = :end_periode,\
                    pelaksanaan_audit_start_date = :start_pelaksanaan, pelaksanaan_audit_end_date = :end_pelaksanaan, created_at = :created_at, update_person = :update_person\
                    where id_npa = :id_npa')
        param = {
            'id_npa'            : id_npa
            ,'nama_penugasan'   : request.form.get('nama_penugasan')
            ,'auditor'          : auditor
            ,'tahun'            : request.form.get('tahun')
            ,'ketua_tim'        : request.form.get('ketua_tim')
            ,'start_periode'    : request.form.get('start_periode')
            ,'end_periode'      : request.form.get('end_periode')
            ,'start_pelaksanaan': request.form.get('start_pelaksanaan')
            ,'end_pelaksanaan'  : request.form.get('end_pelaksanaan')
            ,'created_at'       : datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ,'update_person'    : user_name
        }

        db_gw.execute(db, query, param)

        from application.evidence_required import require_existing_or_upload

        # Evidence tidak boleh kosong: harus ada yang tersimpan atau file baru
        evidence_files = request.files.getlist('evidence')
        existing_count = len(orm.list_evidence_npa(db, id_npa) or [])
        bad = require_existing_or_upload(
            existing_count,
            evidence_files,
            'Gagal! File Evidence wajib diisi (minimal 1 file pada penugasan).',
        )
        if bad:
            db_gw.close(db)
            return bad

        filetime = str(datetime.now().strftime('%Y%m%d%H%M%S'))
        for file in evidence_files:
            if file.filename != '':
                filename = secure_filename(filetime + '-' + file.filename)
                filepath = os.path.join(Config.UPLOAD_FOLDER_SAI, filename)
                file.save(filepath)
                db_gw.add(db, SaiParEvidenceNpa(evidence=filename, id_npa=id_npa))

        db_gw.commit(db)
        db_gw.close(db)

        return http_resp.redirect_to('sai_routes.nama_penugasan_audit')
    else :
        return http_resp.template('/menu_sai/form_edit_nama_penugasan_audit.html', npa = npa, ketua = ketua, tim = tim, evidence = evidence, user_name = user_name, user_email = user_email, role = user_role)

def form_view_nama_penugasan_audit():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_npa = request.args.get('id_npa')

    npa_obj = orm.get_npa(db, id_npa)
    npa = [npa_obj] if npa_obj else []
    evidence = orm.list_evidence_npa(db, id_npa)

    auditor = (npa[0][2] or '').split(',') if npa else []

    return http_resp.template('/menu_sai/form_view_nama_penugasan_audit.html', npa = npa, auditor = auditor, evidence = evidence, user_name = user_name, user_email = user_email, role = user_role)

def hapus_nama_penugasan_audit():

    db = open_sai_session()

    id_npa = request.args.get('id_npa')

    npa_obj = orm.get_npa(db, id_npa)
    if npa_obj:
        db_gw.delete(db, npa_obj)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.nama_penugasan_audit')
def hapus_evidence_npa():
    
    db = open_sai_session()
    
    id_npa = request.args.get('id_npa')
    id_enpa = request.args.get('id_enpa')

    from application.evidence_required import reject_delete_last

    existing = orm.list_evidence_npa(db, id_npa) or []
    if len(existing) <= 1:
        db_gw.close(db)
        return reject_delete_last('Gagal! Evidence penugasan tidak boleh dikosongkan. Minimal 1 file harus tetap ada.')
    
    ev = db_gw.get(db, SaiParEvidenceNpa, int(id_enpa)) if id_enpa else None
    if ev:
        db_gw.delete(db, ev)
    db_gw.commit(db)
    db_gw.close(db)
    
    return http_resp.redirect_to('sai_routes.form_edit_nama_penugasan_audit', id_npa = id_npa)
def setting_departement():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()


    departement = db_gw.scalars(db, select(SaiParDepartement).order_by(SaiParDepartement.departement)).all()
    if request.method == 'POST' :
        return http_resp.template('/menu_sai/setting_departement.html')
    else :
        return http_resp.template('/menu_sai/setting_departement.html', departement = departement, user_name = user_name, user_email = user_email, role = user_role)

def tambah_departement():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    if request.method == 'POST' :

        db_gw.add(db, SaiParDepartement(
            departement=request.form.get('departement'),
            alias=request.form.get('alias'),
        ))
        db_gw.commit(db)
        db_gw.close(db)

        return http_resp.redirect_url('/setting_departement')
    else :
        return http_resp.template('/menu_sai/form_tambah_departement.html', user_name = user_name, user_email = user_email, role = user_role)

def update_departement():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()
    if request.method == 'POST' :

        dept = db_gw.get(db, SaiParDepartement, int(request.form.get('id_dept')))
        if dept:
            dept.departement = request.form.get('departement')
            dept.alias = request.form.get('alias')
        db_gw.commit(db)
        db_gw.close(db)

        return http_resp.redirect_url('/setting_departement')
    else :
        id_dept = request.args.get('id_departement')
        dept_obj = db_gw.get(db, SaiParDepartement, int(id_dept)) if id_dept else None
        departement = [dept_obj] if dept_obj else []
        return http_resp.template('/menu_sai/form_update_departement.html', departement = departement, user_name = user_name, user_email = user_email, role = user_role)

def delete_departement():

    db = open_sai_session()

    id_departement = request.args.get('id_departement')

    dept = db_gw.get(db, SaiParDepartement, int(id_departement)) if id_departement else None
    if dept:
        db_gw.delete(db, dept)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_url('/setting_departement')
def setting_unit():
    
    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    unit = orm.list_unit(db)
    if request.method == 'POST' :
        return http_resp.template('/menu_sai/setting_unit.html')
    else :
        return http_resp.template('/menu_sai/setting_unit.html', unit = unit, user_name = user_name, user_email = user_email, role = user_role)

def tambah_unit():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    if request.method == 'POST' :

        db_gw.add(db, SaiParUnit(
            nama_unit=request.form.get('unit'),
            id_dept=request.form.get('id_dept'),
            nama_dept=request.form.get('departement'),
            nama_pic=request.form.get('pic'),
            nomor_tlp=request.form.get('nomor_tlp'),
            email=request.form.get('email'),
        ))
        db_gw.commit(db)
        db_gw.close(db)

        return http_resp.redirect_url('/setting_unit')
    else :
        departement = db_gw.scalars(db, select(SaiParDepartement).order_by(SaiParDepartement.departement)).all()

        db_ops = open_ops_session()
        query_ops = text("select distinct name from auth_user order by name")
        pic = db_ops.execute(query_ops).fetchall()
        return http_resp.template('/menu_sai/form_tambah_unit.html', departement = departement, pic = pic, user_name = user_name, user_email = user_email, role = user_role)

def update_unit():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    if request.method == 'POST' :

        unit_obj = db_gw.get(db, SaiParUnit, int(request.form.get('id_unit')))
        if unit_obj:
            unit_obj.nama_unit = request.form.get('unit')
            unit_obj.id_dept = request.form.get('id_dept')
            unit_obj.nama_dept = request.form.get('departement')
            unit_obj.nama_pic = request.form.get('pic')
            unit_obj.nomor_tlp = request.form.get('nomor_tlp')
            unit_obj.email = request.form.get('email')
        db_gw.commit(db)
        db_gw.close(db)

        return http_resp.redirect_url('/setting_unit')
    else :
        id_unit = request.args.get('id_unit')
        unit_obj = db_gw.get(db, SaiParUnit, int(id_unit)) if id_unit else None
        unit = [unit_obj] if unit_obj else []

        departement = db_gw.scalars(db, select(SaiParDepartement).order_by(SaiParDepartement.departement)).all()

        db_ops = open_ops_session()
        query_ops = text("select distinct name from auth_user order by name")
        pic = db_ops.execute(query_ops).fetchall()
        return http_resp.template('/menu_sai/form_update_unit.html', departement = departement, pic = pic, unit = unit, user_name = user_name, user_email = user_email, role = user_role)

def delete_unit():

    db = open_sai_session()

    id_unit = request.args.get('id_unit')

    unit_obj = db_gw.get(db, SaiParUnit, int(id_unit)) if id_unit else None
    if unit_obj:
        db_gw.delete(db, unit_obj)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_url('/setting_unit')
