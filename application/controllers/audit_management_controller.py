"""Controller audit management — menerima request dan memanggil audit_management_service."""
from application.http import to_flask_response
from application.services import audit_management_service as svc


def nama_penugasan_audit():
    return to_flask_response(svc.nama_penugasan_audit())

def tambah_nama_penugasan_audit():
    return to_flask_response(svc.tambah_nama_penugasan_audit())

def ensure_dir_exists(directory):
    return to_flask_response(svc.ensure_dir_exists(directory))

def form_edit_nama_penugasan_audit():
    return to_flask_response(svc.form_edit_nama_penugasan_audit())

def form_view_nama_penugasan_audit():
    return to_flask_response(svc.form_view_nama_penugasan_audit())

def hapus_nama_penugasan_audit():
    return to_flask_response(svc.hapus_nama_penugasan_audit())

def hapus_evidence_npa():
    return to_flask_response(svc.hapus_evidence_npa())

def setting_departement():
    return to_flask_response(svc.setting_departement())

def tambah_departement():
    return to_flask_response(svc.tambah_departement())

def update_departement():
    return to_flask_response(svc.update_departement())

def delete_departement():
    return to_flask_response(svc.delete_departement())

def setting_unit():
    return to_flask_response(svc.setting_unit())

def tambah_unit():
    return to_flask_response(svc.tambah_unit())

def update_unit():
    return to_flask_response(svc.update_unit())

def delete_unit():
    return to_flask_response(svc.delete_unit())
