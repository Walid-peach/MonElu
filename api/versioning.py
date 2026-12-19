"""
api/versioning.py
`/v1` beside today's paths (ADR-054 layer 4, #791).

Every public route answers under `/v1<path>` exactly as it does under `<path>`:
the request is handed on with the prefix removed, before any other middleware
reads its path, so rate limits, `Cache-Control`, API key usage and route
matching see one canonical path and treat both spellings as the same route.
Operational endpoints stay unversioned: `/v1/health`, `/v1/docs`, `/v1/redoc`
and `/v1/openapi.json` are not routes.
"""

from starlette.types import ASGIApp, Receive, Scope, Send

VERSION_PREFIX = "/v1"

UNVERSIONED_PREFIXES = ("/health", "/docs", "/redoc", "/openapi.json")


def _is_unversioned(path: str) -> bool:
    return any(path == prefix or path.startswith(prefix + "/") for prefix in UNVERSIONED_PREFIXES)


def unversioned_path(path: str) -> str | None:
    """The route path a `/v1` request is served from, or None to leave it untouched."""
    if not path.startswith(VERSION_PREFIX + "/"):
        return None
    rest = path[len(VERSION_PREFIX) :]
    if rest == "/" or _is_unversioned(rest):
        return None
    return rest


class VersionPrefixMiddleware:
    """Serves `/v1<path>` from the route at `<path>`."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in ("http", "websocket"):
            rest = unversioned_path(scope["path"])
            if rest is not None:
                scope = dict(scope)
                scope["path"] = rest
                raw_path = scope.pop("raw_path", None)
                raw_prefix = (VERSION_PREFIX + "/").encode()
                if raw_path is not None and raw_path.startswith(raw_prefix):
                    scope["raw_path"] = raw_path[len(VERSION_PREFIX) :]
        await self.app(scope, receive, send)
