"""Service follow-up — logika bisnis tanggapan dan tindak lanjut."""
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

def draft_temuan_auditee():
    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    # Ambil data filter drop-down
    years = orm.list_draft_years(db)
    departement = orm.list_departement(db, order_by_alias=False)
    
    rekomendasi = 'none'
    year = None

    if request.method == 'POST':
        year = request.form.get('tahun')
        nama_penugasan = request.form.get('nama_penugasan')
        dept_alias = request.form.get('get_dept')
        unit_form = request.form.get('unit')
        id_rekom_filter = request.form.get('id_rekomendasi', '').strip()

        # 1. Base SQL
        base_sql = """
            SELECT sfdt.*, sprd.* FROM sai_form_draft_temuan sfdt
            LEFT JOIN sai_par_rekomendasi_draft sprd ON sprd.id_draft = sfdt.id_draft
            WHERE 1=1
        """
        params = {}

        # Tambahkan filter dari Form
        if year:
            base_sql += " AND sfdt.tahun = :year"
            params["year"] = year
        
        if id_rekom_filter:
            base_sql += " AND sprd.id_rekomendasi = :id_rekom"
            params["id_rekom"] = id_rekom_filter

        if nama_penugasan:
            base_sql += " AND sfdt.nama_penugasan_audit = :nama_penugasan"
            params["nama_penugasan"] = nama_penugasan
        
        if dept_alias:
            base_sql += " AND (sprd.departement_cp = :dept OR sprd.departement_cap = :dept)"
            params["dept"] = dept_alias
        
        if unit_form:
            base_sql += " AND (sprd.unit_cp = :unit OR sprd.unit_cap = :unit)"
            params["unit"] = unit_form

        # Filter Keamanan untuk Role Auditee
        if 'Auditee' in user_role:
            user_unit_data = orm.get_unit_by_email(db, user_email)
            if user_unit_data:
                base_sql += " AND (sprd.unit_cp = :u_pic OR sprd.unit_cap = :u_pic)"
                params["u_pic"] = user_unit_data.nama_unit
            else:
                base_sql += " AND 1=0" # Blokir jika email tidak terdaftar di unit manapun

        rekomendasi = db_gw.execute(db, text(base_sql), params).fetchall()
        return http_resp.template('menu_sai/draft_temuan_auditee.html', rekomendasi=rekomendasi, years=years, year=year, departement=departement, user_name=user_name, user_email=user_email, role=user_role)

    else:
        id_draft = request.args.get('id_draft')
        if id_draft:
            sql = "SELECT sfdt.*, sprd.* FROM sai_form_draft_temuan sfdt LEFT JOIN sai_par_rekomendasi_draft sprd ON sprd.id_draft = sfdt.id_draft WHERE sprd.id_draft = :id_draft"
            rekomendasi = db_gw.execute(db, text(sql), {"id_draft": id_draft}).fetchall()
        
        return http_resp.template('menu_sai/draft_temuan_auditee.html', rekomendasi=rekomendasi, years=years, departement=departement, user_name=user_name, user_email=user_email, role=user_role)

def form_tanggapan_auditee():
    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()
    from application.cp_cap_ownership import resolve_cp_cap_rights
    from application.evidence_required import require_existing_or_upload, reject_evidence

    if request.method == 'POST':
        id_draft = request.form.get('id_draft')
        id_rekomendasi = request.form.get('id_rekomendasi')
        rek = orm.get_rekomendasi(db, id_rekomendasi)
        if not rek:
            db_gw.close(db)
            return http_resp.redirect_to('sai_routes.draft_temuan_auditee')

        rights = resolve_cp_cap_rights(db, orm, user_email, user_role, rek)
        if not rights['can_edit_cp'] and not rights['can_edit_cap']:
            db_gw.close(db)
            return reject_evidence('Gagal! Unit Anda tidak berwenang mengisi CP/CAP pada rekomendasi ini.')

        correction_plan = (request.form.get('correction_plan') or '').strip()
        target_date_cp = request.form.get('target_date_cp') or None
        corrective_action_plan = (request.form.get('corrective_action_plan') or '').strip()
        target_date_cap = request.form.get('target_date_cap') or None
        evidence_cp = request.files.getlist('evidence_cp')
        evidence_cap = request.files.getlist('evidence_cap')
        count_ev_cp = orm.count_evidence_cp(db, id_rekomendasi)
        count_ev_cap = orm.count_evidence_cap(db, id_rekomendasi)

        # Pertahankan nilai sisi yang bukan milik user
        new_cp = correction_plan if rights['can_edit_cp'] else (rek.correction_plan or '')
        new_td_cp = target_date_cp if rights['can_edit_cp'] else rek.target_date_cp
        new_cap = corrective_action_plan if rights['can_edit_cap'] else (rek.corrective_action_plan or '')
        new_td_cap = target_date_cap if rights['can_edit_cap'] else rek.target_date_cap

        if rights['can_edit_cp'] and correction_plan:
            bad = require_existing_or_upload(
                count_ev_cp, evidence_cp, 'Gagal! Evidence (CP) wajib diisi.',
            )
            if bad:
                db_gw.close(db)
                return bad
        if rights['can_edit_cap'] and corrective_action_plan:
            bad = require_existing_or_upload(
                count_ev_cap, evidence_cap, 'Gagal! Evidence (CAP) wajib diisi.',
            )
            if bad:
                db_gw.close(db)
                return bad

        update_rekomendasi = text("""
            UPDATE sai_par_rekomendasi_draft
            SET correction_plan = :correction_plan,
                target_date_cp = :target_date_cp,
                corrective_action_plan = :corrective_action_plan,
                target_date_cap = :target_date_cap
            WHERE id_rekomendasi = :id_rekomendasi
        """)
        db_gw.execute(db, update_rekomendasi, {
            'correction_plan': new_cp or None,
            'target_date_cp': new_td_cp,
            'corrective_action_plan': new_cap or None,
            'target_date_cap': new_td_cap,
            'id_rekomendasi': id_rekomendasi,
        })

        filetime = str(datetime.now().strftime('%Y%m%d%H%M%S'))
        if rights['can_edit_cp']:
            for file in evidence_cp:
                if file.filename != '':
                    filename = secure_filename(filetime + '-' + file.filename)
                    filepath = os.path.join(Config.UPLOAD_FOLDER_SAI, filename)
                    file.save(filepath)
                    db_gw.add(db, SaiParEvidenceCp(evidence=filename, id_rekomendasi=id_rekomendasi))
        if rights['can_edit_cap']:
            for file in evidence_cap:
                if file.filename != '':
                    filename = secure_filename(filetime + '-' + file.filename)
                    filepath = os.path.join(Config.UPLOAD_FOLDER_SAI, filename)
                    file.save(filepath)
                    db_gw.add(db, SaiParEvidenceCap(evidence=filename, id_rekomendasi=id_rekomendasi))

        db_gw.commit(db)
        db_gw.close(db)
        return http_resp.redirect_to('sai_routes.form_tanggapan_auditee', id_rekomendasi=id_rekomendasi)

    id_rekomendasi = request.args.get('id_rekomendasi')
    rek_obj = orm.get_rekomendasi(db, id_rekomendasi)
    rekomendasi = [rek_obj] if rek_obj else []
    if not rekomendasi:
        db_gw.close(db)
        return http_resp.redirect_to('sai_routes.draft_temuan_auditee')

    rights = resolve_cp_cap_rights(db, orm, user_email, user_role, rek_obj)
    id_draft = rekomendasi[0][12]

    evidence = orm.list_evidence_draft(db, id_draft)
    draft_obj = orm.get_draft(db, id_draft)
    draft = [draft_obj] if draft_obj else []
    kategori_isu = orm.list_kategori_isu(db)
    jenis_resiko = orm.list_jenis_resiko(db)
    rating_resiko = orm.list_rating_resiko(db)
    status = orm.list_status(db)
    dept = orm.list_departement(db)
    unit = orm.list_unit(db)
    evidence_cp = sorted(orm.list_evidence_cp(db, id_rekomendasi), key=lambda r: r.id_evidence or 0, reverse=True)
    evidence_cap = sorted(orm.list_evidence_cap(db, id_rekomendasi), key=lambda r: r.id_evidence or 0, reverse=True)

    resp = http_resp.template(
        '/menu_sai/form_tanggapan_auditee.html',
        id_draft=id_draft,
        id_rekomendasi=id_rekomendasi,
        rekomendasi=rekomendasi,
        draft=draft,
        evidence=evidence,
        kategori_isu=kategori_isu,
        jenis_resiko=jenis_resiko,
        rating_resiko=rating_resiko,
        status=status,
        dept=dept,
        unit=unit,
        user_name=user_name,
        user_email=user_email,
        role=user_role,
        evidence_cp=evidence_cp,
        evidence_cap=evidence_cap,
        can_edit_cp=rights['can_edit_cp'],
        can_edit_cap=rights['can_edit_cap'],
        user_unit=rights['user_unit'],
    )
    db_gw.close(db)
    return resp


def delete_evidence_cp():
    id_rekomendasi = request.args.get('id_rekomendasi')
    id_evidence = request.args.get('id_evidence')
    db = open_sai_session()
    from application.cp_cap_ownership import resolve_cp_cap_rights
    from application.evidence_required import reject_evidence

    user_info = session.get('user') or {}
    rek = orm.get_rekomendasi(db, id_rekomendasi)
    rights = resolve_cp_cap_rights(db, orm, user_info.get('email'), user_info.get('role'), rek) if rek else {'can_edit_cp': False}
    if not rights.get('can_edit_cp'):
        db_gw.close(db)
        return reject_evidence('Gagal! Hanya unit CP yang dapat menghapus evidence CP.')

    ev = db_gw.get(db, SaiParEvidenceCp, int(id_evidence)) if id_evidence else None
    if ev:
        db_gw.delete(db, ev)
    db_gw.commit(db)
    db_gw.close(db)
    return http_resp.redirect_to('sai_routes.form_tanggapan_auditee', id_rekomendasi=id_rekomendasi)


def delete_evidence_cap():
    id_rekomendasi = request.args.get('id_rekomendasi')
    id_evidence = request.args.get('id_evidence')
    db = open_sai_session()
    from application.cp_cap_ownership import resolve_cp_cap_rights
    from application.evidence_required import reject_evidence

    user_info = session.get('user') or {}
    rek = orm.get_rekomendasi(db, id_rekomendasi)
    rights = resolve_cp_cap_rights(db, orm, user_info.get('email'), user_info.get('role'), rek) if rek else {'can_edit_cap': False}
    if not rights.get('can_edit_cap'):
        db_gw.close(db)
        return reject_evidence('Gagal! Hanya unit CAP yang dapat menghapus evidence CAP.')

    ev = db_gw.get(db, SaiParEvidenceCap, int(id_evidence)) if id_evidence else None
    if ev:
        db_gw.delete(db, ev)
    db_gw.commit(db)
    db_gw.close(db)
    return http_resp.redirect_to('sai_routes.form_tanggapan_auditee', id_rekomendasi=id_rekomendasi)


def submit_auditee():
    db = open_sai_session()
    from application.cp_cap_ownership import (
        resolve_cp_cap_rights,
        side_cp_complete,
        side_cap_complete,
    )
    from application.evidence_required import reject_evidence

    user_info = session.get('user') or {}
    user_email = user_info.get('email')
    user_role = user_info.get('role')

    id_draft = request.form.get('id_draft')
    id_rekomendasi = request.form.get('id_rekomendasi')
    rek = orm.get_rekomendasi(db, id_rekomendasi)
    if not rek:
        db_gw.close(db)
        return http_resp.redirect_to('sai_routes.draft_temuan_auditee')

    rights = resolve_cp_cap_rights(db, orm, user_email, user_role, rek)
    if not rights['can_edit_cp'] and not rights['can_edit_cap']:
        db_gw.close(db)
        return reject_evidence('Gagal! Unit Anda tidak berwenang submit CP/CAP pada rekomendasi ini.')

    form_cp = (request.form.get('correction_plan') or '').strip() or None
    form_td_cp = request.form.get('target_date_cp') or None
    form_cap = (request.form.get('corrective_action_plan') or '').strip() or None
    form_td_cap = request.form.get('target_date_cap') or None
    files_cp = request.files.getlist('evidence_cp')
    files_cap = request.files.getlist('evidence_cap')
    has_new_cp = any(f.filename for f in files_cp)
    has_new_cap = any(f.filename for f in files_cap)
    count_ev_cp = orm.count_evidence_cp(db, id_rekomendasi)
    count_ev_cap = orm.count_evidence_cap(db, id_rekomendasi)

    correction_plan = form_cp if rights['can_edit_cp'] else (rek.correction_plan or None)
    target_date_cp = form_td_cp if rights['can_edit_cp'] else rek.target_date_cp
    corrective_action_plan = form_cap if rights['can_edit_cap'] else (rek.corrective_action_plan or None)
    target_date_cap = form_td_cap if rights['can_edit_cap'] else rek.target_date_cap

    # Validasi sisi milik user
    if rights['can_edit_cp']:
        if not side_cp_complete(correction_plan, target_date_cp, count_ev_cp, has_new_cp):
            db_gw.close(db)
            return reject_evidence('Gagal! Unit CP wajib mengisi Correction Plan, target date, dan Evidence CP.')
    if rights['can_edit_cap']:
        if not side_cap_complete(corrective_action_plan, target_date_cap, count_ev_cap, has_new_cap):
            db_gw.close(db)
            return reject_evidence('Gagal! Unit CAP wajib mengisi Corrective Action Plan, target date, dan Evidence CAP.')

    # Tolak jika mencoba mengisi sisi yang bukan miliknya (payload dimanipulasi)
    if not rights['can_edit_cp'] and (form_cp or has_new_cp):
        db_gw.close(db)
        return reject_evidence('Gagal! Anda tidak berwenang mengubah CP.')
    if not rights['can_edit_cap'] and (form_cap or has_new_cap):
        db_gw.close(db)
        return reject_evidence('Gagal! Anda tidak berwenang mengubah CAP.')

    update_data = text("""
        UPDATE sai_par_rekomendasi_draft
        SET correction_plan = :cp,
            target_date_cp = :td_cp,
            corrective_action_plan = :cap,
            target_date_cap = :td_cap
        WHERE id_rekomendasi = :id_rekom
    """)
    db_gw.execute(db, update_data, {
        'cp': correction_plan,
        'td_cp': target_date_cp if target_date_cp else None,
        'cap': corrective_action_plan,
        'td_cap': target_date_cap if target_date_cap else None,
        'id_rekom': id_rekomendasi,
    })

    filetime = datetime.now().strftime('%Y%m%d%H%M%S')
    if rights['can_edit_cp']:
        for file in files_cp:
            if file and file.filename != '':
                filename = secure_filename(f'{filetime}-{file.filename}')
                filepath = os.path.join(Config.UPLOAD_FOLDER_SAI, filename)
                file.save(filepath)
                db_gw.execute(
                    db,
                    text('INSERT INTO sai_par_evidence_cp (evidence, id_rekomendasi) VALUES (:f, :id)'),
                    {'f': filename, 'id': id_rekomendasi},
                )
    if rights['can_edit_cap']:
        for file in files_cap:
            if file and file.filename != '':
                filename = secure_filename(f'{filetime}-{file.filename}')
                filepath = os.path.join(Config.UPLOAD_FOLDER_SAI, filename)
                file.save(filepath)
                db_gw.execute(
                    db,
                    text('INSERT INTO sai_par_evidence_cap (evidence, id_rekomendasi) VALUES (:f, :id)'),
                    {'f': filename, 'id': id_rekomendasi},
                )

    count_ev_cp = orm.count_evidence_cp(db, id_rekomendasi)
    count_ev_cap = orm.count_evidence_cap(db, id_rekomendasi)
    cp_needed = bool(rights['unit_cp'])
    cap_needed = bool(rights['unit_cap'])
    cp_ok = (not cp_needed) or side_cp_complete(correction_plan, target_date_cp, count_ev_cp, False)
    cap_ok = (not cap_needed) or side_cap_complete(corrective_action_plan, target_date_cap, count_ev_cap, False)

    if cp_ok and cap_ok:
        status = 'Submitted by Auditee' if APPROVAL_MODE == 'ON' else 'Tanggapan Approved'
        db_gw.execute(db, text("""
            UPDATE sai_par_rekomendasi_draft
            SET status_rekomendasi = :status
            WHERE id_rekomendasi = :id_rekomendasi
        """), {'status': status, 'id_rekomendasi': id_rekomendasi})
        db_gw.commit(db)
        db_gw.close(db)
        return http_resp.redirect_to('sai_routes.draft_temuan_auditee', id_draft=id_draft)

    # Sisi user sudah valid & tersimpan, tapi sisi unit lain belum lengkap
    db_gw.commit(db)
    db_gw.close(db)
    waiting = []
    if cp_needed and not cp_ok:
        waiting.append(f'CP oleh unit {rights["unit_cp"]}')
    if cap_needed and not cap_ok:
        waiting.append(f'CAP oleh unit {rights["unit_cap"]}')
    wait_msg = ' dan '.join(waiting) if waiting else 'unit lain'
    owned = []
    if rights['can_edit_cp']:
        owned.append('CP')
    if rights['can_edit_cap']:
        owned.append('CAP')
    owned_msg = ' dan '.join(owned) if owned else 'data'
    # 200 + alert + redirect: bukan error validasi sisi user
    safe = (
        f'{owned_msg} unit Anda sudah tersimpan. '
        f'Status belum Submitted karena masih menunggu {wait_msg}.'
    ).replace("'", "\\'")
    return http_resp.raw(
        f"<script>alert('{safe}'); window.location.href='/form_tanggapan_auditee?id_rekomendasi={id_rekomendasi}';</script>",
        status=200,
    )
def form_review_auditee():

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
    
    evidence = orm.list_evidence_draft(db, id_draft)
    draft_obj = orm.get_draft(db, id_draft)
    draft = [draft_obj] if draft_obj else []
    kategori_isu = orm.list_kategori_isu(db)
    jenis_resiko = orm.list_jenis_resiko(db)
    rating_resiko = orm.list_rating_resiko(db)
    status = orm.list_status(db)
    dept = orm.list_departement(db)
    unit = orm.list_unit(db)
    evidence_cp = sorted(orm.list_evidence_cp(db, id_rekomendasi), key=lambda r: r.id_evidence or 0, reverse=True)
    evidence_cap = sorted(orm.list_evidence_cap(db, id_rekomendasi), key=lambda r: r.id_evidence or 0, reverse=True)

    return http_resp.template('/menu_sai/form_review_auditee.html', id_draft = id_draft, id_rekomendasi = id_rekomendasi, rekomendasi = rekomendasi, draft = draft, evidence = evidence, kategori_isu = kategori_isu, jenis_resiko = jenis_resiko, rating_resiko = rating_resiko, status = status, dept = dept, unit = unit, user_name = user_name, user_email = user_email, role = user_role, evidence_cp = evidence_cp, evidence_cap = evidence_cap)

def rejected_ketua_auditee():
    db = open_sai_session()

    id_rekomendasi = request.form.get('id_rekomendasi')
    id_draft = request.form.get('id_draft')
    comment = request.form.get('comment')

    query = text("""
        UPDATE sai_par_rekomendasi_draft
        SET status_rekomendasi = 'Tanggapan Rejected by Ketua Tim', comment = :comment
        WHERE id_rekomendasi = :id_rekomendasi
    """)

    db_gw.execute(db, query, {"comment": comment, "id_rekomendasi": id_rekomendasi})
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_temuan_auditee', id_draft=id_draft)
def approved_ketua_auditee():
    db = open_sai_session()

    id_rekomendasi = request.args.get('id_rekomendasi')
    id_draft = request.args.get('id_draft')

    query = text("""
        UPDATE sai_par_rekomendasi_draft
        SET status_rekomendasi = 'Tanggapan Approved by Ketua Tim', comment = ''
        WHERE id_rekomendasi = :id_rekomendasi
    """)

    db_gw.execute(db, query, {"id_rekomendasi": id_rekomendasi})
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_temuan_auditee', id_draft=id_draft)
def rejected_vp_auditee():
    db = open_sai_session()

    id_rekomendasi = request.form.get('id_rekomendasi')
    id_draft = request.form.get('id_draft')
    comment = request.form.get('comment')

    query = text("""
        UPDATE sai_par_rekomendasi_draft
        SET status_rekomendasi = 'Tanggapan Rejected by VP', comment = :comment
        WHERE id_rekomendasi = :id_rekomendasi
    """)

    db_gw.execute(db, query, {"comment": comment, "id_rekomendasi": id_rekomendasi})
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_temuan_auditee', id_draft=id_draft)
def approved_vp_auditee():
    db = open_sai_session()

    id_rekomendasi = request.args.get('id_rekomendasi')
    id_draft = request.args.get('id_draft')

    query = text("""
        UPDATE sai_par_rekomendasi_draft
        SET status_rekomendasi = 'Tanggapan Approved', comment = ''
        WHERE id_rekomendasi = :id_rekomendasi
    """)

    db_gw.execute(db, query, {"id_rekomendasi": id_rekomendasi})
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_temuan_auditee', id_draft=id_draft)
def form_view_tanggapan():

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
    
    evidence = orm.list_evidence_draft(db, id_draft)
    draft_obj = orm.get_draft(db, id_draft)
    draft = [draft_obj] if draft_obj else []
    kategori_isu = orm.list_kategori_isu(db)
    jenis_resiko = orm.list_jenis_resiko(db)
    rating_resiko = orm.list_rating_resiko(db)
    status = orm.list_status(db)
    dept = orm.list_departement(db)
    unit = orm.list_unit(db)
    evidence_cp = sorted(orm.list_evidence_cp(db, id_rekomendasi), key=lambda r: r.id_evidence or 0, reverse=True)
    evidence_cap = sorted(orm.list_evidence_cap(db, id_rekomendasi), key=lambda r: r.id_evidence or 0, reverse=True)

    return http_resp.template('/menu_sai/form_view_rekomendasi.html', id_draft = id_draft, id_rekomendasi = id_rekomendasi, rekomendasi = rekomendasi, draft = draft, evidence = evidence, kategori_isu = kategori_isu, jenis_resiko = jenis_resiko, rating_resiko = rating_resiko, status = status, dept = dept, unit = unit, user_name = user_name, user_email = user_email, role = user_role,evidence_cap = evidence_cap, evidence_cp = evidence_cp)

def draft_tindak_lanjut():
    # Validasi Session & User Info
    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')
    else:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    # Ambil Data untuk Dropdown Filter
    years = orm.list_draft_years(db)
    departement = orm.list_departement(db)

    # Inisialisasi variabel default
    rekomendasi = 'none'
    year_val = None
    kegiatan_val = ""
    id_rekom_val = ""

    if request.method == 'POST':
        # Tangkap semua input dari Form
        year_val = request.form.get('tahun')
        status = request.form.get('status')
        dept_alias = request.form.get('get_dept')
        unit_form = request.form.get('unit')
        kegiatan_val = request.form.get('kegiatan')
        id_rekom_val = request.form.get('id_rekomendasi')

        # Bangun Base Query dengan CTE untuk mengambil Progress Terakhir
        # sfdt = sai_form_draft_temuan
        # sprd = sai_par_rekomendasi_draft
        # lp   = latest_progress (dari tabel sai_par_progress_rekomendasi)
        sql_str = """
            WITH latest_progress AS (
                SELECT spr.*, 
                       ROW_NUMBER() OVER(PARTITION BY spr.id_rekomendasi ORDER BY id_progress DESC) as rn
                FROM sai_par_progress_rekomendasi spr
            )
            SELECT sfdt.*, sprd.*, lp.*
            FROM sai_form_draft_temuan sfdt
            LEFT JOIN sai_par_rekomendasi_draft sprd ON sprd.id_draft = sfdt.id_draft
            LEFT JOIN latest_progress lp ON lp.id_rekomendasi = sprd.id_rekomendasi AND lp.rn = 1
            WHERE 1=1
        """
        params = {}

        # Tambahkan Filter Dinamis (Hanya jika diisi user)
        if year_val:
            sql_str += " AND sfdt.tahun = :year"
            params['year'] = year_val

        if id_rekom_val and id_rekom_val.strip() != "":
            sql_str += " AND CAST(sprd.id_rekomendasi AS TEXT) = :id_rekom"
            params['id_rekom'] = id_rekom_val.strip()

        if status:
            sql_str += " AND (sprd.status_cp = :status OR sprd.status_cap = :status)"
            params['status'] = status

        if dept_alias:
            sql_str += " AND (sprd.departement_cp = :dept OR sprd.departement_cap = :dept)"
            params['dept'] = dept_alias

        if unit_form:
            sql_str += " AND (sprd.unit_cp = :unit OR sprd.unit_cap = :unit)"
            params['unit'] = unit_form

        if kegiatan_val:
            sql_str += " AND sfdt.kegiatan ILIKE :kegiatan"
            params['kegiatan'] = f"%{kegiatan_val}%"

        # Proteksi Data berdasarkan Role Auditee
        if 'Auditee' in user_role or 'auditee' in user_role:
            user_unit_data = orm.get_unit_by_email(db, user_email)
            if user_unit_data:
                sql_str += " AND (sprd.unit_cp = :u_pic OR sprd.unit_cap = :u_pic)"
                params["u_pic"] = user_unit_data.nama_unit
            else:
                sql_str += " AND 1=0" 

        # Eksekusi Query
        rekomendasi = db_gw.execute(db, text(sql_str), params).fetchall()
        
        return http_resp.template('menu_sai/draft_tindak_lanjut.html', 
                               rekomendasi=rekomendasi, 
                               years=years, 
                               year=year_val, 
                               departement=departement, 
                               kegiatan_val=kegiatan_val,
                               id_rekom_val=id_rekom_val,
                               user_name=user_name, 
                               user_email=user_email, 
                               role=user_role)

    else:
        # Logika GET
        id_draft_arg = request.args.get('id_draft')
        if id_draft_arg:
            sql_get = """
                WITH latest_progress AS (
                    SELECT spr.*, ROW_NUMBER() OVER(PARTITION BY spr.id_rekomendasi ORDER BY id_progress DESC) as rn
                    FROM sai_par_progress_rekomendasi spr
                )
                SELECT sfdt.*, sprd.*, lp.*
                FROM sai_form_draft_temuan sfdt
                LEFT JOIN sai_par_rekomendasi_draft sprd ON sprd.id_draft = sfdt.id_draft
                LEFT JOIN latest_progress lp ON lp.id_rekomendasi = sprd.id_rekomendasi AND lp.rn = 1
                WHERE sprd.id_draft = :id_draft
            """
            params_get = {"id_draft": id_draft_arg}

            if 'Auditee' in user_role or 'auditee' in user_role:
                user_unit_data = orm.get_unit_by_email(db, user_email)
                if user_unit_data:
                    sql_get += " AND (sprd.unit_cp = :u_pic OR sprd.unit_cap = :u_pic)"
                    params_get["u_pic"] = user_unit_data.nama_unit

            rekomendasi = db_gw.execute(db, text(sql_get), params_get).fetchall()
        else:
            rekomendasi = 'none'

        return http_resp.template('menu_sai/draft_tindak_lanjut.html', 
                               rekomendasi=rekomendasi, 
                               years=years, 
                               departement=departement, 
                               user_name=user_name, 
                               user_email=user_email, 
                               role=user_role)

def form_tindak_lanjut_auditee():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()
    from application.cp_cap_ownership import resolve_cp_cap_rights
    from application.evidence_required import require_existing_or_upload, reject_evidence

    if request.method == 'POST':
        id_draft = request.form.get('id_draft')
        id_rekomendasi = request.form.get('id_rekomendasi')
        rek = orm.get_rekomendasi(db, id_rekomendasi)
        if not rek:
            db_gw.close(db)
            return http_resp.redirect_to('sai_routes.draft_tindak_lanjut')

        rights = resolve_cp_cap_rights(db, orm, user_email, user_role, rek)
        if not rights['can_edit_cp'] and not rights['can_edit_cap']:
            db_gw.close(db)
            return reject_evidence('Gagal! Unit Anda tidak berwenang mengisi progress CP/CAP.')

        update_progress_cp = (request.form.get('update_progress_cp') or '').strip()
        update_progress_cap = (request.form.get('update_progress_cap') or '').strip()
        evidence_cp = request.files.getlist('evidence_cp')
        evidence_cap = request.files.getlist('evidence_cap')
        count_ev_cp = orm.count_evidence_cp_close(db, id_rekomendasi)
        count_ev_cap = orm.count_evidence_cap_close(db, id_rekomendasi)

        if not rights['can_edit_cp']:
            update_progress_cp = ''
            evidence_cp = []
        if not rights['can_edit_cap']:
            update_progress_cap = ''
            evidence_cap = []

        if rights['can_edit_cp'] and update_progress_cp:
            bad = require_existing_or_upload(count_ev_cp, evidence_cp, 'Gagal! Evidence (CP) wajib diisi.')
            if bad:
                db_gw.close(db)
                return bad
        if rights['can_edit_cap'] and update_progress_cap:
            bad = require_existing_or_upload(count_ev_cap, evidence_cap, 'Gagal! Evidence (CAP) wajib diisi.')
            if bad:
                db_gw.close(db)
                return bad

        if rights['can_edit_cp'] and update_progress_cp:
            db_gw.execute(db, text(
                "insert into sai_par_progress_rekomendasi_cp (progress, id_rekomendasi, id_draft) "
                "values(:p, :idr, :idd)"
            ), {'p': update_progress_cp, 'idr': id_rekomendasi, 'idd': id_draft})

        if rights['can_edit_cap'] and update_progress_cap:
            db_gw.execute(db, text(
                "insert into sai_par_progress_rekomendasi_cap (progress, id_rekomendasi, id_draft) "
                "values(:p, :idr, :idd)"
            ), {'p': update_progress_cap, 'idr': id_rekomendasi, 'idd': id_draft})

        filetime = str(datetime.now().strftime('%Y%m%d%H%M%S'))
        if rights['can_edit_cp']:
            for file in evidence_cp:
                if file.filename != '':
                    filename = secure_filename(filetime + '-' + file.filename)
                    filepath = os.path.join(Config.UPLOAD_FOLDER_SAI, filename)
                    file.save(filepath)
                    db_gw.add(db, SaiParEvidenceCpClose(evidence=filename, id_rekomendasi=id_rekomendasi))
        if rights['can_edit_cap']:
            for file in evidence_cap:
                if file.filename != '':
                    filename = secure_filename(filetime + '-' + file.filename)
                    filepath = os.path.join(Config.UPLOAD_FOLDER_SAI, filename)
                    file.save(filepath)
                    db_gw.add(db, SaiParEvidenceCapClose(evidence=filename, id_rekomendasi=id_rekomendasi))

        db_gw.commit(db)
        db_gw.close(db)
        return http_resp.redirect_to('sai_routes.form_tindak_lanjut_auditee', id_rekomendasi=id_rekomendasi)

    id_rekomendasi = request.args.get('id_rekomendasi')
    rek_obj = orm.get_rekomendasi(db, id_rekomendasi)
    rekomendasi = [rek_obj] if rek_obj else []
    if not rekomendasi:
        db_gw.close(db)
        return http_resp.redirect_to('sai_routes.draft_tindak_lanjut')

    rights = resolve_cp_cap_rights(db, orm, user_email, user_role, rek_obj)
    id_draft = rekomendasi[0][12]

    evidence = orm.list_evidence_draft(db, id_draft)
    draft_obj = orm.get_draft(db, id_draft)
    draft = [draft_obj] if draft_obj else []
    kategori_isu = orm.list_kategori_isu(db)
    jenis_resiko = orm.list_jenis_resiko(db)
    rating_resiko = orm.list_rating_resiko(db)
    status = orm.list_status(db)
    dept = orm.list_departement(db)
    unit = orm.list_unit(db)
    progress_cp = orm.list_progress_cp(db, id_rekomendasi)
    progress_cap = orm.list_progress_cap(db, id_rekomendasi)
    evidence_cp = sorted(orm.list_evidence_cp_close(db, id_rekomendasi), key=lambda r: r.id_evidence or 0, reverse=True)
    evidence_cap = sorted(orm.list_evidence_cap_close(db, id_rekomendasi), key=lambda r: r.id_evidence or 0, reverse=True)
    len_progress_cp = len(progress_cp)
    len_progress_cap = len(progress_cap)
    resp = http_resp.template(
        '/menu_sai/form_tindak_lanjut_auditee.html',
        id_draft=id_draft,
        id_rekomendasi=id_rekomendasi,
        rekomendasi=rekomendasi,
        draft=draft,
        evidence=evidence,
        kategori_isu=kategori_isu,
        jenis_resiko=jenis_resiko,
        rating_resiko=rating_resiko,
        status=status,
        dept=dept,
        unit=unit,
        progress_cp=progress_cp,
        progress_cap=progress_cap,
        user_name=user_name,
        user_email=user_email,
        role=user_role,
        len_progress_cp=len_progress_cp,
        len_progress_cap=len_progress_cap,
        evidence_cp=evidence_cp,
        evidence_cap=evidence_cap,
        can_edit_cp=rights['can_edit_cp'],
        can_edit_cap=rights['can_edit_cap'],
        user_unit=rights['user_unit'],
    )
    db_gw.close(db)
    return resp

def delete_evidence_cp_close():
    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    user_info = session['user']
    id_rekomendasi = request.args.get('id_rekomendasi')
    id_evidence = request.args.get('id_evidence')
    db = open_sai_session()
    from application.cp_cap_ownership import resolve_cp_cap_rights
    from application.evidence_required import reject_evidence

    rek = orm.get_rekomendasi(db, id_rekomendasi)
    rights = resolve_cp_cap_rights(db, orm, user_info.get('email'), user_info.get('role'), rek) if rek else {'can_edit_cp': False}
    if not rights.get('can_edit_cp'):
        db_gw.close(db)
        return reject_evidence('Gagal! Hanya unit CP yang dapat menghapus evidence CP.')

    ev = db_gw.get(db, SaiParEvidenceCpClose, int(id_evidence)) if id_evidence else None
    if ev:
        db_gw.delete(db, ev)
    db_gw.commit(db)
    db_gw.close(db)
    return http_resp.redirect_to('sai_routes.form_tindak_lanjut_auditee', id_rekomendasi=id_rekomendasi)


def delete_evidence_cap_close():
    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    user_info = session['user']
    id_rekomendasi = request.args.get('id_rekomendasi')
    id_evidence = request.args.get('id_evidence')
    db = open_sai_session()
    from application.cp_cap_ownership import resolve_cp_cap_rights
    from application.evidence_required import reject_evidence

    rek = orm.get_rekomendasi(db, id_rekomendasi)
    rights = resolve_cp_cap_rights(db, orm, user_info.get('email'), user_info.get('role'), rek) if rek else {'can_edit_cap': False}
    if not rights.get('can_edit_cap'):
        db_gw.close(db)
        return reject_evidence('Gagal! Hanya unit CAP yang dapat menghapus evidence CAP.')

    ev = db_gw.get(db, SaiParEvidenceCapClose, int(id_evidence)) if id_evidence else None
    if ev:
        db_gw.delete(db, ev)
    db_gw.commit(db)
    db_gw.close(db)
    return http_resp.redirect_to('sai_routes.form_tindak_lanjut_auditee', id_rekomendasi=id_rekomendasi)


def submit_tindak_lanjut():
    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    user_info = session['user']
    user_email = user_info.get('email')
    user_role = user_info.get('role')
    db = open_sai_session()
    from application.cp_cap_ownership import resolve_cp_cap_rights, progress_side_complete
    from application.evidence_required import reject_evidence

    id_draft = request.form.get('id_draft')
    id_rekomendasi = request.form.get('id_rekomendasi')
    rek = orm.get_rekomendasi(db, id_rekomendasi)
    if not rek:
        db_gw.close(db)
        return http_resp.redirect_to('sai_routes.draft_tindak_lanjut')

    rights = resolve_cp_cap_rights(db, orm, user_email, user_role, rek)
    if not rights['can_edit_cp'] and not rights['can_edit_cap']:
        db_gw.close(db)
        return reject_evidence('Gagal! Unit Anda tidak berwenang submit tindak lanjut CP/CAP.')

    form_cp = (request.form.get('update_progress_cp') or '').strip() or None
    form_cap = (request.form.get('update_progress_cap') or '').strip() or None
    files_cp = request.files.getlist('evidence_cp')
    files_cap = request.files.getlist('evidence_cap')

    # Abaikan payload sisi yang bukan milik unit (antisipasi field bocor dari JS/UI)
    if not rights['can_edit_cp']:
        form_cp = None
        files_cp = []
    if not rights['can_edit_cap']:
        form_cap = None
        files_cap = []

    has_new_cp = any(f.filename for f in files_cp)
    has_new_cap = any(f.filename for f in files_cap)
    count_ev_cp = orm.count_evidence_cp_close(db, id_rekomendasi)
    count_ev_cap = orm.count_evidence_cap_close(db, id_rekomendasi)
    progress_cp_rows = orm.list_progress_cp(db, id_rekomendasi)
    progress_cap_rows = orm.list_progress_cap(db, id_rekomendasi)

    def _progress_text(rows):
        if not rows:
            return ''
        row = rows[0]
        val = getattr(row, 'progress', None)
        if val is None and hasattr(row, '__getitem__'):
            # kolom: id_progress, id_draft, id_rekomendasi, progress
            try:
                val = row[3]
            except Exception:
                val = ''
        return (str(val).strip() if val is not None else '')

    existing_cp = _progress_text(progress_cp_rows)
    existing_cap = _progress_text(progress_cap_rows)
    update_progress_cp = form_cp if rights['can_edit_cp'] else None
    update_progress_cap = form_cap if rights['can_edit_cap'] else None

    if rights['can_edit_cp']:
        check_cp = update_progress_cp or existing_cp
        if not progress_side_complete(check_cp, count_ev_cp, has_new_cp):
            db_gw.close(db)
            return reject_evidence('Gagal! Unit CP wajib mengisi progress CP dan Evidence CP.')

    if rights['can_edit_cap']:
        check_cap = update_progress_cap or existing_cap
        if not progress_side_complete(check_cap, count_ev_cap, has_new_cap):
            db_gw.close(db)
            return reject_evidence('Gagal! Unit CAP wajib mengisi progress CAP dan Evidence CAP.')

    if rights['can_edit_cp'] and update_progress_cp:
        db_gw.add(db, SaiParProgressRekomendasiCp(
            progress=update_progress_cp, id_rekomendasi=id_rekomendasi, id_draft=id_draft,
        ))
    if rights['can_edit_cap'] and update_progress_cap:
        db_gw.add(db, SaiParProgressRekomendasiCap(
            progress=update_progress_cap, id_rekomendasi=id_rekomendasi, id_draft=id_draft,
        ))

    filetime = str(datetime.now().strftime('%Y%m%d%H%M%S'))
    if rights['can_edit_cp']:
        for file in files_cp:
            if file and file.filename != '':
                filename = secure_filename(filetime + '-' + file.filename)
                file.save(os.path.join(Config.UPLOAD_FOLDER_SAI, filename))
                db_gw.add(db, SaiParEvidenceCpClose(evidence=filename, id_rekomendasi=id_rekomendasi))
    if rights['can_edit_cap']:
        for file in files_cap:
            if file and file.filename != '':
                filename = secure_filename(filetime + '-' + file.filename)
                file.save(os.path.join(Config.UPLOAD_FOLDER_SAI, filename))
                db_gw.add(db, SaiParEvidenceCapClose(evidence=filename, id_rekomendasi=id_rekomendasi))

    db_gw.flush(db) if hasattr(db_gw, 'flush') else None
    try:
        db.flush()
    except Exception:
        pass

    count_ev_cp = orm.count_evidence_cp_close(db, id_rekomendasi)
    count_ev_cap = orm.count_evidence_cap_close(db, id_rekomendasi)
    progress_cp_rows = orm.list_progress_cp(db, id_rekomendasi)
    progress_cap_rows = orm.list_progress_cap(db, id_rekomendasi)
    cp_needed = bool(rights['unit_cp'])
    cap_needed = bool(rights['unit_cap'])
    cp_text = _progress_text(progress_cp_rows) or (update_progress_cp or '')
    cap_text = _progress_text(progress_cap_rows) or (update_progress_cap or '')
    # hitung juga file baru di request yang baru diupload (sebelum commit count sudah include via flush)
    cp_ok = (not cp_needed) or progress_side_complete(cp_text, count_ev_cp, False)
    cap_ok = (not cap_needed) or progress_side_complete(cap_text, count_ev_cap, False)

    if cp_ok and cap_ok:
        db_gw.execute(db, text(
            "update sai_par_rekomendasi_draft set status_rekomendasi = 'Tindak Lanjut Submitted' "
            "where id_rekomendasi = :id"
        ), {'id': id_rekomendasi})
        db_gw.commit(db)
        db_gw.close(db)
        return http_resp.redirect_to('sai_routes.draft_tindak_lanjut', id_draft=id_draft)

    db_gw.commit(db)
    db_gw.close(db)
    waiting = []
    if cp_needed and not cp_ok:
        waiting.append(f'CP oleh unit {rights["unit_cp"]}')
    if cap_needed and not cap_ok:
        waiting.append(f'CAP oleh unit {rights["unit_cap"]}')
    wait_msg = ' dan '.join(waiting) if waiting else 'unit lain'
    owned = []
    if rights['can_edit_cp']:
        owned.append('CP')
    if rights['can_edit_cap']:
        owned.append('CAP')
    owned_msg = ' dan '.join(owned) if owned else 'Progress'
    safe = (
        f'{owned_msg} unit Anda sudah tersimpan. '
        f'Status belum Submitted karena masih menunggu {wait_msg}.'
    ).replace("'", "\\'")
    return http_resp.raw(
        f"<script>alert('{safe}'); window.location.href='/form_tindak_lanjut_auditee?id_rekomendasi={id_rekomendasi}';</script>",
        status=200,
    )
def form_review_tindak_lanjut():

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

        # update tindak lanjut
        update_progress         = request.form.get('update_progress')

        update_rekomendasi = text(f"insert into sai_par_progress_rekomendasi (progress, id_rekomendasi, id_draft) \
                                values('{update_progress}', '{id_rekomendasi}', '{id_draft}')")
        par_rekomendasi = {
            "update_progress" : update_progress
        }

        db_gw.execute(db, update_rekomendasi, par_rekomendasi)

        db_gw.commit(db)

        return http_resp.redirect_to('sai_routes.form_review_tindak_lanjut', id_rekomendasi = id_rekomendasi)
    else :

        id_rekomendasi = request.args.get('id_rekomendasi')
        rek_obj = orm.get_rekomendasi(db, id_rekomendasi)
        rekomendasi = [rek_obj] if rek_obj else []

        id_draft = rekomendasi[0][12]

        evidence = orm.list_evidence_draft(db, id_draft)
        draft_obj = orm.get_draft(db, id_draft)
        draft = [draft_obj] if draft_obj else []
        kategori_isu = orm.list_kategori_isu(db)
        jenis_resiko = orm.list_jenis_resiko(db)
        rating_resiko = orm.list_rating_resiko(db)
        status = orm.list_status(db)
        dept = orm.list_departement(db)
        unit = orm.list_unit(db)
        progress_cp = orm.list_progress_cp(db, id_rekomendasi)
        progress_cap = orm.list_progress_cap(db, id_rekomendasi)

        evidence_cp = sorted(orm.list_evidence_cp_close(db, id_rekomendasi), key=lambda r: r.id_evidence or 0, reverse=True)
        evidence_cap = sorted(orm.list_evidence_cap_close(db, id_rekomendasi), key=lambda r: r.id_evidence or 0, reverse=True)
        len_progress_cp     = len(progress_cp)
        len_progress_cap    = len(progress_cap)

        return http_resp.template('/menu_sai/form_review_tindak_lanjut.html', id_draft = id_draft, id_rekomendasi = id_rekomendasi, rekomendasi = rekomendasi, draft = draft, evidence = evidence, kategori_isu = kategori_isu, jenis_resiko = jenis_resiko, rating_resiko = rating_resiko, status = status, dept = dept, unit = unit, progress_cp = progress_cp, progress_cap = progress_cap, len_progress_cp = len_progress_cp, len_progress_cap = len_progress_cap, user_name = user_name, user_email = user_email, role = user_role, evidence_cp = evidence_cp, evidence_cap = evidence_cap)

def reject_auditor_tindak_lanjut():
    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_rekomendasi = request.form.get('id_rekomendasi')
    id_draft = request.form.get('id_draft')
    comment = request.form.get('comment')
    status_cp = request.form.get('status_cp')
    status_cap = request.form.get('status_cap')

    query = text(f"""
        UPDATE sai_par_rekomendasi_draft
        SET comment = '{comment}',
            status_rekomendasi = 'Tindak Lanjut Rejected by Auditor',
            status_cp = '{status_cp}',
            status_cap = '{status_cap}'
        WHERE id_rekomendasi = '{id_rekomendasi}'
    """)

    db_gw.execute(db, query)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_tindak_lanjut', id_draft=id_draft)
def approve_auditor_tindak_lanjut():
    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_rekomendasi = request.args.get('id_rekomendasi')
    id_draft = request.args.get('id_draft')
    status_cp = request.args.get('status_cp')
    status_cap = request.args.get('status_cap')

    query = text(f"""
        UPDATE sai_par_rekomendasi_draft
        SET status_rekomendasi = 'Tindak Lanjut Approved by Auditor',
            comment = '',
            status_cp = '{status_cp}',
            status_cap = '{status_cap}'
        WHERE id_rekomendasi = '{id_rekomendasi}'    
    """)

    db_gw.execute(db, query)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_tindak_lanjut', id_draft=id_draft)
def rejected_ketua_tindak_lanjut():
    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_rekomendasi = request.form.get('id_rekomendasi')
    id_draft = request.form.get('id_draft')
    comment = request.form.get('comment')
    status_cp = request.form.get('status_cp')
    status_cap = request.form.get('status_cap')

    query = text(f"""
        UPDATE sai_par_rekomendasi_draft 
        SET comment = '{comment}', 
            status_rekomendasi = 'Tindak Lanjut Rejected by Ketua Tim',
            status_cp = '{status_cp}', 
            status_cap = '{status_cap}' 
        WHERE id_rekomendasi = '{id_rekomendasi}'
    """)

    db_gw.execute(db, query)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_tindak_lanjut', id_draft=id_draft)
def approved_ketua_tindak_lanjut():
    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_rekomendasi = request.args.get('id_rekomendasi')
    id_draft = request.args.get('id_draft')
    status_cp = request.args.get('status_cp')
    status_cap = request.args.get('status_cap')

    query = text(f"""
        UPDATE sai_par_rekomendasi_draft 
        SET status_rekomendasi = 'Tindak Lanjut Approved by Ketua Tim', 
            comment = '',
            status_cp = '{status_cp}', 
            status_cap = '{status_cap}' 
        WHERE id_rekomendasi = '{id_rekomendasi}'
    """)

    db_gw.execute(db, query)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_tindak_lanjut', id_draft=id_draft)
def rejected_vp_tindak_lanjut():
    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_rekomendasi = request.form.get('id_rekomendasi')
    id_draft = request.form.get('id_draft')
    comment = request.form.get('comment')
    status_cp = request.form.get('status_cp')
    status_cap = request.form.get('status_cap')

    query = text(f"""
        UPDATE sai_par_rekomendasi_draft 
        SET status_rekomendasi = 'Tindak Lanjut Rejected by VP', 
            comment = '{comment}',
            status_cp = '{status_cp}', 
            status_cap = '{status_cap}' 
        WHERE id_rekomendasi = '{id_rekomendasi}'
    """)

    db_gw.execute(db, query)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_tindak_lanjut', id_draft=id_draft)
def approved_vp_tindak_lanjut():
    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_rekomendasi = request.args.get('id_rekomendasi')
    id_draft = request.args.get('id_draft')
    status_cp = request.args.get('status_cp')
    status_cap = request.args.get('status_cap')

    query = text(f"""
        UPDATE sai_par_rekomendasi_draft 
        SET status_rekomendasi = 'Tindak Lanjut Approved', 
            comment = '',
            status_cp = '{status_cp}', 
            status_cap = '{status_cap}' 
        WHERE id_rekomendasi = '{id_rekomendasi}'
    """)        

    db_gw.execute(db, query)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_tindak_lanjut', id_draft=id_draft)
def assign_tindak_lanjut():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')
    else:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_rekomendasi  = request.form.get('id_rekomendasi')
    id_draft        = request.form.get('id_draft')
    comment         = request.form.get('comment')

    status_cp   = request.form.get('status_cp')
    status_cap   = request.form.get('status_cap')
    
    query           = text(f"update sai_par_rekomendasi_draft set comment = '{comment}', status_rekomendasi = 'Tindak Lanjut Rejected'\
                        , status_cp = '{status_cp}', status_cap = '{status_cap}' where id_rekomendasi = '{id_rekomendasi}'")

    db_gw.execute(db, query)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_tindak_lanjut', id_draft = id_draft)
def approve_tindak_lanjut():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')
    else:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_rekomendasi  = request.args.get('id_rekomendasi')
    id_draft        = request.args.get('id_draft')

    status_cp   = request.args.get('status_cp')
    status_cap   = request.args.get('status_cap')

    query = text(f"update sai_par_rekomendasi_draft set status_rekomendasi = 'Tindak Lanjut Approved', comment = ''\
                , status_cp = '{status_cp}', status_cap = '{status_cap}' where id_rekomendasi = '{id_rekomendasi}'")

    db_gw.execute(db, query)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.draft_tindak_lanjut', id_draft = id_draft)
def update_status_tindak_lanjut():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')
    else:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_rekomendasi  = request.args.get('id_rekomendasi')
    status          = request.args.get('status')

    query = text(f"update sai_par_rekomendasi_draft set status = '{status}' where id_rekomendasi = '{id_rekomendasi}'")

    db_gw.execute(db, query)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.form_review_tindak_lanjut', id_rekomendasi = id_rekomendasi)
def dashboard_tindak_lanjut():
    
    if 'user' in session:
        user_info = session['user']

        print("================= DATA SESSION PENGGUNA =================")
        print(user_info)
        print("=========================================================")

        return http_resp.template('/menu_sai/dashboard_tindak_lanjut.html', 
                                user_name = user_info.get('name'), 
                                user_email = user_info.get('email'), 
                                role = user_info.get('role')
                            )

    return http_resp.redirect_to('home_routes.home')
def auto_update_status_db():
    """Fungsi update otomatis status jadi overdue"""
    db = open_sai_session()
    query_sync = text("""
        UPDATE sai_par_rekomendasi_draft 
        SET status_cp = 'Overdue' 
        WHERE target_date_cp < CURRENT_DATE 
          AND status_cp IN ('Proses', 'On Progress');
          
        UPDATE sai_par_rekomendasi_draft 
        SET status_cap = 'Overdue' 
        WHERE target_date_cap < CURRENT_DATE 
          AND status_cap IN ('Proses', 'On Progress');
    """)

    try :
        db_gw.execute(db, query_sync)
        db_gw.commit(db)
    except Exception as e:
        db_gw.rollback(db)
        print(f"Error Sync Database: {e}")

def api_summary_tindak_lanjut():
    auto_update_status_db()

    db = open_sai_session()

    # Mengambil data session
    user_session = session.get('user', {})
    user_email = user_session.get('email', '')
    user_role = user_session.get('role', [])
    user_dept = user_session.get('departement', None)
    user_unit = user_session.get('unit', None)

    if isinstance(user_role, str):
        user_role = [user_role]

    # Memberikan hak akases
    filter_clause = ""
    params = {}
    allowed_dept = []
    unit_filter_clause = ""
    unit_params = {}

    # Tim Audit dapat lihat semua
    super_user_roles = ['Audit Monitoring', 'Anggota', 'Ketua Tim', 'VP Audit Internal']

    is_super_user = any(role in user_role for role in super_user_roles)

    if is_super_user:
        filter_clause = ""
        allowed_dept = []
        unit_filter_clause = ""

    # Direktur meilihat departement yang terdaftar
    elif get_director_access(user_email):
        director_data = get_director_access(user_email)
        dept_list = director_data.get('dept_alias', [])
        allowed_dept = dept_list


        if dept_list:
                params = {'dept_list': tuple(dept_list)}
                filter_clause = """
                    WHERE (r.departement_cp IN :dept_list)
                        OR (r.departement_cap IN :dept_list)
                """
                unit_params = {'dept_list': tuple(dept_list)}
                unit_filter_clause = " WHERE nama_dept IN :dept_list "

        else:
            filter_clause = " WHERE 1=0 "
            unit_filter_clause = " WHERE 1=0 "

    # Auditee melihat unit pic
    elif user_dept and user_unit:
        allowed_dept = [user_dept]
        params = {"user_dept": user_dept, "user_unit": user_unit}
        
        filter_clause = """
            WHERE (r.departement_cp = :user_dept AND r.unit_cp = :user_unit)
                OR (r.departement_cap = :user_dept AND r.unit_cap = :user_unit)
        """
        unit_params = {"user_unit": user_unit}
        unit_filter_clause = " WHERE nama_unit = :user_unit "

    else:
        filter_clause = " WHERE 1=0 "
        unit_filter_clause = " WHERE 1=0 "

    try:
        query_string = f"""
            WITH 
            unique_units AS (
                SELECT DISTINCT ON (nama_unit) 
                    id_unit, nama_unit, nama_pic, nama_dept
                FROM sai_par_unit
                ORDER BY nama_unit, id_unit DESC
            ),

            -- Filter Data Rekomendasi Sesuai Role
            filtered_rekomendasi AS (
                SELECT * FROM sai_par_rekomendasi_draft r
                {filter_clause}
            ),

            -- Hitung Statistik (CP & CAP dipisah barisnya untuk dihitung statusnya)
            action_plans AS (
                SELECT id_rekomendasi, 'CP' as type, status_cp as status
                FROM filtered_rekomendasi 
                WHERE correction_plan IS NOT NULL AND correction_plan != ''
                UNION ALL
                SELECT id_rekomendasi, 'CAP' as type, status_cap as status
                FROM filtered_rekomendasi 
                WHERE corrective_action_plan IS NOT NULL AND corrective_action_plan != ''
            )
            , summary AS (
                SELECT
                    COUNT(*) AS total_action_plan,
                    COALESCE(COUNT(*) FILTER (WHERE status = 'Selesai'), 0) AS total_selesai,
                    COALESCE(COUNT(*) FILTER (WHERE status IN ('On Progress', 'Proses')), 0) AS total_on_progress,
                    COALESCE(COUNT(*) FILTER (WHERE status = 'Overdue'), 0) AS total_overdue
                FROM action_plans
            )
            , details AS (
                SELECT COALESCE(json_agg(
                    json_build_object(
                        'id_rekomendasi', r.id_rekomendasi,
                        'nama_penugasan', d.nama_penugasan_audit,
                        'year', d.tahun,
                        'judul_kondisi', d.kondisi,
                        'tingkat_resiko', d.rating_resiko,
                        'rekomendasi', r.rekomendasi,
                        'nama_auditor', d.update_person,
                        'cp_text', r.correction_plan,
                        'cp_depart', r.departement_cp,
                        'cp_unit', r.unit_cp,
                        'cp_pic', pic_cp.nama_pic, -- Ambil PIC dari tabel unik
                        'cp_due_date', TO_CHAR(r.target_date_cp, 'DD-MM-YYYY'),
                        'cp_status', r.status_cp,
                        'cap_text', r.corrective_action_plan,
                        'cap_depart', r.departement_cap,
                        'cap_unit', r.unit_cap,
                        'cap_pic', pic_cap.nama_pic, -- Ambil PIC dari tabel unik
                        'cap_due_date', TO_CHAR(r.target_date_cap, 'DD-MM-YYYY'),
                        'cap_status', r.status_cap
                    ) ORDER BY GREATEST(r.target_date_cp, r.target_date_cap) ASC NULLS LAST
                ), '[]'::json) AS detail_tindak_lanjut
                FROM filtered_rekomendasi r
                LEFT JOIN sai_form_draft_temuan d ON r.id_draft = d.id_draft
                
                LEFT JOIN unique_units pic_cp ON r.unit_cp = pic_cp.nama_unit
                LEFT JOIN unique_units pic_cap ON r.unit_cap = pic_cap.nama_unit
            )
            SELECT s.*, d.detail_tindak_lanjut FROM summary s, details d;
        """

        query = text(query_string)
        result = db_gw.execute(db, query, params).fetchone()

        # query_master_unit = text(f"""
        #     SELECT nama_unit, nama_dept
        #     FROM sai_par_unit 
        #     {unit_filter_clause} 
        #     ORDER BY nama_unit ASC
        # """)

        query_master_unit = text("""
            SELECT nama_unit, nama_dept
            FROM sai_par_unit
            ORDER BY nama_unit ASC
        """)
        
        master_unit_res = db_gw.execute(db, query_master_unit, unit_params).fetchall()

        reference_units = [
            {"unit": row[0], "departement": row[1]}
            for row in master_unit_res
        ]

        query_master_dept = text("""
            SELECT departement, alias
            FROM sai_par_departement
            ORDER BY departement
        """)

        master_dept_res = db_gw.execute(db, query_master_dept).fetchall()
        reference_dept = [
            {'nama_lengkap': row[0], "alias": row[1]}
            for row in master_dept_res
        ]

        if result:
            dashboard_data = {
                "total_action_plan" : result[0],
                "total_selesai": result[1],
                "total_on_progress": result[2],
                "total_overdue": result[3],
                "detail_tindak_lanjut": result[4],
                "allowed_dept": allowed_dept,
                "reference_units": reference_units,
                "reference_dept": reference_dept
            }
            return http_resp.json_data(dashboard_data)
        else:
            return http_resp.json_data({
                "total_action_plan": 0,
                "total_selesai": 0,
                "total_on_progress": 0,
                "total_overdue": 0,
                "detail_tindak_lanjut": [],
                "allowed_dept": allowed_dept,
                "reference_units": reference_units,
                "references_dept": reference_dept,
            })

    except Exception as e:
        print(f"Error API Summary: {e}")
        traceback.print_exc()
        return http_resp.json_data({"error": "Terjadi kesalahan pada server"})
    finally:
        db_gw.close(db)

