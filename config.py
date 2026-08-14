import os
from dotenv import load_dotenv

load_dotenv()

APPROVAL_MODE = os.getenv('APPROVAL_MODE', 'ON')


class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key')
    GOOGLE_OAUTH_CLIENT_ID = os.getenv('GOOGLE_OAUTH_CLIENT_ID')
    GOOGLE_OAUTH_CLIENT_SECRET = os.getenv('GOOGLE_OAUTH_CLIENT_SECRET')
    GOOGLE_OAUTH_DISCOVERY = os.getenv('GOOGLE_OAUTH_DISCOVERY')
    GOOGLE_DISCOVERY_URL = os.getenv('GOOGLE_DISCOVERY_URL')
    UPLOAD_FOLDER_SAI = 'static/folder/sai'
    ALLOWED_EXTENSIONS_DOK = {
        'word', 'docx', 'xlsx', 'xls', 'xlsm', 'pdf', 'ppt', 'pptx',
        'jpeg', 'jpg', 'png', 'csv', 'rar', 'zip',
    }
