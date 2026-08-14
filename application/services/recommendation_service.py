"""Service recommendation — logika bisnis rekomendasi draft."""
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

def tambah_rekomendasi():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    if request.method == 'POST':
        
        id_draft                = request.form.get('id_draft')
        rekomendasi             = request.form.get('rekomendasi')
        correction_plan         = request.form.get('correction_plan')
        target_date_cp          = request.form.get('target_date_cp')
        departement_cp          = request.form.get('departement_cp')
        unit_cp                 = request.form.get('unit_cp')
        status_cp               = request.form.get('status_cp')
        corrective_action_plan  = request.form.get('corrective_action_plan')
        target_date_cap         = request.form.get('target_date_cap')
        departement_cap         = request.form.get('departement_cap')
        unit_cap                = request.form.get('unit_cap')
        status_cap              = request.form.get('status_cap')
        status_rekomendasi      = 'On Progress'
        created_at              = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        update_person           = user_name

        if target_date_cp == '':
            target_date_cp = None
        if target_date_cap == '':
            target_date_cap = None

        # Mencegah Duplikat rekomendasi
        cek_query = text("""
            SELECT id_rekomendasi FROM sai_par_rekomendasi_draft 
            WHERE id_draft = :id_draft AND rekomendasi = :rekomendasi
        """)
        availavle = db_gw.execute(db, cek_query, {
            'id_draft': id_draft,
            'rekomendasi': rekomendasi
        }).fetchone()

        if availavle:
            print(f"DUPLIKAT DITAHAN: Data rekomendasi untuk draft {id_draft} sudah ada.")
            db_gw.close(db)
            return http_resp.redirect_to('sai_routes.form_draft_temuan', id_draft = id_draft)
        insert_rekomendasi = text('insert into sai_par_rekomendasi_draft(id_draft, rekomendasi, correction_plan, target_date_cp, departement_cp, unit_cp, status_cp, corrective_action_plan, target_date_cap, departement_cap, unit_cap, status_cap, status_rekomendasi, created_at, update_person)\
                                values(:id_draft, :rekomendasi, :correction_plan, :target_date_cp, :departement_cp, :unit_cp, :status_cp, :corrective_action_plan, :target_date_cap, :departement_cap, :unit_cap, :status_cap, :status_rekomendasi, :created_at, :update_person)')
        params = {
            'id_draft' : id_draft
            ,'rekomendasi' : rekomendasi
            ,'correction_plan' : correction_plan
            ,'target_date_cp' : target_date_cp
            ,'departement_cp' : departement_cp
            ,'unit_cp' : unit_cp
            ,'status_cp' : status_cp
            ,'corrective_action_plan' : corrective_action_plan
            ,'target_date_cap' : target_date_cap
            ,'departement_cap' : departement_cap
            ,'unit_cap' : unit_cap
            ,'status_cap' : status_cap
            ,'status_rekomendasi' : status_rekomendasi
            ,'created_at' : created_at
            ,'update_person' : update_person
        }

        db_gw.execute(db, insert_rekomendasi, params)
        db_gw.commit(db)
        db_gw.close(db)

        return http_resp.redirect_to('sai_routes.form_draft_temuan', id_draft = id_draft)
    else :

        id_draft = request.args.get('id_draft')

        dept = orm.list_departement(db, exclude_ids=INACTIVE_DEPARTEMENT_IDS)
        print(dept)

        unit = orm.list_unit(db, exclude_ids=INACTIVE_UNIT_IDS)
        print(unit)

        return http_resp.template(
            '/menu_sai/form_tambah_rekomendasi.html', 
            user_name = user_name, 
            user_email = user_email, 
            role = user_role, 
            id_draft = id_draft, 
            dept = dept,
            unit = unit
        )

def edit_rekomendasi():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    if request.method == 'POST':
        try: 
            id_rekomendasi          = request.form.get('id_rekomendasi')
            id_draft                = request.form.get('id_draft')
            rekomendasi             = request.form.get('rekomendasi')
            correction_plan         = request.form.get('correction_plan')
            target_date_cp          = request.form.get('target_date_cp')
            departement_cp          = request.form.get('departement_cp')
            unit_cp                 = request.form.get('unit_cp')
            status_cp               = request.form.get('status_cp')
            corrective_action_plan  = request.form.get('corrective_action_plan')
            target_date_cap         = request.form.get('target_date_cap')
            departement_cap         = request.form.get('departement_cap')
            unit_cap                = request.form.get('unit_cap')
            status_cap              = request.form.get('status_cap')
            
            if target_date_cp == '':
                target_date_cp = None
            if target_date_cap == '':
                target_date_cap = None

            update_rekomendasi  = text("""
                update sai_par_rekomendasi_draft 
                set 
                    id_draft = :id_draft, 
                    rekomendasi = :rekomendasi,
                    correction_plan = :correction_plan, 
                    target_date_cp = :target_date_cp, 
                    departement_cp = :departement_cp,
                    unit_cp = :unit_cp, 
                    status_cp = :status_cp, 
                    corrective_action_plan = :corrective_action_plan,
                    target_date_cap = :target_date_cap, 
                    departement_cap = :departement_cap, 
                    unit_cap = :unit_cap, 
                    status_cap = :status_cap
                    where id_rekomendasi = :id_rekomendasi""")
            
            params = {
                'id_rekomendasi' : id_rekomendasi
                ,'id_draft' : id_draft
                ,'rekomendasi' : rekomendasi
                ,'correction_plan' : correction_plan
                ,'target_date_cp' : target_date_cp
                ,'departement_cp' : departement_cp
                ,'unit_cp' : unit_cp
                ,'status_cp' : status_cp
                ,'corrective_action_plan' : corrective_action_plan
                ,'target_date_cap' : target_date_cap
                ,'departement_cap' : departement_cap
                ,'unit_cap' : unit_cap
                ,'status_cap' : status_cap
            }

            db_gw.execute(db, update_rekomendasi, params)
            db_gw.commit(db)
    
            return http_resp.redirect_to('sai_routes.form_draft_temuan', id_draft = id_draft)
        except Exception as e:
            db_gw.rollback(db)
            print(f"Error updating rekomendasi: {e}")
            return http_resp.template('error.html', error="Gagal melakukan update rekomendasi")
        finally:
            db_gw.close(db)
    
    else :
        id_rekomendasi = request.args.get('id_rekomendasi')
        
        try: 
            rek_obj = orm.get_rekomendasi(db, id_rekomendasi)
            rekomendasi = [rek_obj] if rek_obj else []

            if not rekomendasi:
                return http_resp.template('error.html', error="Data rekomendasi tidak ditemukan"), 404
            
            data = rekomendasi[0]
            id_draft = data[12]

            dept = orm.list_departement(db, exclude_ids=INACTIVE_DEPARTEMENT_IDS)
            unit = orm.list_unit(db, exclude_ids=INACTIVE_UNIT_IDS)

            # id_draft  = rekomendasi[0][8]

            return http_resp.template('/menu_sai/form_edit_rekomendasi.html', 
                id_draft = id_draft , 
                user_name = user_name, 
                user_email = user_email, 
                role = user_role, 
                rekomendasi = rekomendasi, 
                dept = dept, 
                unit = unit)
        
        except Exception as e:
            print(f"Error in edit_Rekomendasi GET: {e}")
            return http_resp.template('error.html', error="Terjadi kesalahan saat memuat data")
        finally:
            db_gw.close(db)

def delete_rekomendasi():

    db = open_sai_session()

    id_draft        = request.args.get('id_draft')
    id_rekomendasi  = request.args.get('id_rekomendasi')

    rek = orm.get_rekomendasi(db, id_rekomendasi)
    if rek:
        db_gw.delete(db, rek)
    db_gw.commit(db)
    db_gw.close(db)
    
    return http_resp.redirect_to('sai_routes.form_draft_temuan', id_draft = id_draft)
def update_rekomendasi():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    if request.method == 'POST':

        id_draft        = request.form.get('id_draft')
        id_rekomendasi  = request.form.get('id_rekomendasi')
        action_type     = request.form.get('action_type')

        # update draft
        kategori_isu     = request.form.get('kategori_isu')
        jenis_resiko     = request.form.get('jenis_resiko')
        rating_resiko    = request.form.get('rating_resiko')
        kegiatan         = request.form.get('kegiatan')
        hasil_observasi  = request.form.get('hasil_observasi')
        kriteria         = request.form.get('kriteria')
        kondisi          = request.form.get('kondisi')
        penyebab         = request.form.get('penyebab')
        dampak           = request.form.get('dampak')
        update_draft = text(f"update sai_form_draft_temuan set kategori_isu = :kategori_isu, jenis_resiko = :jenis_resiko,\
                            rating_resiko = :rating_resiko, kegiatan = :kegiatan, hasil_observasi = :hasil_observasi,\
                            kriteria = :kriteria, kondisi = :kondisi, penyebab = :penyebab, dampak = :dampak\
                            where id_draft = '{id_draft}'")
        par_draft = {
            "kategori_isu" : kategori_isu,
            "jenis_resiko" : jenis_resiko,
            "rating_resiko" : rating_resiko,
            "kegiatan" : kegiatan,
            "hasil_observasi" : hasil_observasi,
            "kriteria" : kriteria,
            "kondisi" : kondisi,
            "penyebab" : penyebab,
            "dampak" : dampak
        }
        db_gw.execute(db, update_draft, par_draft)
        
        evidence_files = request.files.getlist('evidence')
        new_files = [f for f in evidence_files if f.filename != '']

        existing_evidence = orm.count_evidence_draft(db, id_draft)

        from application.evidence_required import require_existing_or_upload

        bad = require_existing_or_upload(
            existing_evidence,
            new_files,
            'Gagal! File Evidence wajib diisi minimal 1 file.',
        )
        if bad:
            db_gw.close(db)
            return bad

        # Simpan file baru jika ada
        filetime = datetime.now().strftime('%Y%m%d%H%M%S')
        for file in new_files:
            filename = secure_filename(f"{filetime}-{file.filename}")
            filepath = os.path.join(Config.UPLOAD_FOLDER_SAI, filename)
            file.save(filepath)
            db_gw.add(db, SaiParEvidenceDraft(evidence=filename, id_draft=id_draft))
        
        # update rekomendasi
        rekomendasi             = request.form.get('rekomendasi')
        correction_plan         = request.form.get('correction_plan')
        target_date_cp          = request.form.get('target_date_cp')
        departement_cp          = request.form.get('departement_cp')
        unit_cp                 = request.form.get('unit_cp')
        status_cp               = request.form.get('status_cp')
        corrective_action_plan  = request.form.get('corrective_action_plan')
        target_date_cap         = request.form.get('target_date_cap')
        departement_cap         = request.form.get('departement_cap')
        unit_cap                = request.form.get('unit_cap')
        status_cap              = request.form.get('status_cap')
        
        if target_date_cp == '':
            target_date_cp = None
        if target_date_cap == '':
            target_date_cap = None

        update_rekomendasi  = text('update sai_par_rekomendasi_draft set id_draft = :id_draft, rekomendasi = :rekomendasi,\
                                correction_plan = :correction_plan, target_date_cp = :target_date_cp, departement_cp = :departement_cp,\
                                unit_cp = :unit_cp, status_cp = :status_cp, corrective_action_plan = :corrective_action_plan,\
                                target_date_cap = :target_date_cap, departement_cap = :departement_cap, unit_cap = :unit_cap, status_cap = :status_cap\
                                where id_rekomendasi = :id_rekomendasi')
        par_rekomendasi = {
            'id_rekomendasi' : id_rekomendasi
            ,'id_draft' : id_draft
            ,'rekomendasi' : rekomendasi
            ,'correction_plan' : correction_plan
            ,'target_date_cp' : target_date_cp
            ,'departement_cp' : departement_cp
            ,'unit_cp' : unit_cp
            ,'status_cp' : status_cp
            ,'corrective_action_plan' : corrective_action_plan
            ,'target_date_cap' : target_date_cap
            ,'departement_cap' : departement_cap
            ,'unit_cap' : unit_cap
            ,'status_cap' : status_cap
        }

        db_gw.execute(db, update_rekomendasi, par_rekomendasi)


        db_gw.commit(db)

        if action_type == 'submit':
            return http_resp.redirect_to('sai_routes.submit_rekomendasi', id_draft=id_draft, id_rekomendasi=id_rekomendasi)
        else:
            return http_resp.redirect_to('sai_routes.update_rekomendasi', id_rekomendasi=id_rekomendasi)
    else :

        id_rekomendasi = request.args.get('id_rekomendasi')
        rek_obj = orm.get_rekomendasi(db, id_rekomendasi)
        rekomendasi = [rek_obj] if rek_obj else []

        id_draft = rekomendasi[0][12]

        evidence = orm.list_evidence_draft(db, id_draft)
        draft_obj = orm.get_draft(db, id_draft)
        draft = [draft_obj] if draft_obj else []
        rating_resiko = db_gw.scalars(db, select(SaiParRatingResiko).order_by(SaiParRatingResiko.id.desc())).all()
        kategori_isu = orm.list_kategori_isu(db)
        jenis_resiko = orm.list_jenis_resiko(db)
        status = orm.list_status(db)
        dept = orm.list_departement(db)
        unit = orm.list_unit(db)

        return http_resp.template('/menu_sai/form_update_rekomendasi.html', 
                               user_name = user_name, 
                               user_email = user_email, 
                               role = user_role, 
                               id_draft = id_draft, 
                               id_rekomendasi = id_rekomendasi, 
                               rekomendasi = rekomendasi, 
                               draft = draft, 
                               evidence = evidence, 
                               kategori_isu = kategori_isu, 
                               jenis_resiko = jenis_resiko, 
                               rating_resiko = rating_resiko, 
                               status = status, 
                               dept = dept, 
                               unit = unit
                               )

def delete_evidence_rekomendasi():
    db = open_sai_session()

    id_rekomendasi  = request.args.get('id_rekomendasi')
    id_evidence     = request.args.get('id_evidence')

    from application.evidence_required import reject_delete_last

    # evidence terikat ke draft, bukan hanya rekomendasi
    rek = orm.get_rekomendasi(db, id_rekomendasi)
    id_draft = getattr(rek, 'id_draft', None) if rek else None
    if id_draft and (orm.count_evidence_draft(db, id_draft) or 0) <= 1:
        db_gw.close(db)
        return reject_delete_last('Gagal! Evidence tidak boleh dikosongkan. Minimal 1 file harus tetap ada.')

    ev = db_gw.get(db, SaiParEvidenceDraft, int(id_evidence)) if id_evidence else None
    if ev:
        db_gw.delete(db, ev)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.update_rekomendasi', id_rekomendasi = id_rekomendasi)
def submit_rekomendasi():

    db = open_sai_session()

    id_draft        = request.args.get('id_draft')
    id_rekomendasi  = request.args.get('id_rekomendasi')

    submit_rekomendasi = text(f"update sai_par_rekomendasi_draft set status_rekomendasi = 'Submitted' where id_rekomendasi = '{id_rekomendasi}'")
    db_gw.execute(db, submit_rekomendasi)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_temuan', id_draft = id_draft)
def form_view_rekomendasi():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()
    
    id_rekomendasi  = request.args.get('id_rekomendasi')
    
    try:
        rek_obj = orm.get_rekomendasi(db, id_rekomendasi)
        rekomendasi = [rek_obj] if rek_obj else []

        id_draft        = rekomendasi[0][12]
        
        evidence        = orm.list_evidence_draft(db, id_draft)
        draft_obj = orm.get_draft(db, id_draft)
        draft = [draft_obj] if draft_obj else []
        kategori_isu    = orm.list_kategori_isu(db)
        jenis_resiko    = orm.list_jenis_resiko(db)
        rating_resiko   = orm.list_rating_resiko(db)
        status          = orm.list_status(db)
        dept            = orm.list_departement(db)
        unit            = orm.list_unit(db)

        return http_resp.template('/menu_sai/form_view_rekomendasi.html', 
                               id_draft = id_draft, 
                               id_rekomendasi = id_rekomendasi, 
                               rekomendasi = rekomendasi, 
                               draft = draft, 
                               evidence = evidence, 
                               kategori_isu = kategori_isu, 
                               jenis_resiko = jenis_resiko, 
                               rating_resiko = rating_resiko, 
                               status = status, 
                               dept = dept, 
                               unit = unit, 
                               user_name = user_name, 
                               user_email = user_email, 
                               role = user_role)
    except Exception as e:
        print(f"Error in form_view_rekomendasi: {e}")
        return http_resp.template('error.html', error="Terjadi kesalahan saat memuat data")
    finally:
        db_gw.close(db)

def form_review_rekomendasi_ketua():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_rekomendasi  = request.args.get('id_rekomendasi')
    rek_obj = orm.get_rekomendasi(db, id_rekomendasi)
    rekomendasi = [rek_obj] if rek_obj else []

    id_draft        = rekomendasi[0][12]
    
    evidence        = orm.list_evidence_draft(db, id_draft)
    draft_obj = orm.get_draft(db, id_draft)
    draft = [draft_obj] if draft_obj else []
    kategori_isu    = orm.list_kategori_isu(db)
    jenis_resiko    = orm.list_jenis_resiko(db)
    rating_resiko   = orm.list_rating_resiko(db)
    status          = orm.list_status(db)
    dept            = orm.list_departement(db)
    unit            = orm.list_unit(db)

    return http_resp.template('/menu_sai/form_review_ketua_rekomendasi.html', id_draft = id_draft, id_rekomendasi = id_rekomendasi, rekomendasi = rekomendasi, draft = draft, evidence = evidence, kategori_isu = kategori_isu, jenis_resiko = jenis_resiko, rating_resiko = rating_resiko, status = status, dept = dept, unit = unit, user_name = user_name, user_email = user_email, role = user_role)

def assign_rekomendasi_ketua():

    db = open_sai_session()

    id_rekomendasi  = request.form.get('id_rekomendasi')
    id_draft        = request.form.get('id_draft')
    comment         = request.form.get('comment')

    query           = text(f"update sai_par_rekomendasi_draft set comment = '{comment}', status_rekomendasi = 'Rejected by Ketua Tim' where id_rekomendasi = '{id_rekomendasi}'")

    db_gw.execute(db, query)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_temuan', id_draft = id_draft)
def approved_rekomendasi_ketua():

    db = open_sai_session()

    id_rekomendasi  = request.args.get('id_rekomendasi')
    id_draft        = request.args.get('id_draft')

    query = text(f"update sai_par_rekomendasi_draft set status_rekomendasi = 'Approved by Ketua Tim' where id_rekomendasi = '{id_rekomendasi}'")

    db_gw.execute(db, query)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_temuan', id_draft = id_draft)
def form_review_rekomendasi_vp():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db =open_sai_session()

    
    id_rekomendasi  = request.args.get('id_rekomendasi')
    rek_obj = orm.get_rekomendasi(db, id_rekomendasi)
    rekomendasi = [rek_obj] if rek_obj else []

    id_draft        = rekomendasi[0][12]
    
    evidence        = orm.list_evidence_draft(db, id_draft)
    draft_obj = orm.get_draft(db, id_draft)
    draft = [draft_obj] if draft_obj else []
    kategori_isu    = orm.list_kategori_isu(db)
    jenis_resiko    = orm.list_jenis_resiko(db)
    rating_resiko   = orm.list_rating_resiko(db)
    status          = orm.list_status(db)
    dept            = orm.list_departement(db)
    unit            = orm.list_unit(db)

    return http_resp.template('/menu_sai/form_review_vp_rekomendasi.html', id_draft = id_draft, id_rekomendasi = id_rekomendasi, rekomendasi = rekomendasi, draft = draft, evidence = evidence, kategori_isu = kategori_isu, jenis_resiko = jenis_resiko, rating_resiko = rating_resiko, status = status, dept = dept, unit = unit, user_name = user_name, user_email = user_email, role = user_role)

def update_rekomendasi_vp():
    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_rekomendasi = request.form.get('id_rekomendasi')
    id_draft = request.form.get('id_draft')

    def clean(value):
        if not value or value.strip() == '':
            return None
        return value

    # Data yang diedit
    rekomendasi = request.form.get('rekomendasi')
    cp = clean(request.form.get('correction_plan'))
    cap = clean(request.form.get('corrective_action_plan'))
    target_date_cp = clean(request.form.get('target_date_cp'))
    target_date_cap = clean(request.form.get('target_date_cap'))
    dept_cp = clean(request.form.get('dept_cp'))
    unit_cp = clean(request.form.get('unit_cp'))
    dept_cap = clean(request.form.get('dept_cap'))
    unit_cap = clean(request.form.get('unit_cap'))
    status_cp = clean(request.form.get('status_cp'))
    status_cap = clean(request.form.get('status_cap'))

    query = text("""
        UPDATE sai_par_rekomendasi_draft
        set rekomendasi = :rekomendasi,
            correction_plan = :cp,
            corrective_action_plan = :cap,
            target_date_cp = :target_date_cp,
            target_date_cap = :target_date_cap,
            departement_cp = :dept_cp,
            unit_cp = :unit_cp,
            departement_cap = :dept_cap,
            unit_cap = :unit_cap,
            status_cp = :status_cp,
            status_cap = :status_cap
                
        WHERE id_rekomendasi = :id_rekomendasi
    """)
    try:
        db_gw.execute(db, query, {
            "rekomendasi": rekomendasi,
            "cp": cp,
            "cap": cap,
            "target_date_cp": target_date_cp,
            "target_date_cap": target_date_cap,
            "dept_cp": dept_cp,
            "unit_cp": unit_cp,
            "dept_cap": dept_cap,
            "unit_cap": unit_cap,
            "status_cp": status_cp,
            "status_cap": status_cap,
            "id_rekomendasi": id_rekomendasi
        })

        db_gw.commit(db)
    except Exception as e:
        db_gw.rollback(db)
        print(f"ERROR DB: {e}") 
        return f"Database Error: {e}"
    finally:
        db_gw.close(db)

    return http_resp.redirect_to('sai_routes.form_review_rekomendasi_vp', id_rekomendasi=id_rekomendasi)
def delete_rekomendasi_vp():
    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_rekomendasi = request.args.get('id_rekomendasi')
    id_draft = request.args.get('id_draft')

    db_gw.execute(db, text(
        "DELETE FROM sai_par_evidence_cp_close WHERE id_rekomendasi = :id"), 
        {"id": id_rekomendasi})
    
    db_gw.execute(db, text(
        "DELETE FROM sai_par_evidence_cap_close WHERE id_rekomendasi = :id"), 
        {"id": id_rekomendasi})
    
    db_gw.execute(db, text(
        "DELETE FROM sai_par_progress_rekomendasi_cp WHERE id_rekomendasi = :id"), 
        {"id": id_rekomendasi})

    db_gw.execute(db, text(
        "DELETE FROM sai_par_progress_rekomendasi_cap WHERE id_rekomendasi = :id"), 
        {"id": id_rekomendasi})
    
    main_query = text("DELETE FROM sai_par_rekomendasi_draft WHERE id_rekomendasi = :id")

    db_gw.execute(db, main_query, {"id": id_rekomendasi})
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_temuan', id_draft=id_draft)
def assign_rekomendasi_vp():

    db =open_sai_session()

    id_rekomendasi  = request.form.get('id_rekomendasi')
    id_draft        = request.form.get('id_draft')
    comment         = request.form.get('comment')

    query           = text(f"update sai_par_rekomendasi_draft set comment = '{comment}', status_rekomendasi = 'Rejected by VP' where id_rekomendasi = '{id_rekomendasi}'")

    db_gw.execute(db, query)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_temuan', id_draft = id_draft)
def approved_rekomendasi_vp():

    db =open_sai_session()

    id_rekomendasi  = request.args.get('id_rekomendasi')
    id_draft        = request.args.get('id_draft')

    query = text(f"update sai_par_rekomendasi_draft set status_rekomendasi = 'Approved by VP', comment = null where id_rekomendasi = '{id_rekomendasi}'")

    db_gw.execute(db, query)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_temuan', id_draft = id_draft)