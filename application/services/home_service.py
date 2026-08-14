"""Service home — routing navigasi setelah login."""
from flask import session

from application import http as http_resp
from utils import has_sai_role


def index():
    if 'user' in session:
        return http_resp.redirect_to('home_routes.dashboard')
    return http_resp.redirect_to('home_routes.home')


def home():
    if 'user' in session:
        return http_resp.redirect_to('home_routes.dashboard')
    return http_resp.template('home.html')


def email_not_found():
    return http_resp.template('enf.html')


def error():
    if 'user' in session:
        return http_resp.redirect_to('home_routes.dashboard')
    return http_resp.template('error.html')


def azure_unavailable():
    return http_resp.template(
        'error.html',
        error=(
            'Login Azure belum diaktifkan di project ini. Backend Azure sempat dihapus '
            'saat mode SAI-only, jadi jika Anda ingin login Azure berfungsi lagi saya '
            'perlu mengembalikan integrasi OAuth Azure-nya juga.'
        ),
    )


def logout():
    session.pop('user', None)
    session.pop('role', None)
    return http_resp.redirect_to('home_routes.home')


def dashboard():
    if 'user' not in session:
        return http_resp.redirect_to('home_routes.home')

    user_info = session['user']
    user_role = user_info.get('role')

    if has_sai_role(user_role):
        return http_resp.redirect_to('sai_routes.dashboard_tindak_lanjut')

    return http_resp.template(
        'dashboard.html',
        user_name=user_info.get('name'),
        user_email=user_info.get('email'),
        user_profile=user_info,
        role=user_role,
        org=user_info.get('org'),
    )
