"""Rate-limit buckets under ADR-054 (#777): shipped identifiers and shared carrier addresses.

The routes here are test routes decorated exactly as the real ones are, so
these tests need no database. The API key cache is filled by hand, so
`resolve_api_key` runs its real lookup without reloading from Postgres.
"""

import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from starlette.requests import Request

import api.auth as auth
from api.limiter import (
    GATE_6_REQUESTS_PER_SECOND,
    PUBLIC_READ_PER_MINUTE,
    limiter,
    public_read_limit,
    tiered_limit,
)

TRUSTED_KEY = "trusted-server-key"  # pragma: allowlist secret
SHIPPED_IDENTIFIER = "monelu-ios-install-3f2a"


def _build_app() -> FastAPI:
    """Routes decorated as the real ones are.

    Built once: slowapi registers limits per function name, so a second build
    would count every request twice.
    """
    app = FastAPI()
    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    @app.get("/_test_small")
    @limiter.limit(tiered_limit(2))
    def _small(request: Request):
        return {"ok": True}

    @app.get("/_test_read_a")
    @public_read_limit()
    def _read_a(request: Request):
        return {"ok": True}

    @app.get("/_test_read_b")
    @public_read_limit()
    def _read_b(request: Request):
        return {"ok": True}

    return app


TEST_APP = _build_app()


@pytest.fixture
def app_client(monkeypatch):
    """The test app behind Railway's trusted edge, with one known key and empty buckets."""
    monkeypatch.setenv("RAILWAY_SERVICE_ID", "test-service")
    monkeypatch.delenv("RAILWAY_TCP_PROXY_PORT", raising=False)
    monkeypatch.setattr(
        auth,
        "_cache_by_hash",
        {
            auth._hash_key(TRUSTED_KEY): auth.ApiKeyRecord(
                id=41, label="Export build", rate_limit_multiplier=1
            )
        },
    )
    monkeypatch.setattr(auth, "_cache_loaded_at", time.monotonic())
    limiter.reset()
    with TestClient(TEST_APP) as client:
        yield client
    limiter.reset()


def _get(client, path, address, identifier=None):
    headers = {"X-Real-IP": address}
    if identifier is not None:
        headers["X-API-Key"] = identifier
    return client.get(path, headers=headers).status_code


def test_unrecognised_identifier_is_limited_as_anonymous(app_client):
    """A shipped identifier selects no bucket: it spends the address's anonymous bucket of 2."""
    address = "100.64.0.1"
    assert _get(app_client, "/_test_small", address) == 200
    assert _get(app_client, "/_test_small", address, SHIPPED_IDENTIFIER) == 200
    assert _get(app_client, "/_test_small", address) == 429
    assert _get(app_client, "/_test_small", address, SHIPPED_IDENTIFIER) == 429


def test_unrecognised_identifier_does_not_join_installs_into_one_bucket(app_client):
    """Two installs carrying the same shipped identifier keep their own addresses' buckets."""
    for _ in range(2):
        assert _get(app_client, "/_test_small", "100.64.0.1", SHIPPED_IDENTIFIER) == 200
    assert _get(app_client, "/_test_small", "100.64.0.1", SHIPPED_IDENTIFIER) == 429
    assert _get(app_client, "/_test_small", "100.64.0.2", SHIPPED_IDENTIFIER) == 200


def test_trusted_server_key_selects_its_own_bucket(app_client):
    """Only a recognised key leaves the address's bucket, at its multiplier."""
    address = "100.64.0.1"
    for _ in range(2):
        assert _get(app_client, "/_test_small", address) == 200
    assert _get(app_client, "/_test_small", address) == 429
    assert _get(app_client, "/_test_small", address, TRUSTED_KEY) == 200


def test_public_reads_share_one_bucket_across_routes(app_client):
    """Readers behind one address open different screens: the bucket counts all public reads.

    Another address, and the per-route limits, are untouched once it is spent.
    """
    address = "100.64.0.1"
    for i in range(PUBLIC_READ_PER_MINUTE):
        path = "/_test_read_a" if i % 2 else "/_test_read_b"
        assert _get(app_client, path, address) == 200, f"request {i + 1} refused"
    assert _get(app_client, "/_test_read_a", address) == 429
    assert _get(app_client, "/_test_read_b", address) == 429
    assert _get(app_client, "/_test_read_a", "100.64.0.2") == 200
    assert _get(app_client, "/_test_small", address) == 200


def test_public_read_bucket_holds_gate_6_from_one_address():
    """Gate 6's whole minute of load from one carrier address fits, with headroom.

    13 requests a second is 780 in one minute's window; Poisson arrivals at that
    rate exceed 780 + 5 * sqrt(780), about 920, essentially never.
    """
    gate_minute = GATE_6_REQUESTS_PER_SECOND * 60
    assert PUBLIC_READ_PER_MINUTE >= gate_minute + 5 * gate_minute**0.5
