"""Blueprint route login Azure (stub)."""
from flask import Blueprint

from application.controllers import auth_controller as ac

login_azure_routes = Blueprint('login_azure_routes', __name__)


@login_azure_routes.route('/login')
def login():
    return ac.login()


@login_azure_routes.route('/login/azure')
def loginazure():
    return ac.loginazure()


@login_azure_routes.route('/login/azure/authorized')
def azureauth():
    return ac.azureauth()
