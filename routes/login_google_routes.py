"""Blueprint route login Google OAuth."""
from flask import Blueprint

from application.controllers import auth_controller as ac

login_google_routes = Blueprint('login_google_routes', __name__)


@login_google_routes.route('/login/google')
def logingoogle():
    return ac.logingoogle()


@login_google_routes.route('/login/google/authorized')
def googleauth():
    return ac.googleauth()


@login_google_routes.route('/dev/login')
def dev_login():
    """Contoh: /dev/login?email=anggota@local.test (perlu ALLOW_DEV_LOGIN=1)."""
    return ac.dev_login()
