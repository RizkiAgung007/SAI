"""Decorator pengecekan role untuk endpoint."""
from functools import wraps

from flask import session


def role_required(required_roles):
    """Pastikan user punya salah satu role yang diizinkan."""

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user_roles = session.get('user', {}).get('role', [])

            has_permission = False
            for user_role in user_roles:
                if user_role in required_roles:
                    has_permission = True
                    break

            if not has_permission:
                return "Anda tidak memiliki hak akses untuk halaman ini."
            return f(*args, **kwargs)

        return decorated_function

    return decorator
