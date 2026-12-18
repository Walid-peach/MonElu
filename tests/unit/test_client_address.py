"""The client address comes only from a trusted proxy (#776, ADR-054 §2).

Railway's edge sets `X-Real-IP`; Cloudflare's `CF-Connecting-IP` counts only
when Railway saw a Cloudflare address; `X-Forwarded-For` never counts.
"""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from api.client_address import TrustedClientMiddleware, client_address, resolve_client_address
from api.limiter import rate_limit_key

CLIENT = "203.0.113.7"
FORGED = "198.51.100.66"
CLOUDFLARE_EDGE = "172.70.1.2"
CLOUDFLARE_EDGE_V6 = "2a06:98c1:3120::3"
RAILWAY_PEER = "100.64.0.9"


def _request(headers: dict[str, str], peer: str = RAILWAY_PEER) -> Request:
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
            "client": (peer, 51234),
        }
    )


def test_railway_real_ip_is_the_client():
    assert resolve_client_address({"x-real-ip": CLIENT}, RAILWAY_PEER) == CLIENT


def test_forged_forwarded_for_is_ignored():
    headers = {"x-real-ip": CLIENT, "x-forwarded-for": f"{FORGED}, {CLIENT}"}
    assert resolve_client_address(headers, RAILWAY_PEER) == CLIENT


def test_forwarded_for_alone_never_names_the_client():
    assert resolve_client_address({"x-forwarded-for": FORGED}, RAILWAY_PEER) == RAILWAY_PEER


def test_cf_connecting_ip_is_ignored_unless_railway_saw_cloudflare():
    headers = {"x-real-ip": CLIENT, "cf-connecting-ip": FORGED}
    assert resolve_client_address(headers, RAILWAY_PEER) == CLIENT


def test_cf_connecting_ip_counts_behind_cloudflare():
    headers = {"x-real-ip": CLOUDFLARE_EDGE, "cf-connecting-ip": CLIENT, "x-forwarded-for": FORGED}
    assert resolve_client_address(headers, RAILWAY_PEER) == CLIENT
    headers = {"x-real-ip": CLOUDFLARE_EDGE_V6, "cf-connecting-ip": "2001:db8::1"}
    assert resolve_client_address(headers, RAILWAY_PEER) == "2001:db8::1"


def test_cloudflare_without_a_valid_visitor_keys_on_cloudflare():
    assert resolve_client_address({"x-real-ip": CLOUDFLARE_EDGE}, RAILWAY_PEER) == CLOUDFLARE_EDGE
    headers = {"x-real-ip": CLOUDFLARE_EDGE, "cf-connecting-ip": "not-an-ip"}
    assert resolve_client_address(headers, RAILWAY_PEER) == CLOUDFLARE_EDGE


def test_malformed_real_ip_falls_back_to_the_peer():
    for value in ("", "unknown", f"{FORGED}, {CLIENT}", f"{CLIENT}:443"):
        assert resolve_client_address({"x-real-ip": value}, RAILWAY_PEER) == RAILWAY_PEER


def test_ipv4_mapped_address_is_folded():
    assert resolve_client_address({"x-real-ip": f"::ffff:{CLIENT}"}, RAILWAY_PEER) == CLIENT


def test_limiter_keys_a_forged_request_on_the_real_client():
    request = _request({"X-Real-IP": CLIENT, "X-Forwarded-For": FORGED, "CF-Connecting-IP": FORGED})
    assert client_address(request) == CLIENT
    assert rate_limit_key(request) == CLIENT


def _limited_app() -> FastAPI:
    app = FastAPI()
    limiter = Limiter(key_func=rate_limit_key, default_limits=[])
    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)
    app.add_middleware(TrustedClientMiddleware)

    @app.exception_handler(RateLimitExceeded)
    async def _too_many(request: Request, exc: RateLimitExceeded) -> JSONResponse:
        return JSONResponse(status_code=429, content={})

    @app.get("/limited")
    @limiter.limit("2/minute")
    async def limited(request: Request) -> dict[str, str]:
        return {"client": request.client.host, "scheme": request.url.scheme}

    return app


def test_rotating_a_forged_header_does_not_escape_the_limit():
    client = TestClient(_limited_app())
    statuses = [
        client.get(
            "/limited",
            headers={
                "X-Real-IP": CLIENT,
                "X-Forwarded-For": f"198.51.100.{n}",
                "CF-Connecting-IP": f"198.51.100.{n}",
            },
        ).status_code
        for n in range(3)
    ]
    assert statuses == [200, 200, 429]
    other = client.get("/limited", headers={"X-Real-IP": "203.0.113.8"})
    assert other.status_code == 200


def test_middleware_sets_client_and_scheme():
    client = TestClient(_limited_app())
    body = client.get(
        "/limited",
        headers={"X-Real-IP": CLIENT, "X-Forwarded-For": FORGED, "X-Forwarded-Proto": "https"},
    ).json()
    assert body == {"client": CLIENT, "scheme": "https"}
