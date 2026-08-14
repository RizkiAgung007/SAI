"""Controller finding — menerima request dan memanggil finding_service."""
from application.http import to_flask_response
from application.services import finding_service as svc


def draft_temuan():
    return to_flask_response(svc.draft_temuan())

def form_draft_temuan():
    return to_flask_response(svc.form_draft_temuan())

def tambah_draft_temuan():
    return to_flask_response(svc.tambah_draft_temuan())

def delete_evidence_draft():
    return to_flask_response(svc.delete_evidence_draft())

def submit_draft():
    return to_flask_response(svc.submit_draft())
