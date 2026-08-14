"""Controller home — menerima request navigasi dan memanggil home_service."""
from application.http import to_flask_response
from application.services import home_service as svc


def index():
    return to_flask_response(svc.index())


def home():
    return to_flask_response(svc.home())


def email_not_found():
    return to_flask_response(svc.email_not_found())


def error():
    return to_flask_response(svc.error())


def azure_unavailable():
    return to_flask_response(svc.azure_unavailable())


def logout():
    return to_flask_response(svc.logout())


def dashboard():
    return to_flask_response(svc.dashboard())
