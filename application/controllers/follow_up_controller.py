"""Controller follow-up — menerima request dan memanggil follow_up_service."""
from application.http import to_flask_response
from application.services import follow_up_service as svc


def draft_temuan_auditee():
    return to_flask_response(svc.draft_temuan_auditee())

def form_tanggapan_auditee():
    return to_flask_response(svc.form_tanggapan_auditee())

def delete_evidence_cp():
    return to_flask_response(svc.delete_evidence_cp())

def delete_evidence_cap():
    return to_flask_response(svc.delete_evidence_cap())

def submit_auditee():
    return to_flask_response(svc.submit_auditee())

def form_review_auditee():
    return to_flask_response(svc.form_review_auditee())

def rejected_ketua_auditee():
    return to_flask_response(svc.rejected_ketua_auditee())

def approved_ketua_auditee():
    return to_flask_response(svc.approved_ketua_auditee())

def rejected_vp_auditee():
    return to_flask_response(svc.rejected_vp_auditee())

def approved_vp_auditee():
    return to_flask_response(svc.approved_vp_auditee())

def form_view_tanggapan():
    return to_flask_response(svc.form_view_tanggapan())

def draft_tindak_lanjut():
    return to_flask_response(svc.draft_tindak_lanjut())

def form_tindak_lanjut_auditee():
    return to_flask_response(svc.form_tindak_lanjut_auditee())

def delete_evidence_cp_close():
    return to_flask_response(svc.delete_evidence_cp_close())

def delete_evidence_cap_close():
    return to_flask_response(svc.delete_evidence_cap_close())

def submit_tindak_lanjut():
    return to_flask_response(svc.submit_tindak_lanjut())

def form_review_tindak_lanjut():
    return to_flask_response(svc.form_review_tindak_lanjut())

def reject_auditor_tindak_lanjut():
    return to_flask_response(svc.reject_auditor_tindak_lanjut())

def approve_auditor_tindak_lanjut():
    return to_flask_response(svc.approve_auditor_tindak_lanjut())

def rejected_ketua_tindak_lanjut():
    return to_flask_response(svc.rejected_ketua_tindak_lanjut())

def approved_ketua_tindak_lanjut():
    return to_flask_response(svc.approved_ketua_tindak_lanjut())

def rejected_vp_tindak_lanjut():
    return to_flask_response(svc.rejected_vp_tindak_lanjut())

def approved_vp_tindak_lanjut():
    return to_flask_response(svc.approved_vp_tindak_lanjut())

def assign_tindak_lanjut():
    return to_flask_response(svc.assign_tindak_lanjut())

def approve_tindak_lanjut():
    return to_flask_response(svc.approve_tindak_lanjut())

def update_status_tindak_lanjut():
    return to_flask_response(svc.update_status_tindak_lanjut())

def dashboard_tindak_lanjut():
    return to_flask_response(svc.dashboard_tindak_lanjut())

def auto_update_status_db():
    return to_flask_response(svc.auto_update_status_db())

def api_summary_tindak_lanjut():
    return to_flask_response(svc.api_summary_tindak_lanjut())
