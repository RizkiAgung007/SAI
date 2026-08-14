"""Controller ajax — menerima request dan memanggil ajax_service."""
from application.http import to_flask_response
from application.services import ajax_service as svc


def get_data_npa():
    return to_flask_response(svc.get_data_npa())

def get_nama_penugasan_audit():
    return to_flask_response(svc.get_nama_penugasan_audit())

def get_nama_penugasan():
    return to_flask_response(svc.get_nama_penugasan())

def get_unit():
    return to_flask_response(svc.get_unit())

def get_nama_anggota():
    return to_flask_response(svc.get_nama_anggota())

def get_penugasan():
    return to_flask_response(svc.get_penugasan())

def get_judul_kondisi():
    return to_flask_response(svc.get_judul_kondisi())

def get_auditor():
    return to_flask_response(svc.get_auditor())
