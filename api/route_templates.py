"""
api/route_templates.py
A request path's route template, such as `/deputies/{deputy_id}/votes`.

With routers included under a prefix, FastAPI 0.142 leaves only the router's own
path in `scope["route"]` (`/config`, not `/app/config`), and keeps the full one
in private structures. The OpenAPI paths are public and complete, so templates
are matched there: exact templates first, so `/votes/latest` is never read as
`/votes/{vote_id}`.
"""

from __future__ import annotations

import re
from functools import lru_cache

from starlette.requests import Request


def template_regex(template: str, optional_prefix: str = "") -> re.Pattern[str]:
    """A regex matching a template's paths, naming each `{param}` as a group."""
    pattern = re.sub(r"\\\{(\w+)\\\}", r"(?P<\1>[^/]+)", re.escape(template))
    prefix = f"(?:{re.escape(optional_prefix)})?" if optional_prefix else ""
    return re.compile(f"^{prefix}{pattern}$")


@lru_cache(maxsize=8)
def _matchers(
    templates: tuple[str, ...],
) -> tuple[frozenset[str], list[tuple[re.Pattern[str], str]]]:
    exact = frozenset(t for t in templates if "{" not in t)
    parametrised = [(template_regex(t), t) for t in templates if "{" in t]
    return exact, parametrised


def template_for(templates: tuple[str, ...], path: str) -> str | None:
    """The template among `templates` that `path` belongs to, or None."""
    exact, parametrised = _matchers(templates)
    if path in exact:
        return path
    for pattern, template in parametrised:
        if pattern.match(path):
            return template
    return None


def route_template(request: Request) -> str:
    """The request's route template, or its raw path when no documented route matches."""
    templates = tuple(request.app.openapi().get("paths", {}))
    return template_for(templates, request.url.path) or request.url.path
