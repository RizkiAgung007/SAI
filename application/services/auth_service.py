"""Service autentikasi — Google OAuth dan resolusi user/role."""
import json
import logging
import os
import time
from urllib.parse import urlparse, urlunparse

import requests
from dotenv import load_dotenv
from flask import has_request_context, request, session
from oauthlib.oauth2 import WebApplicationClient

from application import http as http_resp
from application.repositories import user_repository
from direktorat_config import get_director_access
from utils import has_sai_role

load_dotenv()

logger = logging.getLogger(__name__)

CLIENT_ID = os.getenv('GOOGLE_OAUTH_CLIENT_ID', '').strip()
CLIENT_SECRET = os.getenv('GOOGLE_OAUTH_CLIENT_SECRET', '').strip()
_DEFAULT_REDIRECT = os.getenv(
    'redirect_uri_google_dev',
    'http://localhost:8000/login/google/authorized',
).strip()

URL_DICT = {
    'google_oauth': 'https://accounts.google.com/o/oauth2/v2/auth',
    'token_gen': 'https://oauth2.googleapis.com/token',
    'get_user_info': 'https://www.googleapis.com/oauth2/v3/userinfo',
}

CLIENT = WebApplicationClient(CLIENT_ID)


def _http_request(method, url, *, retries=3, timeout=15, **kwargs):
    """Request HTTP ke Google dengan timeout dan retry."""
    last_exc = None
    for attempt in range(1, retries + 1):
        try:
            resp = requests.request(method, url, timeout=timeout, **kwargs)
            resp.raise_for_status()
            return resp
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as exc:
            last_exc = exc
            logger.warning(
                'Google OAuth %s attempt %s/%s failed: %s',
                method,
                attempt,
                retries,
                exc,
            )
            if attempt < retries:
                time.sleep(0.6 * attempt)
        except requests.exceptions.HTTPError as exc:
            last_exc = exc
            logger.warning('Google OAuth HTTP error: %s', exc)
            break
    raise last_exc


def _split_roles(raw):
    """Normalisasi role dari DB menjadi list."""
    if raw is None:
        return None
    if isinstance(raw, (list, tuple)):
        roles = [str(r).strip() for r in raw if str(r).strip()]
    else:
        text = str(raw).strip()
        if not text or text.lower() in ('null', 'none', 'nil'):
            return None
        roles = [r.strip() for r in text.split(',') if r.strip()]
    roles = [r for r in roles if r.lower() not in ('null', 'none', 'nil')]
    return roles if roles else None


def google_redirect_uri():
    """Ambil redirect URI Google dari .env."""
    if _DEFAULT_REDIRECT:
        return _DEFAULT_REDIRECT
    if has_request_context() and request:
        return request.url_root.rstrip('/') + '/login/google/authorized'
    return 'http://localhost:8000/login/google/authorized'


def resolve_user(email):
    """Resolusi user dan role dari database lokal."""
    user_name = None
    user_role = None
    user_org = None
    user_dept = None
    user_unit = None

    row = user_repository.find_auth_user_by_email(email)
    if row:
        user_name, user_org, user_role = row.name, row.in_or_eks, _split_roles(row.role)

    if not user_name:
        row = user_repository.find_sai_user_by_email(email)
        if row:
            user_name, user_org, user_role = row.name, row.in_or_eks, _split_roles(row.role)

    pic = user_repository.find_pic_unit_by_email(email)
    if pic:
        user_unit, user_dept = pic.nama_unit, pic.nama_dept

    director_data = get_director_access(email)
    if director_data and user_role is None:
        user_role = ['Direktur']
        user_name = director_data['name']
        user_org = 'Jalin'

    return {
        'name': user_name,
        'role': user_role,
        'org': user_org,
        'departement': user_dept,
        'unit': user_unit,
        'director_data': director_data,
    }


def start_google_login():
    if not CLIENT_ID or not CLIENT_SECRET:
        return http_resp.raw(
            'Google OAuth belum dikonfigurasi. '
            'Isi GOOGLE_OAUTH_CLIENT_ID dan GOOGLE_OAUTH_CLIENT_SECRET di file .env',
            status=500,
        )
    redirect_uri = google_redirect_uri()
    req_uri = CLIENT.prepare_request_uri(
        uri=URL_DICT['google_oauth'],
        redirect_uri=redirect_uri,
        scope='https://www.googleapis.com/auth/userinfo.email',
        prompt='consent',
    )
    return http_resp.redirect_url(req_uri)


def complete_google_login(request_url, code):
    if not CLIENT_ID or not CLIENT_SECRET:
        return http_resp.redirect_to('home_routes.home')

    if not code:
        return http_resp.redirect_to('home_routes.home')

    redirect_uri = google_redirect_uri()

    try:
        parsed_req = urlparse(request_url)
        parsed_redir = urlparse(redirect_uri)
        auth_response = urlunparse(
            (
                parsed_redir.scheme or parsed_req.scheme,
                parsed_redir.netloc or parsed_req.netloc,
                parsed_req.path,
                parsed_req.params,
                parsed_req.query,
                parsed_req.fragment,
            )
        )
    except Exception:
        auth_response = request_url

    try:
        token_url, headers, body = CLIENT.prepare_token_request(
            URL_DICT['token_gen'],
            authorization_response=auth_response,
            redirect_url=redirect_uri,
            code=code,
        )
        token_response = _http_request(
            'POST',
            token_url,
            headers=headers,
            data=body,
            auth=(CLIENT_ID, CLIENT_SECRET),
        )
        CLIENT.parse_request_body_response(json.dumps(token_response.json()))

        uri, headers, body = CLIENT.add_token(URL_DICT['get_user_info'])
        response_user_info = _http_request('GET', uri, headers=headers, data=body)
        info = response_user_info.json()
    except requests.exceptions.RequestException as exc:
        logger.exception('Google OAuth gagal: %s', exc)
        return http_resp.template(
            'error.html',
            status_code=502,
            error=(
                'Login Google gagal karena koneksi ke Google terputus. '
                'Silakan coba lagi dari halaman utama.'
            ),
        )

    email = info.get('email')

    if not email:
        return http_resp.redirect_to('home_routes.email_not_found')

    resolved = resolve_user(email)
    # Tidak ada role internal yang sah → /enf (termasuk role kosong di DB)
    if not resolved['role'] or not has_sai_role(resolved['role']):
        return http_resp.redirect_to('home_routes.email_not_found')

    user_info = {
        'email': email,
        'user_domain': email.split('@')[-1],
        'role': resolved['role'],
        'name': resolved['name'],
        'nickname_google': email.split('@')[0].split('_')[0],
        'org': resolved['org'],
        'departement': resolved['departement'],
        'unit': resolved['unit'],
        'is_director': bool(resolved['director_data']),
        'director_access': resolved['director_data'],
    }

    session['user'] = user_info
    session['role'] = resolved['role']

    return http_resp.redirect_to('sai_routes.dashboard_tindak_lanjut')


def dev_login_by_email(email: str):
    """Login lokal tanpa Google (hanya jika ALLOW_DEV_LOGIN=1)."""
    if os.getenv('ALLOW_DEV_LOGIN', '').strip() not in ('1', 'true', 'True', 'yes'):
        return http_resp.raw('Dev login dinonaktifkan.', status=404)

    email = (email or '').strip().lower()
    if not email:
        return http_resp.redirect_to('home_routes.home')

    resolved = resolve_user(email)
    if not resolved['role'] or not has_sai_role(resolved['role']):
        return http_resp.redirect_to('home_routes.email_not_found')

    user_info = {
        'email': email,
        'user_domain': email.split('@')[-1],
        'role': resolved['role'],
        'name': resolved['name'],
        'nickname_google': email.split('@')[0].split('_')[0],
        'org': resolved['org'],
        'departement': resolved['departement'],
        'unit': resolved['unit'],
        'is_director': bool(resolved['director_data']),
        'director_access': resolved['director_data'],
    }
    session['user'] = user_info
    session['role'] = resolved['role']

    return http_resp.redirect_to('sai_routes.dashboard_tindak_lanjut')


def azure_unavailable_redirect():
    return http_resp.redirect_to('home_routes.azure_unavailable')
