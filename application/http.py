"""Helper response HTTP untuk controller (template/redirect/JSON)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Optional

from flask import jsonify, redirect, render_template, url_for


@dataclass
class AppResponse:
    """Hasil bisnis yang diterjemahkan menjadi response HTTP."""

    kind: str
    template: Optional[str] = None
    context: Mapping[str, Any] = field(default_factory=dict)
    endpoint: Optional[str] = None
    url: Optional[str] = None
    redirect_kwargs: Mapping[str, Any] = field(default_factory=dict)
    json_body: Any = None
    raw_body: Any = None
    status: int = 200


def template(name: str, status_code: int = 200, **context) -> AppResponse:
    return AppResponse(kind='template', template=name, context=context, status=status_code)


def redirect_to(endpoint: str, **kwargs) -> AppResponse:
    return AppResponse(kind='redirect', endpoint=endpoint, redirect_kwargs=kwargs)


def redirect_url(url: str) -> AppResponse:
    return AppResponse(kind='redirect', url=url)


def json_data(body: Any, status: int = 200) -> AppResponse:
    return AppResponse(kind='json', json_body=body, status=status)


def raw(body: Any, status: int = 200) -> AppResponse:
    return AppResponse(kind='raw', raw_body=body, status=status)


def to_flask_response(result: Any):
    """Ubah AppResponse menjadi response Flask."""
    if result is None:
        return ('', 204)

    if isinstance(result, AppResponse):
        if result.kind == 'template':
            html = render_template(result.template, **dict(result.context))
            if result.status and result.status != 200:
                return html, result.status
            return html
        if result.kind == 'redirect':
            if result.url:
                return redirect(result.url)
            return redirect(url_for(result.endpoint, **dict(result.redirect_kwargs)))
        if result.kind == 'json':
            return jsonify(result.json_body), result.status
        if result.kind == 'raw':
            return result.raw_body, result.status
        raise ValueError(f'Unknown AppResponse kind: {result.kind}')

    return result
