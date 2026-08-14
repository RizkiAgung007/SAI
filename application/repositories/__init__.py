"""Paket repository akses data."""
from application.repositories import (
    base,
    data_access,
    db_gateway,
    user_repository,
)

__all__ = [
    'base',
    'data_access',
    'db_gateway',
    'user_repository',
]
