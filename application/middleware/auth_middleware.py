"""Middleware autentikasi dan otorisasi RBAC."""
from flask import make_response, redirect, render_template, request, session, url_for

from application.rbac.endpoint_roles import SIA_ENDPOINT_ROLES


def _session_roles():
    """Ambil role dari session['user']['role'] atau fallback session['role']."""
    user = session.get('user') or {}
    roles = user.get('role')
    if roles is None:
        roles = session.get('role')
    if roles is None:
        return []
    if isinstance(roles, str):
        roles = [roles]
    return [str(r).strip() for r in roles if str(r).strip()]


def enforce_route_access():
    """Cek session dan RBAC sebelum akses endpoint SAI."""
    if request.endpoint is None or not request.endpoint.startswith('sai_routes.'):
        return None

    if 'user' not in session:
        return redirect(url_for('home_routes.home'))

    endpoint_name = request.endpoint.split('.')[-1]
    allowed_roles = SIA_ENDPOINT_ROLES.get(endpoint_name)
    if not allowed_roles:
        return None

    user_roles = _session_roles()
    if any(role in allowed_roles for role in user_roles):
        return None

    body = render_template(
        'error.html',
        error='Anda tidak memiliki hak akses untuk membuka halaman ini.',
    )
    return make_response(body, 403)
