"""Blueprint route SAI — menghubungkan URL ke controller."""
from flask import Blueprint

from application.middleware.auth_middleware import enforce_route_access
from application.rbac.decorators import role_required
from application.controllers import (
    worksheet_controller as wc,
    finding_controller as fc,
    recommendation_controller as rc,
    follow_up_controller as fuc,
    audit_management_controller as amc,
    ajax_controller as ac,
)

sai_routes = Blueprint('sai_routes', __name__)
sai_routes.before_request(enforce_route_access)

@sai_routes.route('/kertas_kerja', methods=['GET', 'POST'])
def kertas_kerja():
    return wc.kertas_kerja()

@sai_routes.route('/form_kertas_kerja', methods=['GET', 'POST'])
def form_kertas_kerja():
    return wc.form_kertas_kerja()

@sai_routes.route('/tambah_kertas_kerja', methods=['POST'])
def tambah_kertas_kerja():
    return wc.tambah_kertas_kerja()

@sai_routes.route('/form_tambah_temuan', methods=['GET', 'POST'])
def form_tambah_temuan():
    return wc.form_tambah_temuan()

@sai_routes.route('/edit_temuan_audit', methods=['GET','POST'])
def edit_temuan_audit():
    return wc.edit_temuan_audit()

@sai_routes.route('/form_upload_evidence_temuan', methods=['GET', 'POST'])
def form_upload_evidence_temuan():
    return wc.form_upload_evidence_temuan()

@sai_routes.route('/delete_evidence', methods=['GET'])
def delete_evidence():
    return wc.delete_evidence()

@sai_routes.route('/delete_temuan', methods=['GET'])
def delete_temuan():
    return wc.delete_temuan()

@sai_routes.route('/simpan_worksheet', methods=['POST'])
def simpan_worksheet():
    return wc.simpan_worksheet()

@sai_routes.route('/submit_worksheet', methods=['GET'])
def submit_worksheet():
    return wc.submit_worksheet()

@sai_routes.route('/form_view_kertas_kerja', methods=['GET'])
def form_view_kertas_kerja():
    return wc.form_view_kertas_kerja()

@sai_routes.route('/kertas_kerja_ketua', methods=['GET', 'POST'])
def kertas_kerja_ketua():
    return wc.kertas_kerja_ketua()

@sai_routes.route('/form_review_kertas_kerja', methods=['GET'])
def form_review_kertas_kerja():
    return wc.form_review_kertas_kerja()

@sai_routes.route('/add_comment_temuan', methods=['GET', 'POST'])
def add_comment_temuan():
    return wc.add_comment_temuan()

@sai_routes.route('/assign_worksheet', methods=['GET'])
def assign_worksheet():
    return wc.assign_worksheet()

@sai_routes.route('/approve_worksheet', methods=['GET'])
def approve_worksheet():
    return wc.approve_worksheet()

@sai_routes.route('/form_view_kertas_kerja_ketua', methods=['GET'])
def form_view_kertas_kerja_ketua():
    return wc.form_view_kertas_kerja_ketua()

@sai_routes.route('/draft_temuan', methods=['GET', 'POST'])
def draft_temuan():
    return fc.draft_temuan()

@sai_routes.route('/form_draft_temuan', methods=['GET', 'POST'])
def form_draft_temuan():
    return fc.form_draft_temuan()

@sai_routes.route('/tambah_draft_temuan', methods=['POST'])
def tambah_draft_temuan():
    return fc.tambah_draft_temuan()

@sai_routes.route('/tambah_rekomendasi', methods=['GET', 'POST'])
def tambah_rekomendasi():
    return rc.tambah_rekomendasi()

@sai_routes.route('/edit_rekomendasi', methods=['GET', 'POST'])
def edit_rekomendasi():
    return rc.edit_rekomendasi()

@sai_routes.route('/delete_rekomendasi', methods=['GET'])
def delete_rekomendasi():
    return rc.delete_rekomendasi()

@sai_routes.route('/delete_evidence_draft', methods=['GET'])
def delete_evidence_draft():
    return fc.delete_evidence_draft()

@sai_routes.route('/submit_draft', methods=['GET'])
def submit_draft():
    return fc.submit_draft()

@sai_routes.route('/update_rekomendasi', methods=['GET', 'POST'])
def update_rekomendasi():
    return rc.update_rekomendasi()

@sai_routes.route('/delete_evidence_rekomendasi', methods=['GET'])
def delete_evidence_rekomendasi():
    return rc.delete_evidence_rekomendasi()

@sai_routes.route('/submit_rekomendasi', methods=['GET'])
def submit_rekomendasi():
    return rc.submit_rekomendasi()

@sai_routes.route('/form_view_rekomendasi', methods=['GET'])
def form_view_rekomendasi():
    return rc.form_view_rekomendasi()

@sai_routes.route('/form_review_rekomendasi_ketua', methods=['GET'])
def form_review_rekomendasi_ketua():
    return rc.form_review_rekomendasi_ketua()

@sai_routes.route('/assign_rekomendasi_ketua', methods=['POST'])
def assign_rekomendasi_ketua():
    return rc.assign_rekomendasi_ketua()

@sai_routes.route('/approved_rekomendasi_ketua', methods=['GET'])
def approved_rekomendasi_ketua():
    return rc.approved_rekomendasi_ketua()

@sai_routes.route('/form_review_rekomendasi_vp', methods=['GET'])
def form_review_rekomendasi_vp():
    return rc.form_review_rekomendasi_vp()

@sai_routes.route('/update_rekomendasi_vp', methods=['POST'])
def update_rekomendasi_vp():
    return rc.update_rekomendasi_vp()

@sai_routes.route('/delete_rekomendasi_vp', methods=['GET'])
def delete_rekomendasi_vp():
    return rc.delete_rekomendasi_vp()

@sai_routes.route('/assign_rekomendasi_vp', methods=['POST'])
def assign_rekomendasi_vp():
    return rc.assign_rekomendasi_vp()

@sai_routes.route('/approved_rekomendasi_vp', methods=['GET'])
def approved_rekomendasi_vp():
    return rc.approved_rekomendasi_vp()

@sai_routes.route('/draft_temuan_auditee', methods=['GET', 'POST'])
def draft_temuan_auditee():
    return fuc.draft_temuan_auditee()

@sai_routes.route('/form_tanggapan_auditee', methods=['GET', 'POST'])
def form_tanggapan_auditee():
    return fuc.form_tanggapan_auditee()

@sai_routes.route('/delete_evidence_cp', methods=['GET'])
def delete_evidence_cp():
    return fuc.delete_evidence_cp()

@sai_routes.route('/delete_evidence_cap', methods=['GET'])
def delete_evidence_cap():
    return fuc.delete_evidence_cap()

@sai_routes.route('/submit_auditee', methods=['POST'])
def submit_auditee():
    return fuc.submit_auditee()

@sai_routes.route('/form_review_auditee', methods=['GET'])
def form_review_auditee():
    return fuc.form_review_auditee()

@sai_routes.route('/rejected_ketua_auditee', methods=['POST'])
def rejected_ketua_auditee():
    return fuc.rejected_ketua_auditee()

@sai_routes.route('/approved_ketua_auditee', methods=['GET'])
def approved_ketua_auditee():
    return fuc.approved_ketua_auditee()

@sai_routes.route('/rejected_vp_auditee', methods=['POST'])
def rejected_vp_auditee():
    return fuc.rejected_vp_auditee()

@sai_routes.route('/approved_vp_auditee', methods=['GET'])
def approved_vp_auditee():
    return fuc.approved_vp_auditee()

@sai_routes.route('/form_view_tanggapan', methods=['GET'])
def form_view_tanggapan():
    return fuc.form_view_tanggapan()

@sai_routes.route('/draft_tindak_lanjut', methods=['GET', 'POST'])
def draft_tindak_lanjut():
    return fuc.draft_tindak_lanjut()

@sai_routes.route('/form_tindak_lanjut_auditee', methods=['GET', 'POST'])
def form_tindak_lanjut_auditee():
    return fuc.form_tindak_lanjut_auditee()

@sai_routes.route('/delete_evidence_cp_close', methods=['GET'])
def delete_evidence_cp_close():
    return fuc.delete_evidence_cp_close()

@sai_routes.route('/delete_evidence_cap_close', methods=['GET'])
def delete_evidence_cap_close():
    return fuc.delete_evidence_cap_close()

@sai_routes.route('/submit_tindak_lanjut', methods=['POST'])
def submit_tindak_lanjut():
    return fuc.submit_tindak_lanjut()

@sai_routes.route('/form_review_tindak_lanjut', methods=['GET', 'POST'])
def form_review_tindak_lanjut():
    return fuc.form_review_tindak_lanjut()

@sai_routes.route('/reject_auditor_tindak_lanjut', methods=['POST'])
def reject_auditor_tindak_lanjut():
    return fuc.reject_auditor_tindak_lanjut()

@sai_routes.route('/approve_auditor_tindak_lanjut', methods=['GET'])
def approve_auditor_tindak_lanjut():
    return fuc.approve_auditor_tindak_lanjut()

@sai_routes.route('/rejected_ketua_tindak_lanjut', methods=['POST'])
def rejected_ketua_tindak_lanjut():
    return fuc.rejected_ketua_tindak_lanjut()

@sai_routes.route('/approved_ketua_tindak_lanjut', methods=['GET'])
def approved_ketua_tindak_lanjut():
    return fuc.approved_ketua_tindak_lanjut()

@sai_routes.route('/rejected_vp_tindak_lanjut', methods=['POST'])
def rejected_vp_tindak_lanjut():
    return fuc.rejected_vp_tindak_lanjut()

@sai_routes.route('/approved_vp_tindak_lanjut', methods=['GET'])
def approved_vp_tindak_lanjut():
    return fuc.approved_vp_tindak_lanjut()

@sai_routes.route('/assign_tindak_lanjut', methods=['POST'])
def assign_tindak_lanjut():
    return fuc.assign_tindak_lanjut()

@sai_routes.route('/approve_tindak_lanjut', methods=['GET'])
def approve_tindak_lanjut():
    return fuc.approve_tindak_lanjut()

@sai_routes.route('/update_status_tindak_lanjut', methods=['GET'])
def update_status_tindak_lanjut():
    return fuc.update_status_tindak_lanjut()

@sai_routes.route('/nama_penugasan_audit', methods=['GET', 'POST'])
def nama_penugasan_audit():
    return amc.nama_penugasan_audit()

@sai_routes.route('/tambah_nama_penugasan_audit', methods=['POST'])
def tambah_nama_penugasan_audit():
    return amc.tambah_nama_penugasan_audit()

ensure_dir_exists = amc.ensure_dir_exists

@sai_routes.route('/form_edit_nama_penugasan_audit', methods=['GET','POST'])
def form_edit_nama_penugasan_audit():
    return amc.form_edit_nama_penugasan_audit()

@sai_routes.route('/form_view_nama_penugasan_audit', methods=['GET','POST'])
def form_view_nama_penugasan_audit():
    return amc.form_view_nama_penugasan_audit()

@sai_routes.route('/hapus_nama_penugasan_audit', methods=['GET','POST'])
def hapus_nama_penugasan_audit():
    return amc.hapus_nama_penugasan_audit()

@sai_routes.route('/hapus_evidence_npa', methods=['GET'])
def hapus_evidence_npa():
    return amc.hapus_evidence_npa()

@sai_routes.route('/setting_departement', methods=['GET', 'POST'])
def setting_departement():
    return amc.setting_departement()

@sai_routes.route('/tambah_departement', methods=['GET', 'POST'])
def tambah_departement():
    return amc.tambah_departement()

@sai_routes.route('/update_departement', methods=['GET', 'POST'])
def update_departement():
    return amc.update_departement()

@sai_routes.route('/delete_departement', methods=['GET', 'POST'])
def delete_departement():
    return amc.delete_departement()

@sai_routes.route('/setting_unit', methods=['GET', 'POST'])
def setting_unit():
    return amc.setting_unit()

@sai_routes.route('/tambah_unit', methods=['GET', 'POST'])
def tambah_unit():
    return amc.tambah_unit()

@sai_routes.route('/update_unit', methods=['GET', 'POST'])
def update_unit():
    return amc.update_unit()

@sai_routes.route('/delete_unit', methods=['GET', 'POST'])
def delete_unit():
    return amc.delete_unit()

@sai_routes.route('/get_data_npa', methods=['GET'])
def get_data_npa():
    return ac.get_data_npa()

@sai_routes.route('/get_nama_penugasan_audit', methods=['GET'])
def get_nama_penugasan_audit():
    return ac.get_nama_penugasan_audit()

@sai_routes.route('/get_nama_penugasan', methods=['GET'])
def get_nama_penugasan():
    return ac.get_nama_penugasan()

@sai_routes.route('/get_unit', methods=['GET'])
def get_unit():
    return ac.get_unit()

@sai_routes.route('/get_nama_anggota', methods=['GET'])
def get_nama_anggota():
    return ac.get_nama_anggota()

@sai_routes.route('/get_penugasan', methods=['GET'])
def get_penugasan():
    return ac.get_penugasan()

@sai_routes.route('/get_judul_kondisi', methods=['GET'])
def get_judul_kondisi():
    return ac.get_judul_kondisi()

@sai_routes.route('/get_auditor', methods=['GET'])
def get_auditor():
    return ac.get_auditor()

@sai_routes.route('/download_kertas_kerja', methods=['GET'])
def download_kertas_kerja():
    return wc.download_kertas_kerja()

@sai_routes.route('/dashboard_tindak_lanjut')
@role_required(['Audit Monitoring', 'Auditee', 'Direktur', 'Anggota', 'Ketua Tim', 'VP Audit Internal', 'Admin Audit', 'admin'])
def dashboard_tindak_lanjut():
    return fuc.dashboard_tindak_lanjut()

auto_update_status_db = fuc.auto_update_status_db

@sai_routes.route('/api/summary_tindak_lanjut')
@role_required(['Audit Monitoring', 'Auditee', 'Direktur', 'Anggota', 'Ketua Tim', 'VP Audit Internal', 'Admin Audit', 'admin'])
def api_summary_tindak_lanjut():
    return fuc.api_summary_tindak_lanjut()

