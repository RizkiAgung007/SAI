"""Controller recommendation — menerima request dan memanggil recommendation_service."""
from application.http import to_flask_response
from application.services import recommendation_service as svc


def tambah_rekomendasi():
    return to_flask_response(svc.tambah_rekomendasi())

def edit_rekomendasi():
    return to_flask_response(svc.edit_rekomendasi())

def delete_rekomendasi():
    return to_flask_response(svc.delete_rekomendasi())

def update_rekomendasi():
    return to_flask_response(svc.update_rekomendasi())

def delete_evidence_rekomendasi():
    return to_flask_response(svc.delete_evidence_rekomendasi())

def submit_rekomendasi():
    return to_flask_response(svc.submit_rekomendasi())

def form_view_rekomendasi():
    return to_flask_response(svc.form_view_rekomendasi())

def form_review_rekomendasi_ketua():
    return to_flask_response(svc.form_review_rekomendasi_ketua())

def assign_rekomendasi_ketua():
    return to_flask_response(svc.assign_rekomendasi_ketua())

def approved_rekomendasi_ketua():
    return to_flask_response(svc.approved_rekomendasi_ketua())

def form_review_rekomendasi_vp():
    return to_flask_response(svc.form_review_rekomendasi_vp())

def update_rekomendasi_vp():
    return to_flask_response(svc.update_rekomendasi_vp())

def delete_rekomendasi_vp():
    return to_flask_response(svc.delete_rekomendasi_vp())

def assign_rekomendasi_vp():
    return to_flask_response(svc.assign_rekomendasi_vp())

def approved_rekomendasi_vp():
    return to_flask_response(svc.approved_rekomendasi_vp())
