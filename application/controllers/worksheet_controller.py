"""Controller worksheet — menerima request dan memanggil worksheet_service."""
from application.http import to_flask_response
from application.services import worksheet_service as svc


def kertas_kerja():
    return to_flask_response(svc.kertas_kerja())

def form_kertas_kerja():
    return to_flask_response(svc.form_kertas_kerja())

def tambah_kertas_kerja():
    return to_flask_response(svc.tambah_kertas_kerja())

def form_tambah_temuan():
    return to_flask_response(svc.form_tambah_temuan())

def edit_temuan_audit():
    return to_flask_response(svc.edit_temuan_audit())

def form_upload_evidence_temuan():
    return to_flask_response(svc.form_upload_evidence_temuan())

def delete_evidence():
    return to_flask_response(svc.delete_evidence())

def delete_temuan():
    return to_flask_response(svc.delete_temuan())

def simpan_worksheet():
    return to_flask_response(svc.simpan_worksheet())

def submit_worksheet():
    return to_flask_response(svc.submit_worksheet())

def form_view_kertas_kerja():
    return to_flask_response(svc.form_view_kertas_kerja())

def kertas_kerja_ketua():
    return to_flask_response(svc.kertas_kerja_ketua())

def form_review_kertas_kerja():
    return to_flask_response(svc.form_review_kertas_kerja())

def add_comment_temuan():
    return to_flask_response(svc.add_comment_temuan())

def assign_worksheet():
    return to_flask_response(svc.assign_worksheet())

def approve_worksheet():
    return to_flask_response(svc.approve_worksheet())

def form_view_kertas_kerja_ketua():
    return to_flask_response(svc.form_view_kertas_kerja_ketua())

def download_kertas_kerja():
    return to_flask_response(svc.download_kertas_kerja())
