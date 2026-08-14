"""Validasi evidence wajib diunggah."""
from __future__ import annotations

from typing import Iterable, Any

from application import http as http_resp


def has_new_files(files: Iterable[Any] | None) -> bool:
    if not files:
        return False
    return any(f is not None and getattr(f, 'filename', None) for f in files)


def reject_evidence(message: str = 'Gagal! File Evidence wajib diisi.') -> http_resp.AppResponse:
    safe = message.replace("'", "\\'")
    return http_resp.raw(
        f"<script>alert('{safe}'); window.history.back();</script>",
        status=400,
    )


def require_upload(files: Iterable[Any] | None, message: str | None = None) -> http_resp.AppResponse | None:
    """Wajib ada minimal 1 file baru di request."""
    if has_new_files(files):
        return None
    return reject_evidence(message or 'Gagal! File Evidence wajib diisi.')


def require_existing_or_upload(
    existing_count: int,
    files: Iterable[Any] | None,
    message: str | None = None,
) -> http_resp.AppResponse | None:
    """Wajib ada evidence tersimpan ATAU file baru diupload."""
    if (existing_count or 0) > 0 or has_new_files(files):
        return None
    return reject_evidence(
        message or 'Gagal! File Evidence wajib diisi (minimal 1 file).'
    )


def reject_delete_last(message: str = 'Gagal! Evidence tidak boleh dikosongkan. Minimal 1 file harus tetap ada.') -> http_resp.AppResponse:
    return reject_evidence(message)
