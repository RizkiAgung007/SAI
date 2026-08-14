"""Service finding — logika bisnis draft temuan."""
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

def draft_temuan():
    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()
    years = orm.list_draft_years(db)
    
    if request.method == 'POST':

        year            = request.form.get('tahun')
        nama_anggota    = request.form.get('anggota')
        nama_penugasan  = request.form.get('nama_penugasan')
        judul_kondisi   = request.form.get('judul_kondisi')
        id_rekomendasi  = request.form.get('id_rekomendasi')

        # Base Query
        base_query = """
            SELECT sfdt.*, sprd.* FROM sai_form_draft_temuan sfdt 
            LEFT JOIN sai_par_rekomendasi_draft sprd 
            ON sprd.id_draft = sfdt.id_draft
            WHERE 1=1
        """
        params = {}

        # Filter bertingkata
        if year:
            base_query += " AND sfdt.tahun = :year"
            params['year'] = year

        if nama_penugasan:
            base_query += " AND sfdt.nama_penugasan_audit = :nama_penugasan"
            params['nama_penugasan'] = nama_penugasan

        if nama_anggota:
            base_query += " AND sfdt.update_person = :nama_anggota"
            params['nama_anggota'] = nama_anggota

        if judul_kondisi:
            base_query += " AND sfdt.kondisi = :judul_kondisi"
            params['judul_kondisi'] = judul_kondisi

        if id_rekomendasi:
            base_query += " AND sprd.id_rekomendasi = :id_rekom"
            params['id_rekom'] = id_rekomendasi

        final_query = text(base_query)
        rekomendasi = db_gw.execute(db, final_query, params).fetchall()

        rating_resiko = db_gw.scalars(db, select(SaiParRatingResiko).order_by(SaiParRatingResiko.id.desc())).all()
        kategori_isu = orm.list_kategori_isu(db)
        jenis_resiko = orm.list_jenis_resiko(db)
        worksheet = db_gw.scalars(db,
            select(WorksheetKertasKerja).where(
                WorksheetKertasKerja.status == 'Approved',
                WorksheetKertasKerja.update_person == user_name,
            )
        ).all()

        return http_resp.template(
            'menu_sai/draft_temuan.html',
            user_name=user_name,
            user_email=user_email,
            role=user_role,
            years=years,
            year=year,
            rekomendasi=rekomendasi,
            worksheet=worksheet,
            kategori_isu=kategori_isu,
            jenis_resiko=jenis_resiko,
            rating_resiko=rating_resiko,
        )
    else:

        rating_resiko = db_gw.scalars(db, select(SaiParRatingResiko).order_by(SaiParRatingResiko.id.desc())).all()
        kategori_isu = orm.list_kategori_isu(db)
        jenis_resiko = orm.list_jenis_resiko(db)
        worksheet = db_gw.scalars(db, 
            select(WorksheetKertasKerja).where(
                WorksheetKertasKerja.status == 'Approved',
                WorksheetKertasKerja.update_person == user_name,
            )
        ).all()
        
        if request.args.get('id_draft'):
            id_draft = request.args.get('id_draft')
            query_rekomendasi = text(f"select sfdt.*, sprd.* from sai_form_draft_temuan sfdt\
                                    left join sai_par_rekomendasi_draft sprd \
                                        on sprd.id_draft = sfdt.id_draft\
                                    where sprd.id_draft = '{id_draft}';")
            rekomendasi = db_gw.execute(db, query_rekomendasi).fetchall()
        else :
            
            rekomendasi = None
        return http_resp.template('menu_sai/draft_temuan.html', user_name = user_name, user_email = user_email, role = user_role, rekomendasi = rekomendasi, years = years, worksheet = worksheet, kategori_isu = kategori_isu, jenis_resiko = jenis_resiko, rating_resiko = rating_resiko)

def form_draft_temuan():
    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()
    
    if request.method == 'POST':
        action_type     = request.form.get('action_type')
        id_draft        = request.form.get('id_draft')
        id_worksheet    = request.form.get('id_worksheet')
        nama_penugasan  = request.form.get('nama_penugasan')
        ketua_tim       = request.form.get('ketua_tim')
        update_person   = request.form.get('update_person')
        kategori_isu    = request.form.get('kategori_isu')
        jenis_resiko    = request.form.get('jenis_resiko')
        rating_resiko   = request.form.get('rating_resiko')
        tahun          = request.form.get('tahun')
        kegiatan        = request.form.get('kegiatan')
        hasil_observasi =  request.form.get('hasil_observasi')
        kriteria        = request.form.get('kriteria')
        kondisi         = request.form.get('kondisi')
        penyebab        = request.form.get('penyebab')
        dampak          = request.form.get('dampak')

        required_fields = {
            "kategori_isu": kategori_isu,
            "jenis_resiko": jenis_resiko,
            "rating_resiko": rating_resiko,
            "kegiatan": kegiatan,
            "hasil_observasi": hasil_observasi,
            "kriteria": kriteria,
            "kondisi": kondisi,
            "penyebab": penyebab,
            "dampak": dampak
        }

        for field, value in required_fields.items():
            if value is None or str(value).strip() == "":
                db_gw.close(db)
                abort(400, description=f"Field '{field}' wajib diisi")

        update_draft    = text('update sai_form_draft_temuan set id_worksheet = :id_worksheet, nama_penugasan_audit = :nama_penugasan,\
                            ketua_tim = :ketua_tim, update_person = :update_person, kategori_isu = :kategori_isu, jenis_resiko = :jenis_resiko,\
                            rating_resiko = :rating_resiko, tahun = :tahun, kegiatan = :kegiatan, hasil_observasi = :hasil_observasi, kriteria = :kriteria,\
                            kondisi = :kondisi, penyebab = :penyebab, dampak = :dampak\
                            where id_draft = :id_draft')
        params = {
            "id_draft"        : id_draft,
            "id_worksheet"    : id_worksheet,
            "nama_penugasan"  : nama_penugasan,
            "ketua_tim"       : ketua_tim,
            "update_person"   : update_person,
            "kategori_isu"    : kategori_isu,
            "jenis_resiko"    : jenis_resiko,
            "rating_resiko"   : rating_resiko,
            "tahun"           : tahun,
            "kegiatan"        : kegiatan,
            "hasil_observasi" : hasil_observasi,
            "kriteria"        : kriteria,
            "kondisi"         : kondisi,
            "penyebab"        : penyebab,
            "dampak"          : dampak
        }

        db_gw.execute(db, update_draft, params)

        evidence = request.files.getlist('evidence')

        existing_evidence = orm.count_evidence_draft(db, id_draft)

        new_files = [f for f in evidence if f.filename != '']

        from application.evidence_required import require_existing_or_upload

        # Evidence tidak boleh kosong (simpan maupun submit)
        bad = require_existing_or_upload(
            existing_evidence,
            new_files,
            'Gagal! File Evidence wajib diisi minimal 1 file.',
        )
        if bad:
            db_gw.close(db)
            return bad

        filetime = datetime.now().strftime('%Y%m%d%H%M%S')
        for file in new_files:
            filename = secure_filename(f"{filetime}-{file.filename}")
            filepath = os.path.join(Config.UPLOAD_FOLDER_SAI, filename)
            file.save(filepath)

            db_gw.add(db, SaiParEvidenceDraft(evidence=filename, id_draft=id_draft))
        db_gw.commit(db)
        db_gw.close(db)

        if action_type == 'submit':
            return http_resp.redirect_url(f'/submit_draft?id_draft={id_draft}')
        else:
            return http_resp.redirect_to('sai_routes.form_draft_temuan', id_draft = id_draft)
    else :
        id_draft = request.args.get('id_draft')
        if not id_draft:
            return http_resp.redirect_to('sai_routes.draft_temuan')
        worksheet = db_gw.scalars(db, 
            select(WorksheetKertasKerja).where(
                WorksheetKertasKerja.status == 'Approved',
                WorksheetKertasKerja.update_person == user_name,
            )
        ).all()
        rekomendasi = orm.list_rekomendasi_by_draft(db, id_draft)
        evidence = orm.list_evidence_draft(db, id_draft)
        draft_obj = orm.get_draft(db, id_draft)
        draft = [draft_obj] if draft_obj else []
        if not draft:
            return http_resp.redirect_to('sai_routes.draft_temuan')
        rating_resiko = db_gw.scalars(db, select(SaiParRatingResiko).order_by(SaiParRatingResiko.id.desc())).all()
        kategori_isu = orm.list_kategori_isu(db)
        jenis_resiko = orm.list_jenis_resiko(db)
        status = db_gw.scalars(db, select(SaiParStatus).order_by(SaiParStatus.id)).all()
        
        return http_resp.template('/menu_sai/form_draft_temuan.html', user_name = user_name, user_email = user_email, role = user_role, id_draft = id_draft, worksheet = worksheet, kategori_isu = kategori_isu, jenis_resiko = jenis_resiko, rating_resiko = rating_resiko, status = status, rekomendasi = rekomendasi, draft = draft, evidence = evidence)

def tambah_draft_temuan():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')

    nama_penugasan_audit    = (request.form.get('nama_penugasan_add') or '').strip()
    ketua_tim               = (request.form.get('ketua_tim') or '').strip()
    update_person           = user_name
    kategori_isu            = (request.form.get('kategori_isu') or '').strip()
    jenis_resiko            = (request.form.get('jenis_resiko') or '').strip()
    kegiatan                = (request.form.get('kegiatan') or '').strip()
    hasil_observasi         = (request.form.get('hasil_observasi') or '').strip()
    kriteria                = (request.form.get('kriteria') or '').strip()
    kondisi                 = (request.form.get('kondisi') or '').strip()
    penyebab                = (request.form.get('penyebab') or '').strip()
    dampak                  = (request.form.get('dampak') or '').strip()
    tahun                   = (request.form.get('tahun_add') or '').strip()
    created_at              = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    id_worksheet            = (request.form.get('id_worksheet') or '').strip()
    rating_resiko           = (request.form.get('rating_resiko') or '').strip()
    status_draft            = 'On Progress'
    list_nama_penugasan     = (request.form.get('list_nama_penugasan') or '').strip()

    required_ok = all([
        list_nama_penugasan,
        nama_penugasan_audit,
        id_worksheet,
        kategori_isu,
        jenis_resiko,
        rating_resiko,
        kegiatan,
        hasil_observasi,
        kriteria,
        kondisi,
        penyebab,
        dampak,
    ])
    if not required_ok:
        return http_resp.redirect_to('sai_routes.draft_temuan')

    from application.evidence_required import require_upload
    evidence = request.files.getlist('evidence')
    bad = require_upload(evidence, 'Gagal! File Evidence wajib diisi saat menambah draft temuan.')
    if bad:
        return bad

    db = open_sai_session()

    insert_id_draft = text(f"insert into sai_form_draft_temuan (nama_penugasan_audit, ketua_tim, update_person, kategori_isu, jenis_resiko, kegiatan, hasil_observasi, kriteria, kondisi, penyebab, dampak, tahun, created_at, id_worksheet, rating_resiko, status_draft)\
                        values ('{nama_penugasan_audit}', '{ketua_tim}', '{update_person}', '{kategori_isu}', '{jenis_resiko}', '{kegiatan}', '{hasil_observasi}', '{kriteria}', '{kondisi}', '{penyebab}', '{dampak}', '{tahun}', '{created_at}', '{id_worksheet}', '{rating_resiko}', '{status_draft}')\
                            returning id_draft")
    
    result = db_gw.execute(db, insert_id_draft).fetchall()
    id_draft = result[0][0]

    filetime     = str(datetime.now().strftime('%Y%m%d%H%M%S'))

    for file in evidence:
        if file.filename != '':
            filename = secure_filename(filetime + '-' + file.filename)
            filepath = os.path.join(Config.UPLOAD_FOLDER_SAI, filename)
            file.save(filepath)

            insert_evidence = text(f"insert into sai_par_evidence_draft (evidence, id_draft) values('{filename}', '{id_draft}')")
            db_gw.execute(db, insert_evidence)

    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.form_draft_temuan', id_draft = id_draft)
def delete_evidence_draft():

    id_draft    = request.args.get('id_draft')
    id_evidence = request.args.get('id_evidence')

    db = open_sai_session()
    from application.evidence_required import reject_delete_last

    if (orm.count_evidence_draft(db, id_draft) or 0) <= 1:
        db_gw.close(db)
        return reject_delete_last('Gagal! Evidence draft tidak boleh dikosongkan. Minimal 1 file harus tetap ada.')

    ev = db_gw.get(db, SaiParEvidenceDraft, int(id_evidence)) if id_evidence else None
    if ev:
        db_gw.delete(db, ev)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.form_draft_temuan', id_draft = id_draft)
def submit_draft():
    
    
    try :
        id_draft = request.args.get('id_draft')
        db = open_sai_session()
        query_submit = text(f"update sai_form_draft_temuan set status_draft = 'Submitted' where id_draft = '{id_draft}'")
        submit_rekomendasi = text(f"update sai_par_rekomendasi_draft set status_rekomendasi = 'Submitted' where id_draft = '{id_draft}'")

        # if APPROVAL_MODE == "ON":
        #     status = "Submitted"
        # else:
        #     status = "Approved"

        # query_submit = text("""
        #     UPDATE sai_form_draft_temuan 
        #     SET status_draft = :status 
        #     WHERE id_draft = :wid
        # """)

        # submit_rekomendasi = text("""
        #     UPDATE sai_par_rekomendasi_draft 
        #     SET status_rekomendasi = :status 
        #     WHERE id_draft = :wid
        # """)

        # db_gw.execute(db, query_submit, {"status": status, "wid": id_draft})
        # db_gw.execute(db, submit_rekomendasi, {"status": status, "wid": id_draft})
        db_gw.execute(db, query_submit)
        db_gw.execute(db, submit_rekomendasi)
        db_gw.commit(db)
        db_gw.close(db)

        return http_resp.redirect_to('sai_routes.draft_temuan', id_draft = id_draft)
    except :
        return 'Ada Kesalahan Saat Ingin Mengubah Database'

