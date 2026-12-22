"""
api/versioning.py
`/v1` beside today's paths (ADR-054 layer 4, #791).

Every public route answers under `/v1<path>` exactly as it does under `<path>`:
the request is handed on with the prefix removed, before any other middleware
reads its path, so rate limits, `Cache-Control`, API key usage and route
matching see one canonical path and treat both spellings as the same route.
Operational endpoints stay unversioned: `/v1/health`, `/v1/docs`, `/v1/redoc`
and `/v1/openapi.json` are not routes.

A redirect the app answers to a `/v1` request (the router's trailing-slash
redirect, `/v1/deputies` to `/deputies/`) is built from the canonical path, so
its `Location` is given the prefix back when it points at this host: a client
that asked for `/v1` is never sent out of it.
"""

from urllib.parse import urlsplit, urlunsplit

from starlette.types import ASGIApp, Message, Receive, Scope, Send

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


def versioned_location(location: str, host: str | None) -> str | None:
    """`location` with `/v1` put back, or None if it leaves this host or the versioned API."""
    url = urlsplit(location)
    if url.scheme or url.netloc:
        if host is None or url.netloc.lower() != host.lower():
            return None
    elif not url.path.startswith("/"):
        return None
    if url.path == VERSION_PREFIX or url.path.startswith(VERSION_PREFIX + "/"):
        return None
    if unversioned_path(VERSION_PREFIX + url.path) is None:
        return None
    return urlunsplit(url._replace(path=VERSION_PREFIX + url.path))


def _host(scope: Scope) -> str | None:
    for key, value in scope.get("headers", ()):
        if key == b"host":
            return value.decode("latin-1")
    return None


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
                if scope["type"] == "http":
                    send = _keep_redirects_versioned(send, _host(scope))
        await self.app(scope, receive, send)


def _keep_redirects_versioned(send: Send, host: str | None) -> Send:
    async def send_versioned(message: Message) -> None:
        if message["type"] == "http.response.start" and 300 <= message["status"] < 400:
            headers = []
            for key, value in message.get("headers", ()):
                if key.lower() == b"location":
                    kept = versioned_location(value.decode("latin-1"), host)
                    if kept is not None:
                        value = kept.encode("latin-1")
                headers.append((key, value))
            message = {**message, "headers": headers}
        await send(message)

    return send_versioned
