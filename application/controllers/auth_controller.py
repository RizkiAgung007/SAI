"""Controller autentikasi — menerima request login OAuth dan memanggil auth_service."""
from flask import request

from application.http import to_flask_response
from application.services import auth_service as svc


def logingoogle():
    return to_flask_response(svc.start_google_login())


def googleauth():
    return to_flask_response(svc.complete_google_login(request.url, request.args.get('code')))


def dev_login():
    return to_flask_response(svc.dev_login_by_email(request.args.get('email', '')))


def login():
    return to_flask_response(svc.azure_unavailable_redirect())


def loginazure():
    return to_flask_response(svc.azure_unavailable_redirect())


def azureauth():
    return to_flask_response(svc.azure_unavailable_redirect())
