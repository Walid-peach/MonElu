"""
`/v1` answers every public route exactly as its unversioned path (ADR-054 layer 4, #791).

The route walk takes its list from the OpenAPI document, so a router added later
is covered without touching this file; it checks the path rewrite only. A few
endpoints are also called end to end through the real app: the cache header,
a private route and the trailing-slash redirects. Operational endpoints stay
unversioned.
"""

import asyncio
import re

import pytest
from fastapi.testclient import TestClient

from api import cache_headers
from api.main import app
from api.versioning import (
    UNVERSIONED_PREFIXES,
    VersionPrefixMiddleware,
    unversioned_path,
    versioned_location,
)

_PARAM = re.compile(r"\{[^}]+\}")


def _public_operations() -> list[tuple[str, str]]:
    return [
        (_PARAM.sub("x", path), method.upper())
        for path, methods in app.openapi()["paths"].items()
        if not any(path == p or path.startswith(p + "/") for p in UNVERSIONED_PREFIXES)
        for method in methods
    ]


def _handed_on(scope: dict) -> dict:
    seen = {}

    async def record(inner, receive, send):
        seen.update(inner)

    asyncio.run(VersionPrefixMiddleware(record)(scope, None, None))
    return seen


def test_the_route_list_is_not_empty():
    assert len(_public_operations()) > 40


@pytest.mark.parametrize("path, method", _public_operations())
def test_every_public_route_answers_under_v1(path, method):
    scope = {"type": "http", "method": method, "path": "/v1" + path}
    assert unversioned_path(scope["path"]) == path
    assert _handed_on(scope) == {**scope, "path": path}


@pytest.mark.parametrize(
    "path",
    ["/v1/health", "/v1/docs", "/v1/redoc", "/v1/openapi.json", "/v1/docs/oauth2-redirect"],
)
def test_operational_endpoints_stay_unversioned(path):
    assert unversioned_path(path) is None
    assert TestClient(app).get(path).status_code == 404


@pytest.mark.parametrize("path", ["/", "/v1", "/v1/", "/v2/deputies", "/v1deputies", "/deputies"])
def test_other_paths_are_left_alone(path):
    assert unversioned_path(path) is None


def test_the_prefix_is_removed_once():
    assert unversioned_path("/v1/v1/deputies") == "/v1/deputies"


def test_the_real_app_answers_identically():
    client = TestClient(app)
    old = client.get("/app/config")
    new = client.get("/v1/app/config")
    assert old.status_code == new.status_code == 200
    assert new.json() == old.json()
    assert new.headers["cache-control"] == old.headers["cache-control"]


def test_a_private_route_stays_private_under_v1():
    """Both spellings share one non-public policy: `private, no-store` once #814 names it."""
    client = TestClient(app)
    old = client.get("/account/me")
    new = client.get("/v1/account/me")
    assert new.status_code == old.status_code == 401
    policy = new.headers.get("cache-control")
    assert policy == old.headers.get("cache-control")
    assert "public" not in (policy or "") and "s-maxage" not in (policy or "")
    private = getattr(cache_headers, "PRIVATE_NO_STORE", None)
    if private is not None:
        assert policy == private


@pytest.mark.parametrize(
    "path, location",
    [
        ("/v1/deputies", "http://testserver/v1/deputies/"),
        ("/v1/votes", "http://testserver/v1/votes/"),
        ("/v1/votes?limit=1&offset=2", "http://testserver/v1/votes/?limit=1&offset=2"),
        ("/v1/app/config/", "http://testserver/v1/app/config"),
        ("/v1/app/config/?platform=ios", "http://testserver/v1/app/config?platform=ios"),
    ],
)
def test_a_slash_redirect_stays_under_v1(path, location):
    response = TestClient(app).get(path, follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == location


@pytest.mark.parametrize(
    "path, location",
    [
        ("/deputies", "http://testserver/deputies/"),
        ("/app/config/", "http://testserver/app/config"),
    ],
)
def test_an_unversioned_redirect_is_left_alone(path, location):
    response = TestClient(app).get(path, follow_redirects=False)
    assert response.headers["location"] == location


def test_following_a_v1_redirect_lands_on_v1():
    response = TestClient(app).get("/v1/app/config/?platform=ios")
    assert response.status_code == 200
    assert response.url.path == "/v1/app/config"
    assert response.url.query == b"platform=ios"


@pytest.mark.parametrize(
    "location, host, expected",
    [
        ("/deputies/", "api.example", "/v1/deputies/"),
        ("https://api.example/votes/?a=1", "api.example", "https://api.example/v1/votes/?a=1"),
        ("https://API.example/votes/", "api.example", "https://API.example/v1/votes/"),
        ("https://monelu.example/", "api.example", None),
        ("https://elsewhere.example/votes/", "api.example", None),
        ("https://api.example/votes/", None, None),
        ("//elsewhere.example/votes/", "api.example", None),
        ("/v1/votes/", "api.example", None),
        ("/health", "api.example", None),
        ("/docs", "api.example", None),
        ("/", "api.example", None),
        ("votes/", "api.example", None),
    ],
)
def test_versioned_location(location, host, expected):
    assert versioned_location(location, host) == expected


@pytest.mark.parametrize(
    "path, raw_path, expected_path, expected_raw",
    [
        ("/v1/votes/x", b"/v1/votes/x", "/votes/x", b"/votes/x"),
        ("/v1/lois/a b", b"/v1/lois/a%20b", "/lois/a b", b"/lois/a%20b"),
        ("/v1/votes/x", b"/%76%31/votes/x", "/votes/x", None),
        ("/votes/x", b"/votes/x", "/votes/x", b"/votes/x"),
    ],
)
def test_the_middleware_rewrites_path_and_raw_path(path, raw_path, expected_path, expected_raw):
    seen = _handed_on({"type": "http", "path": path, "raw_path": raw_path})
    assert seen["path"] == expected_path
    assert seen.get("raw_path") == expected_raw
