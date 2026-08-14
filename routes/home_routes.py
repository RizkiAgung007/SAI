"""Blueprint route home — menghubungkan URL ke home_controller."""
from flask import Blueprint

from application.controllers import home_controller as hc

home_routes = Blueprint('home_routes', __name__)


@home_routes.route('/')
def index():
    return hc.index()


@home_routes.route('/home')
def home():
    return hc.home()


@home_routes.route('/enf')
def email_not_found():
    return hc.email_not_found()


@home_routes.route('/error')
def error():
    return hc.error()


@home_routes.route('/azure-unavailable')
def azure_unavailable():
    return hc.azure_unavailable()


@home_routes.route('/logout')
def logout():
    return hc.logout()


@home_routes.route('/dashboard')
def dashboard():
    return hc.dashboard()
