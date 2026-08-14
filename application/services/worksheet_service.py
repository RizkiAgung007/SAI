"""Service worksheet — logika bisnis kertas kerja."""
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

def kertas_kerja():
    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    user_info = session['user']
    user_name = user_info.get('name')
    user_email = user_info.get('email')
    user_role = user_info.get('role')

    db = open_sai_session()
    
    try:
        # Query worksheet berdasarkan role
        if 'admin' in user_role or 'Anggota' in user_role:
            worksheets = orm.list_worksheets_by_person(db, user_name)
        else:
            worksheets = orm.list_worksheets_submitted(db)

        # Extract years
        years = []
        for worksheet in worksheets:
            if worksheet[2]:  # tahun ada di index 2
                years.append(worksheet[2])
        years = list(set(years))
        years.sort(reverse=True)

        ketua = orm.list_ketua_tim(db)
        
        print(f"DEBUG: Querying NPA for user: {user_name}")
        
        npa = orm.list_npa_for_auditor(db, user_name)
        
        print(f"DEBUG: Found {len(npa)} NPA records for pattern '%{user_name}%'")
        
        # Jika tidak ada hasil, coba query yang lebih luas
        if len(npa) == 0:
            print("DEBUG: No NPA found with LIKE pattern, trying all records...")
            all_npa = orm.list_all_npa(db)
            print(f"DEBUG: Total NPA records in database: {len(all_npa)}")
            
            # Print beberapa record untuk debugging
            for i, record in enumerate(all_npa[:5]):  # Print 5 record pertama
                print(f"DEBUG: NPA {i+1}: ID={record[0]}, Name={record[1]}, Auditor='{record[2]}', Year={record[3]}")
            
            # Untuk sementara, gunakan semua data NPA (untuk testing)
            npa = all_npa
        
        # Print NPA yang akan dikirim ke template
        print(f"DEBUG: Sending {len(npa)} NPA records to template")
        for i, n in enumerate(npa[:3]):  # Print 3 record pertama
            print(f"DEBUG: NPA {i+1} to template: {n[0]}, {n[1]}, {n[2]}, {n[3]}")

        if request.method == 'POST':
            tahun = request.form.get('tahun')
            nama_penugasan = request.form.get('nama_penugasan')

            if tahun and not nama_penugasan:
                kkas = db_gw.scalars(db, 
                    select(WorksheetKertasKerja).where(
                        WorksheetKertasKerja.update_person == user_name,
                        WorksheetKertasKerja.tahun == tahun,
                    )
                ).all()
            elif tahun and nama_penugasan:
                kkas = db_gw.scalars(db, 
                    select(WorksheetKertasKerja).where(
                        WorksheetKertasKerja.update_person == user_name,
                        WorksheetKertasKerja.tahun == tahun,
                        WorksheetKertasKerja.nama_penugasan_audit == nama_penugasan,
                    )
                ).all()
            else:
                kkas = []
                return http_resp.template('/menu_sai/kertas_kerja.html', 
                                    role=user_role, years=years, ketua=ketua, 
                                    npa=npa, kkas=kkas, user_email=user_email, 
                                    user_name=user_name)
            
            print(f"DEBUG: POST request - sending {len(npa)} NPA records")
            return http_resp.template('/menu_sai/kertas_kerja.html', 
                                role=user_role, years=years, ketua=ketua, 
                                npa=npa, kkas=kkas, user_email=user_email, 
                                user_name=user_name)
        else:
            kkas = None
            print(f"DEBUG: GET request - sending {len(npa)} NPA records")
            return http_resp.template('/menu_sai/kertas_kerja.html', 
                                role=user_role, years=years, ketua=ketua, 
                                npa=npa, kkas=kkas, user_email=user_email, 
                                user_name=user_name)

    except Exception as e:
        print(f"ERROR in kertas_kerja route: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Pastikan tetap mengirim npa kosong daripada error
        return http_resp.template('/menu_sai/kertas_kerja.html', 
                            role=user_role, years=[], ketua=[], 
                            npa=[], kkas=None, user_email=user_email, 
                            user_name=user_name, error=str(e))
    finally:
        db_gw.close(db)

def form_kertas_kerja():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    try:
        if request.form == 'POST':
            return http_resp.redirect_url('/form_kertas_kerja')
        else :
            id = request.args.get('id_worksheet')
            if not id:
                return http_resp.redirect_to('sai_routes.kertas_kerja')
            ws = orm.get_worksheet(db, id)
            worksheet = [ws] if ws else []
            if not worksheet:
                return http_resp.redirect_to('sai_routes.kertas_kerja')
            temuan = orm.list_temuan_by_worksheet(db, id)
            evidence = db_gw.scalars(db, select(SaiParEvidenceTemuan)).all()
            ketua = orm.list_ketua_tim_like(db)
            npa = orm.list_npa_for_auditor(db, user_name)
            evidence_kk = orm.list_evidence_kk(db, id)

            return http_resp.template('/menu_sai/form_kertas_kerja.html', evidence = evidence, evidence_kk = evidence_kk, worksheet = worksheet, temuan = temuan, user_name = user_name, user_email = user_email, role = user_role, ketua = ketua, npa = npa)
        
    except Exception as e:
        print(f"ERROR in form_kertas_kerja route: {str(e)}")
        return http_resp.raw("Terjadi kesalahan", status=500)
    finally:
        db_gw.close(db)

def tambah_kertas_kerja():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    # Get Data
    nama_penugasan = (request.form.get('get_nama_penugasan') or '').strip()
    tahun = request.form.get('tahun')
    update_person = user_name
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    start_periode = request.form.get('start_periode')
    end_periode = request.form.get('end_periode')
    start_pelaksanaan = request.form.get('start_pelaksanaan')
    end_pelaksanaan = request.form.get('end_pelaksanaan')
    ketua_tim = request.form.get('ketua_tim')
    status = 'On Progress'

    if not nama_penugasan or not request.form.get('nama_penugasan_form'):
        return http_resp.redirect_to('sai_routes.kertas_kerja')

    db = open_sai_session()

    try:
        # Coba insert worksheet dengan sequence normal
        ws = WorksheetKertasKerja(
            nama_penugasan_audit=nama_penugasan,
            tahun=tahun,
            update_person=update_person,
            created_at=created_at,
            start_periode=start_periode,
            end_periode=end_periode,
            start_pelaksanaan=start_pelaksanaan,
            end_pelaksanaan=end_pelaksanaan,
            ketua_tim=ketua_tim,
            status=status,
        )
        db_gw.add(db, ws)
        db_gw.flush(db)
        result = ws
        worksheet_id = result.id
        
        print(f"Worksheet inserted successfully with ID: {worksheet_id}")

    except Exception as worksheet_error:
        print(f"Error inserting worksheet: {worksheet_error}")
        db_gw.rollback(db)
        
        # Coba dengan manual ID generation
        try:
            new_id = (db_gw.scalar(db, select(func.coalesce(func.max(WorksheetKertasKerja.id), 0))) or 0) + 1
            
            ws = WorksheetKertasKerja(
                id=new_id,
                nama_penugasan_audit=nama_penugasan,
                tahun=tahun,
                update_person=update_person,
                created_at=created_at,
                start_periode=start_periode,
                end_periode=end_periode,
                start_pelaksanaan=start_pelaksanaan,
                end_pelaksanaan=end_pelaksanaan,
                ketua_tim=ketua_tim,
                status=status,
            )
            db_gw.add(db, ws)
            db_gw.flush(db)
            result = ws
            worksheet_id = result.id
            print(f"Worksheet inserted with manual ID: {worksheet_id}")
            
        except Exception as manual_error:
            print(f"Manual insert also failed: {manual_error}")
            db_gw.rollback(db)
            db_gw.close(db)
            return http_resp.json_data({
                'error': 'Gagal menyimpan data worksheet',
                'message': 'Baik sequence maupun manual ID generation gagal.',
                'sequence_error': str(worksheet_error),
                'manual_error': str(manual_error)
            }, status=500)

    # Handle evidence dengan error handling yang lebih baik
    evidence = request.form.getlist('evidence')
    evidence_success = 0
    evidence_failed = 0
    
    print(f"Processing {len(evidence)} evidence files")
    
    for file in evidence:
        if file and file.strip() != '':
            try:
                db_gw.add(db, SaiParEvidenceKk(evidence=file, id_worksheet=worksheet_id))
                db_gw.flush(db)
                evidence_success += 1
                print(f"Evidence inserted: {file}")
                
            except Exception as evd_error:
                print(f"Evidence sequence error for {file}: {evd_error}")
                
                try:
                    max_evidence_id = (db_gw.scalar(db, select(func.coalesce(func.max(SaiParEvidenceKk.id_evidence), 0))) or 0) + 1
                    db_gw.add(db, SaiParEvidenceKk(
                        id_evidence=max_evidence_id,
                        evidence=file,
                        id_worksheet=worksheet_id,
                    ))
                    db_gw.flush(db)
                    evidence_success += 1
                    print(f"Evidence inserted with manual ID {max_evidence_id}: {file}")
                    
                except Exception as manual_evd_error:
                    print(f"Manual evidence insert failed for {file}: {manual_evd_error}")
                    evidence_failed += 1

    print(f"Evidence processing complete: {evidence_success} success, {evidence_failed} failed")

    try:
        db_gw.commit(db)
        print("All changes committed successfully")
    except Exception as commit_error:
        print(f"Commit failed: {commit_error}")
        db_gw.rollback(db)
        db_gw.close(db)
        return http_resp.json_data({
            'error': 'Gagal menyimpan data',
            'message': str(commit_error)
        }, status=500)

    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.form_kertas_kerja', id_worksheet=worksheet_id)
def form_tambah_temuan():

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
            # Ambil data dari form
            audit_objektif      = request.form.get('audit_objektif')
            audit_prosedur      = request.form.get('audit_prosedur')
            # departement         = request.form.get('departement')
            # unit                = request.form.get('unit')
            rating_audit        = request.form.get('rating_audit')
            hasil_pemeriksaan   = request.form.get('hasil_pemeriksaan')
            kodifikasi_temuan   = request.form.get('kodifikasi_temuan')
            id_worksheet        = request.form.get('id_worksheet')
            nama_penugasan      = request.form.get('nama_penugasan')
            tahun               = request.form.get('tahun')
            evidence            = request.form.get('evidence', '')  # Default empty string
            comment             = request.form.get('comment', '')   # Default empty string
            created_at          = datetime.now()
            # Menambil unit sebgai list
            list_composit_unit  = request.form.getlist('unit')

            if not list_composit_unit:
                print("Error: Tidak ada unit yang dipilih.")
                return http_resp.redirect_to('sai_routes.form_tambah_temuan', id_worksheet=id_worksheet)
            # Generate id_temuan secara manual
            current_max_id = orm.next_temuan_id(db) - 1

            count_inserted = 0

            for composit_val in list_composit_unit:
                current_max_id += 1

                parts = composit_val.split('|')

                dept_form = parts[0] if len(parts) > 0 else ""
                unit_form = parts[1] if len(parts) > 1 else ""

                db_gw.add(db, SaiParTemuanAudit(
                    id_temuan=current_max_id,
                    audit_objektif=audit_objektif,
                    audit_prosedur=audit_prosedur,
                    departement=dept_form,
                    unit=unit_form,
                    rating_audit=rating_audit,
                    hasil_pemeriksaan=hasil_pemeriksaan,
                    kodifikasi_temuan=kodifikasi_temuan,
                    id_worksheet=id_worksheet,
                    nama_penugasan=nama_penugasan,
                    tahun=tahun,
                    evidence=evidence,
                    comment=comment,
                    created_at=created_at,
                ))
                count_inserted += 1
            
            db_gw.commit(db)
            
            print(f'Berhasil menambahkan {count_inserted} temuan audit.')
            
        except Exception as e:
            db_gw.rollback(db)
            print(f"Error inserting temuan: {e}")
            return http_resp.redirect_to('sai_routes.form_tambah_temuan', id_worksheet=id_worksheet)
        finally:
            db_gw.close(db)

        return http_resp.redirect_to('sai_routes.form_kertas_kerja', id_worksheet=id_worksheet)
    else:
        try:
            id_worksheet = request.args.get('id_worksheet')
            if not id_worksheet:
                return http_resp.redirect_to('sai_routes.dashboard')
            # ============================================================
            #  PENAMBAHAN FILTERING INACTIVE DEPARTEMENT & UNIT
            # ============================================================

            ws = orm.get_worksheet(db, id_worksheet)
            worksheet = [ws] if ws else []
            
            if not worksheet:
                return http_resp.redirect_to('sai_routes.dashboard')
            departement = orm.list_departement(db, exclude_ids=INACTIVE_DEPARTEMENT_IDS)
            
            return http_resp.template('/menu_sai/form_tambah_temuan.html', 
                                worksheet=worksheet, 
                                user_name=user_name, 
                                user_email=user_email, 
                                role=user_role, 
                                departement=departement)

        
        except Exception as e:
            print(f"Error loading form: {e}")
            return http_resp.redirect_to('sai_routes.dashboard')
        finally:
            db_gw.close(db)

def edit_temuan_audit():
    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    if request.method == 'POST':
        id_temuan = request.form.get('id_temuan')
        id_worksheet = request.form.get('id_worksheet')
        origin = request.form.get('origin')
        audit_objektif = request.form.get('audit_objektif')
        audit_prosedur = request.form.get('audit_prosedur')
        departement = request.form.get('departement')
        unit = request.form.get('unit')
        rating_audit = request.form.get('rating_audit')
        hasil_pemeriksaan = request.form.get('hasil_pemeriksaan')
        kodifikasi_temuan = request.form.get('kodifikasi_temuan')

        try:
            # Validasi id_worksheet sebelum redirect
            if not id_worksheet or id_worksheet.strip() == '':
                print("Warning: id_worksheet kosong atau tidak valid")
                # Ambil id_worksheet dari database berdasarkan id_temuan
                temuan_row = orm.get_temuan(db, id_temuan)
                if temuan_row:
                    id_worksheet = temuan_row.id_worksheet
                else:
                    # Jika masih tidak ditemukan, redirect ke halaman lain
                    db_gw.close(db)
                    return http_resp.redirect_to('sai_routes.dashboard')
            temuan_obj = orm.get_temuan(db, id_temuan)
            if temuan_obj:
                temuan_obj.audit_objektif = audit_objektif
                temuan_obj.audit_prosedur = audit_prosedur
                temuan_obj.departement = departement
                temuan_obj.unit = unit
                temuan_obj.rating_audit = rating_audit
                temuan_obj.hasil_pemeriksaan = hasil_pemeriksaan
                temuan_obj.kodifikasi_temuan = kodifikasi_temuan
            db_gw.commit(db)

            # LOGIKA REDIRECT YANG BARU
            if origin == 'review':
                # Jika berasal dari review ketua, balik ke halaman ketua
                return http_resp.redirect_to('sai_routes.form_review_kertas_kerja', id_worksheet=id_worksheet)
            else:
                # Jika tidak, balik ke halaman anggota biasa
                return http_resp.redirect_to('sai_routes.form_kertas_kerja', id_worksheet=id_worksheet)
            # Pastikan id_worksheet valid sebelum redirect
            # if id_worksheet and str(id_worksheet).strip() != '':
            #     return http_resp.redirect_to('sai_routes.form_kertas_kerja', id_worksheet=id_worksheet)
            # else:
            #     return http_resp.redirect_to('sai_routes.dashboard')
        except Exception as e:
            db_gw.rollback(db)
            print(f"Error updating temuan: {e}")
            return http_resp.template('error.html', error="Gagal mengupdate temuan audit")
        finally:
            db_gw.close(db)
    
    else:
        id_temuan = request.args.get('id_temuan')
        origin = request.args.get('origin')
        
        # Validasi input
        if not id_temuan:
            return http_resp.template('error.html', error="ID Temuan tidak ditemukan")
        
        try:
            temuan_obj = orm.get_temuan(db, id_temuan)
            temuan_audit = [temuan_obj] if temuan_obj else []

            # Cek apakah data ditemukan
            if not temuan_audit:
                return http_resp.template('error.html', error="Data temuan audit tidak ditemukan")
            
            # Debug: Print struktur data dan jumlah kolom
            print(f"Jumlah kolom temuan_audit: {len(temuan_audit[0])}")
            print(f"Data temuan_audit[0]: {temuan_audit[0]}")

            id_worksheet = temuan_obj.id_worksheet if temuan_obj else None
            
            departement = orm.list_departement(db, exclude_ids=INACTIVE_DEPARTEMENT_IDS)
            
            unit = []

            # Departement pada schema lokal ada di index 9
            if len(temuan_audit[0]) > 9:
                nama_dept = temuan_audit[0][9]
                unit = orm.list_unit(db, exclude_ids=INACTIVE_UNIT_IDS, nama_dept=nama_dept)
            else:
                # Jika tidak ada kolom ke-12, berikan unit kosong atau ambil semua unit
                print("Warning: Kolom departement tidak ditemukan pada indeks 9")
                unit = []
            
            return http_resp.template(
                '/menu_sai/form_edit_temuan.html',
                temuan_audit=temuan_audit,
                user_name=user_name,
                user_email=user_email,
                role=user_role,
                departement=departement,
                unit=unit,
                id_worksheet=id_worksheet,
                origin=origin
            )
            
        except Exception as e:
            print(f"Error in edit_temuan_audit: {e}")
            return http_resp.template('error.html', error="Terjadi kesalahan saat memuat data")
        finally:
            db_gw.close(db)

def form_upload_evidence_temuan():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    if request.method == 'POST':
        
        id_temuan    = request.form.get('id_temuan')
        id_worksheet = request.form.get('id_worksheet')
        evidence     = request.files.get('evidence')
        filetime     = str(datetime.now().strftime('%Y%m%d%H%M%S'))

        from application.evidence_required import require_upload, reject_evidence

        bad = require_upload([evidence] if evidence is not None else [], 'Gagal! File Evidence wajib diisi.')
        if bad:
            db_gw.close(db)
            return bad

        filename = secure_filename(filetime + '-' + evidence.filename)
        filepath = os.path.join(Config.UPLOAD_FOLDER_SAI, filename)
        evidence.save(filepath)

        db_gw.add(db, SaiParEvidenceTemuan(evidence=filename, id_temuan=id_temuan))
        db_gw.commit(db)
        db_gw.close(db)

        return http_resp.redirect_to('sai_routes.form_kertas_kerja', id_worksheet = id_worksheet)
    else :

        id_temuan       = request.args.get('id_temuan')
        temuan_obj = orm.get_temuan(db, id_temuan)
        temuan_audit = [temuan_obj] if temuan_obj else []

        return http_resp.template('/menu_sai/form_upload_temuan.html', temuan_audit = temuan_audit, user_name = user_name, user_email = user_email, role = user_role)

def delete_evidence():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_evidence     = request.args.get('id_evidence')
    id_worksheet    = request.args.get('id_worksheet')

    ev = db_gw.get(db, SaiParEvidenceTemuan, int(id_evidence)) if id_evidence else None
    if ev:
        db_gw.delete(db, ev)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.form_kertas_kerja', id_worksheet = id_worksheet)
def delete_temuan():
    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    user_info = session['user']
    user_role = user_info.get('role') # Ambil role dari session

    db = open_sai_session()
    
    id_worksheet = request.args.get('id_worksheet')
    id_temuan   = request.args.get('id_temuan')
    # Ambil parameter asal halaman (opsional, untuk lebih akurat)
    origin = request.args.get('origin') 

    for ev in orm.list_evidence_temuan(db, id_temuan):
        db_gw.delete(db, ev)
    temuan_obj = orm.get_temuan(db, id_temuan)
    if temuan_obj:
        db_gw.delete(db, temuan_obj)
    db_gw.commit(db)
    db_gw.close(db)

    # Jika user adalah ketua atau berasal dari halaman review
    if user_role == 'Ketua Tim' or origin == 'review':
        return http_resp.redirect_to('sai_routes.form_review_kertas_kerja', id_worksheet=id_worksheet)
    # Default balik ke form anggota
    return http_resp.redirect_to('sai_routes.form_kertas_kerja', id_worksheet=id_worksheet)
def simpan_worksheet():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_worksheet        = request.form.get('id_worksheet')
    nama_penugasan      = request.form.get('nama_penugasan')
    ketua_tim           = request.form.get('ketua_tim')
    start_periode       = request.form.get('start_periode')
    end_periode         = request.form.get('end_periode')
    start_pelaksanaan   = request.form.get('start_pelaksanaan')
    end_pelaksanaan     = request.form.get('end_pelaksanaan')

    ws = orm.get_worksheet(db, id_worksheet)
    if ws:
        ws.nama_penugasan_audit = nama_penugasan
        ws.ketua_tim = ketua_tim
        ws.start_periode = start_periode
        ws.end_periode = end_periode
        ws.start_pelaksanaan = start_pelaksanaan
        ws.end_pelaksanaan = end_pelaksanaan
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.form_kertas_kerja', id_worksheet = id_worksheet)
def submit_worksheet():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_worksheet        = request.args.get('id_worksheet')
    # submit_worksheet    = text(f"update worksheet_kertas_kerja_1 set status = 'Submitted' where id = '{id_worksheet}'")

    # Tentukan status
    # if user_email in AUTO_APPROVAL_EMAIL:
    #     status = "Approved"
    if APPROVAL_MODE == "ON":
        status = "Submitted"
    else:
        status = "Approved"


    print("DEBUG - APPROVAL_MODE:", APPROVAL_MODE)
    # print("DEBUG - AUTO_APPROVAL_EMAIL:", AUTO_APPROVAL_EMAIL)
    print("DEBUG - id_worksheet:", id_worksheet)
    print("DEBUG - status to set:", status)


    submit_worksheet = text("""update worksheet_kertas_kerja_1 set status = :status where id = :wid""")

    # db_gw.execute(db, submit_worksheet)
    db_gw.execute(db, submit_worksheet, {"status": status, "wid": id_worksheet})
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_to('sai_routes.form_view_kertas_kerja', id_worksheet = id_worksheet)
def form_view_kertas_kerja():

    db = open_sai_session()

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    id = request.args.get('id_worksheet')
    
    ws = orm.get_worksheet(db, id)
    worksheet = [ws] if ws else []
    temuan = orm.list_temuan_by_worksheet(db, id)
    evidence = db_gw.scalars(db, select(SaiParEvidenceTemuan)).all()
    ketua = orm.list_ketua_tim(db)
    npa = orm.list_npa_for_auditor(db, user_name)
    evidence_kk = orm.list_evidence_kk(db, id)

    return http_resp.template('/menu_sai/form_view_kertas_kerja.html', worksheet = worksheet, evidence_kk = evidence_kk, temuan = temuan, evidence = evidence, ketua = ketua, npa = npa, user_name = user_name, user_email = user_email, role = user_role)

def kertas_kerja_ketua():
    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')
    else:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    worksheets = db_gw.scalars(db, 
        select(WorksheetKertasKerja).order_by(WorksheetKertasKerja.tahun.desc())
    ).all()

    years = []
    for worksheet in worksheets:
        years.append(worksheet[2])
    years = list(set(years))
    years.sort(reverse=True)

    ketua = orm.list_ketua_tim_like(db)
    npa = orm.list_npa_for_auditor(db, user_name)

    if request.method == 'POST':
        tahun = request.form.get('tahun', '').strip()
        nama_penugasan = request.form.get('nama_penugasan', '').strip()
        auditor = request.form.get('auditor', '').strip()

        stmt = select(WorksheetKertasKerja).where(WorksheetKertasKerja.ketua_tim == user_name)
        if tahun:
            stmt = stmt.where(WorksheetKertasKerja.tahun == tahun)
        if nama_penugasan:
            stmt = stmt.where(WorksheetKertasKerja.nama_penugasan_audit == nama_penugasan)
        if auditor:
            stmt = stmt.where(WorksheetKertasKerja.update_person == auditor)

        kkas = db_gw.scalars(db, stmt).all()
        
        db_gw.close(db)
        
        return http_resp.template('/menu_sai/kertas_kerja_ketua.html', 
                            years=years, 
                            ketua=ketua, 
                            npa=npa, 
                            kkas=kkas, 
                            user_name=user_name, 
                            user_email=user_email, 
                            role=user_role)
    else:
        kkas = None
        db_gw.close(db)
        return http_resp.template('/menu_sai/kertas_kerja_ketua.html', 
                            years=years, 
                            ketua=ketua, 
                            npa=npa, 
                            kkas=kkas, 
                            user_name=user_name, 
                            user_email=user_email, 
                            role=user_role)

def form_review_kertas_kerja():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()
    
    id = request.args.get('id_worksheet')
    
    ws = orm.get_worksheet(db, id)
    worksheet = [ws] if ws else []
    temuan = orm.list_temuan_by_worksheet(db, id)
    evidence = db_gw.scalars(db, select(SaiParEvidenceTemuan)).all()
    ketua = orm.list_ketua_tim(db)
    npa = orm.list_npa_for_auditor(db, user_name)
    evidence_kk = orm.list_evidence_kk(db, id)


    return http_resp.template('/menu_sai/form_review_kertas_kerja.html', worksheet = worksheet, evidence_kk = evidence_kk, temuan = temuan, evidence = evidence, ketua = ketua, npa = npa, user_name = user_name, user_email = user_email, role = user_role)

def add_comment_temuan():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    if request.method == 'POST':

        id_temuan       = request.form.get('id_temuan')
        id_worksheet    = request.form.get('id_worksheet')
        comment         = request.form.get('comment')

        update_comment  = text(f"update sai_par_temuan_audit_1 set comment = '{comment}' where id_temuan = '{id_temuan}'")
        
        db_gw.execute(db, update_comment)
        db_gw.commit(db)
        db_gw.close(db)
        
        return http_resp.redirect_to('sai_routes.form_review_kertas_kerja', id_worksheet = id_worksheet)
    else :

        id_temuan       = request.args.get('id_temuan')

        temuan_obj = orm.get_temuan(db, id_temuan)
        temuan_audit = [temuan_obj] if temuan_obj else []
        evidence = orm.list_evidence_temuan(db, id_temuan)

        return http_resp.template('/menu_sai/form_add_comment.html', temuan_audit = temuan_audit, evidence = evidence, user_name = user_name, user_email = user_email, role = user_role)

def assign_worksheet():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_worksheet        = request.args.get('id_worksheet')
    assign_worksheet    = text(f"update worksheet_kertas_kerja_1 set status = 'Rejected' where id = '{id_worksheet}'")
    
    db_gw.execute(db, assign_worksheet)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_url('/kertas_kerja_ketua')
def approve_worksheet():

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    db = open_sai_session()

    id_worksheet        = request.args.get('id_worksheet')
    approve_worksheet   = text(f"update worksheet_kertas_kerja_1 set status = 'Approved'  where id = '{id_worksheet}'")
    clean_comment       = text(f"update sai_par_temuan_audit_1 set comment = '' where id_worksheet = '{id_worksheet}'")
    db_gw.execute(db, approve_worksheet)
    db_gw.execute(db, clean_comment)
    db_gw.commit(db)
    db_gw.close(db)

    return http_resp.redirect_url('/kertas_kerja_ketua')
def form_view_kertas_kerja_ketua():

    db = open_sai_session()

    if 'user' in session:
        user_info = session['user']
        user_name = user_info.get('name')
        user_email = user_info.get('email')
        user_role = user_info.get('role')

    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')
    id = request.args.get('id_worksheet')
    
    ws = orm.get_worksheet(db, id)
    worksheet = [ws] if ws else []
    temuan = orm.list_temuan_by_worksheet(db, id)
    evidence = db_gw.scalars(db, select(SaiParEvidenceTemuan)).all()
    ketua = orm.list_ketua_tim(db)
    npa = orm.list_npa_for_auditor(db, user_name)
    evidence_kk = orm.list_evidence_kk(db, id)

    return http_resp.template('/menu_sai/form_view_kertas_kerja_ketua.html', worksheet = worksheet, evidence_kk = evidence_kk, temuan = temuan, evidence = evidence, ketua = ketua, npa = npa, user_name = user_name, user_email = user_email, role = user_role)

def download_kertas_kerja():

    db = open_sai_session()

    role = 'admin'
    user_name = 'arstresta'

    
    id = request.args.get('id_worksheet')
    
    ws = orm.get_worksheet(db, id)
    worksheet = [ws] if ws else []
    temuan = orm.list_temuan_by_worksheet(db, id)
    evidence = db_gw.scalars(db, select(SaiParEvidenceTemuan)).all()
    ketua = orm.list_ketua_tim(db)
    npa = orm.list_npa_for_auditor(db, user_name)

    return http_resp.template('/menu_sai/download_kertas_kerja.html', worksheet = worksheet, temuan = temuan, evidence = evidence, role = role, ketua = ketua, npa = npa)

