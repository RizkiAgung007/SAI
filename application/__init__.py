"""Factory aplikasi Flask dan registrasi blueprint."""
import os
import threading

from dotenv import load_dotenv
from flask import Flask

load_dotenv()


def create_app():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    app = Flask(
        __name__,
        template_folder=os.path.join(root, 'templates'),
        static_folder=os.path.join(root, 'static'),
    )
    app.secret_key = os.getenv('SECRET_KEY', 'dev-secret-key')
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.config['SESSION_COOKIE_PATH'] = '/'

    from db_config import db_config
    from routes.home_routes import home_routes
    from routes.login_azure_routes import login_azure_routes
    from routes.login_google_routes import login_google_routes
    from routes.sai_routes import sai_routes
    from application.services.overdue_service import run_check_date

    app.register_blueprint(home_routes)
    app.register_blueprint(login_azure_routes)
    app.register_blueprint(login_google_routes)
    app.register_blueprint(db_config)
    app.register_blueprint(sai_routes)

    thread = threading.Thread(target=run_check_date, daemon=True)
    thread.start()

    return app
