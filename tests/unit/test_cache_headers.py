"""
`Cache-Control` on every response: an explicit allowlist of public reads,
`private, no-store` for the rest (ADR-054 §2 step 2, §15, #792).

What matters most is where `public` must *not* appear: a per-caller response
served from a shared edge cache would leak one reader's account, follows or
key to another, and a live-state response would hide an outage.
"""

import asyncio
import re
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi import FastAPI, HTTPException, Response
from fastapi.testclient import TestClient

from api.cache_headers import (
    CACHEABLE_ROUTES,
    CIVIC,
    CONFIG,
    NEVER_CACHED_ROUTES,
    PRIVATE_NO_STORE,
    VERSION_PREFIX,
    add_cache_control,
)
from api.main import _unhandled_exception_handler
from api.main import app as real_app

IDENTIFYING = [
    {"Cookie": "monelu_session=abc"},
    {"Authorization": "Bearer abc"},
    {"X-API-Key": "abc"},  # pragma: allowlist secret
]
HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def _schema_operations() -> list[tuple[str, str]]:
    paths = real_app.openapi()["paths"]
    return sorted(
        (path, method) for path, ops in paths.items() for method in ops if method in HTTP_METHODS
    )


def _unversioned(path: str) -> str:
    return path[len(VERSION_PREFIX) :] if path.startswith(VERSION_PREFIX + "/") else path


def _concrete(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "PA1", path)


def _expected(path: str, method: str) -> str:
    entry = CACHEABLE_ROUTES.get(_unversioned(path))
    return entry.policy.header if method == "get" and entry else PRIVATE_NO_STORE


@pytest.fixture(scope="module")
def mirror():
    """Every route of the real schema, same template and method, behind the real middleware.

    The handlers return 200 without a database, and each sets `public` itself so
    the test also proves the middleware, not the handler, decides. Templates are
    registered static segments first, so `/deputies/stats` is not `{deputy_id}`.
    """
    app = FastAPI()
    app.middleware("http")(add_cache_control)

    def handler(response: Response):
        response.headers["Cache-Control"] = "public, max-age=999"
        return {"ok": True}

    for path, method in sorted(_schema_operations(), key=lambda op: (op[0].count("{"), op)):
        app.add_api_route(path, handler, methods=[method.upper()])
    return TestClient(app)


def test_every_read_route_is_a_written_decision():
    """A new `GET` fails here until it is allowlisted or listed as never cached."""
    reads = {_unversioned(p) for p, m in _schema_operations() if m == "get"}
    undecided = reads - CACHEABLE_ROUTES.keys() - NEVER_CACHED_ROUTES.keys()
    assert not undecided, f"add to CACHEABLE_ROUTES or NEVER_CACHED_ROUTES: {sorted(undecided)}"
    assert not CACHEABLE_ROUTES.keys() & NEVER_CACHED_ROUTES.keys()


def test_no_stale_allowlist_entries():
    reads = {_unversioned(p) for p, m in _schema_operations() if m == "get"}
    assert CACHEABLE_ROUTES.keys() <= reads
    assert NEVER_CACHED_ROUTES.keys() <= reads


def test_every_schema_route_is_allowlisted_or_private(mirror):
    """Walk every operation: the header is the allowlist's policy or `private, no-store`."""
    operations = _schema_operations()
    assert len(operations) > 40
    for path, method in operations:
        r = mirror.request(method.upper(), _concrete(path))
        assert r.status_code == 200, (method, path)
        assert r.headers["cache-control"] == _expected(path, method), (method, path)
        if r.headers["cache-control"] == PRIVATE_NO_STORE:
            assert "cache-tag" not in r.headers, (method, path)


@pytest.mark.parametrize(
    "path",
    [
        "/account/me",
        "/account/bookmarks",
        "/keys/usage",
        "/health",
        "/search/share/PA1",
        "/verify/PA1",
        "/quiz/share/PA1",
    ],
)
def test_per_caller_and_live_reads_are_private(mirror, path):
    assert mirror.get(path).headers["cache-control"] == PRIVATE_NO_STORE


@pytest.mark.parametrize("path", ["/search/", "/verify/", "/feedback/chat", "/quiz/match"])
def test_writes_are_private(mirror, path):
    assert mirror.post(path).headers["cache-control"] == PRIVATE_NO_STORE


@pytest.mark.parametrize("headers", IDENTIFYING, ids=["cookie", "authorization", "api-key"])
@pytest.mark.parametrize("path", sorted(CACHEABLE_ROUTES))
def test_identified_requests_are_never_public(mirror, path, headers):
    r = mirror.get(_concrete(path), headers=headers)
    assert r.status_code == 200
    assert r.headers["cache-control"] == PRIVATE_NO_STORE
    assert "public" not in r.headers["cache-control"]
    assert "cache-tag" not in r.headers


@pytest.mark.parametrize("headers", IDENTIFYING, ids=["cookie", "authorization", "api-key"])
def test_real_app_never_marks_an_identified_request_public(client, headers):
    with patch("api.main.resolve_api_key", return_value=None):
        r = client.get("/app/config", headers=headers)
    assert r.status_code == 200
    assert r.headers["cache-control"] == PRIVATE_NO_STORE


@pytest.mark.parametrize(
    "query", ["deputies=PA1", "deputy_id=PA1", "theme=ecologie", "deputies=PA1&tab=assemblee"]
)
@pytest.mark.parametrize("path", ["/feed", "/feed/week"])
def test_a_feed_naming_follows_is_private(mirror, path, query):
    assert mirror.get(f"{path}?{query}").headers["cache-control"] == PRIVATE_NO_STORE


@pytest.mark.parametrize("path", ["/feed?tab=assemblee", "/feed/week?week=2026-12-14"])
def test_the_anonymous_feed_is_public(mirror, path):
    assert mirror.get(path).headers["cache-control"] == CIVIC.header


def test_rate_limit_headers_make_a_response_private():
    app = FastAPI()
    app.middleware("http")(add_cache_control)

    @app.get("/votes/")
    def keyed(response: Response):
        response.headers["X-RateLimit-Remaining"] = "59"
        return {"ok": True}

    r = TestClient(app).get("/votes/")
    assert r.headers["cache-control"] == PRIVATE_NO_STORE


@pytest.fixture(scope="module")
def mini():
    app = FastAPI()
    app.middleware("http")(add_cache_control)

    @app.get("/votes/{vote_id}")
    def vote(vote_id: str):
        if vote_id == "missing":
            raise HTTPException(status_code=404)
        return {"ok": True}

    @app.get("/v1/votes/{vote_id}")
    def vote_v1(vote_id: str):
        return {"ok": True}

    @app.get("/votesx")
    def lookalike():
        return {"ok": True}

    return TestClient(app)


def test_errors_are_private(mini):
    r = mini.get("/votes/missing")
    assert r.status_code == 404
    assert r.headers["cache-control"] == PRIVATE_NO_STORE


def test_unknown_paths_are_private(mini):
    assert mini.get("/nowhere").headers["cache-control"] == PRIVATE_NO_STORE
    assert mini.get("/votesx").headers["cache-control"] == PRIVATE_NO_STORE


def test_a_v1_route_shares_its_originals_policy(mini):
    r = mini.get("/v1/votes/VTANR5L17V1")
    assert r.headers["cache-control"] == CIVIC.header
    assert "vote:VTANR5L17V1" in r.headers["cache-tag"].split(",")


def test_public_reads_carry_purgeable_tags(mini, mirror):
    tags = mini.get("/votes/VTANR5L17V1").headers["cache-tag"].split(",")
    assert tags[0] == "api"
    assert {"votes", "summaries", "positions"} <= set(tags)
    assert "vote:VTANR5L17V1" in tags

    deputy_tags = mirror.get("/deputies/PA1/votes").headers["cache-tag"].split(",")
    assert "deputy:PA1" in deputy_tags


def test_policy_values():
    assert CIVIC.header == "public, max-age=300, s-maxage=3600, stale-if-error=604800"
    assert CONFIG.header == "public, max-age=60, s-maxage=60, stale-if-error=86400"


def test_real_app_marks_a_public_read(client):
    """End to end on the real app: /app/config needs no database."""
    r = client.get("/app/config")
    assert r.status_code == 200
    assert r.headers["cache-control"] == CONFIG.header
    assert r.headers["cache-tag"] == "api"


def test_real_app_unhandled_error_is_private():
    """A 500 is answered outside the middleware, so its handler sets the header itself."""
    request = SimpleNamespace(method="GET", url=SimpleNamespace(path="/votes/"))
    response = asyncio.run(_unhandled_exception_handler(request, RuntimeError("boom")))  # type: ignore[arg-type]
    assert response.headers["cache-control"] == PRIVATE_NO_STORE


@pytest.fixture(scope="module")
def handler_headers():
    app = FastAPI()
    app.middleware("http")(add_cache_control)

    @app.get("/app/config")
    def sets_a_cookie(response: Response):
        response.set_cookie("monelu_session", "abc")
        return {"ok": True}

    @app.get("/votes/latest")
    def says_private(response: Response):
        response.headers["Cache-Control"] = "private, max-age=60"
        return {"ok": True}

    @app.get("/votes/{vote_id}")
    def says_no_store(vote_id: str, response: Response):
        response.headers["Cache-Control"] = "no-store"
        return {"ok": True}

    return TestClient(app)


def test_an_anonymous_response_setting_a_cookie_is_never_public(handler_headers):
    """#814 review: request identity is not enough, the response can make itself personal."""
    r = handler_headers.get("/app/config")
    assert r.status_code == 200
    assert "set-cookie" in r.headers
    assert r.headers["cache-control"] == PRIVATE_NO_STORE
    assert "cache-tag" not in r.headers


@pytest.mark.parametrize("path", ["/votes/latest", "/votes/VT1"])
def test_a_handlers_private_or_no_store_is_kept(handler_headers, path):
    r = handler_headers.get(path)
    assert r.headers["cache-control"] == PRIVATE_NO_STORE
    assert "cache-tag" not in r.headers


def test_the_agenda_is_purged_when_a_vote_lands(mirror):
    """An agenda point links its scrutin's id and result once voted (api/routers/agenda.py),
    and a vote-only run claims `votes` without `agenda` (ADR-039)."""
    tags = set(mirror.get("/agenda").headers["cache-tag"].split(","))
    assert {"agenda", "votes"} <= tags
