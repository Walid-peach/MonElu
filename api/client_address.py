"""
api/client_address.py
The client address the API acts on, taken only from a proxy it trusts (ADR-054 §2, #776).

Railway publishes no fixed range for the edge that connects to the container,
so the TCP peer cannot tell a proxy from a client. Railway's edge instead sets
`X-Real-IP` to the address it accepted the connection from. That header is the
trusted hop; `X-Forwarded-For` and `Forwarded` are never read, because a caller
writes their left part.

Headers are trusted only on the one ingress path known to pass through that
edge: a Railway deployment (`RAILWAY_SERVICE_ID`, which Railway injects) with no
TCP proxy (`RAILWAY_TCP_PROXY_PORT`, which Railway injects when one exists,
since a TCP proxy hands a caller's raw headers to the container). Anywhere
else, such as `docker run` or a local uvicorn, the client is the TCP peer and
the scheme is the one the connection used.

Once Cloudflare proxies the API domain (#793), the address Railway's edge sees
is a Cloudflare one. Only then is `CF-Connecting-IP` read, because only a
connection from Cloudflare's published ranges can have set it.

Uvicorn runs with `--no-proxy-headers`, so `TrustedClientMiddleware` is the one
place that rewrites the request's client and scheme.
"""

import ipaddress
import logging
import os

from starlette.requests import Request
from starlette.types import ASGIApp, Receive, Scope, Send

RAILWAY_CLIENT_HEADER = "x-real-ip"
CLOUDFLARE_CLIENT_HEADER = "cf-connecting-ip"
FORWARDED_PROTO_HEADER = "x-forwarded-proto"
RAILWAY_DEPLOYMENT_VARIABLE = "RAILWAY_SERVICE_ID"
RAILWAY_TCP_PROXY_VARIABLE = "RAILWAY_TCP_PROXY_PORT"

logger = logging.getLogger(__name__)

CLOUDFLARE_NETWORKS = tuple(
    ipaddress.ip_network(cidr)
    for cidr in (
        "173.245.48.0/20",
        "103.21.244.0/22",
        "103.22.200.0/22",
        "103.31.4.0/22",
        "141.101.64.0/18",
        "108.162.192.0/18",
        "190.93.240.0/20",
        "188.114.96.0/20",
        "197.234.240.0/22",
        "198.41.128.0/17",
        "162.158.0.0/15",
        "104.16.0.0/13",
        "104.24.0.0/14",
        "172.64.0.0/13",
        "131.0.72.0/22",
        "2400:cb00::/32",
        "2606:4700::/32",
        "2803:f800::/32",
        "2405:b500::/32",
        "2405:8100::/32",
        "2a06:98c0::/29",
        "2c0f:f248::/32",
    )
)


def _parse(value: str | None) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    """One bare address, IPv4-mapped IPv6 folded to IPv4; anything else is None."""
    if not value:
        return None
    try:
        address = ipaddress.ip_address(value.strip())
    except ValueError:
        return None
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
        return address.ipv4_mapped
    return address


def is_cloudflare(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """Whether the address is in Cloudflare's published ranges (cloudflare.com/ips)."""
    return any(address in network for network in CLOUDFLARE_NETWORKS)


def proxy_headers_trusted() -> bool:
    """Whether this process only receives requests through Railway's HTTP edge."""
    return bool(os.environ.get(RAILWAY_DEPLOYMENT_VARIABLE)) and not os.environ.get(
        RAILWAY_TCP_PROXY_VARIABLE
    )


def resolve_client_address(headers: dict[str, str], peer: str | None, trusted: bool) -> str | None:
    """The client address from lower-cased request headers and the TCP peer.

    Untrusted ingress always gets the peer. On trusted ingress, Railway's
    `X-Real-IP` wins over the peer, and Cloudflare's `CF-Connecting-IP` wins
    over Railway's only when Railway saw a Cloudflare address. A missing or
    malformed header falls back one hop, never forward to a caller's header.
    """
    if not trusted:
        return peer
    edge = _parse(headers.get(RAILWAY_CLIENT_HEADER))
    if edge is None:
        return peer
    if is_cloudflare(edge):
        visitor = _parse(headers.get(CLOUDFLARE_CLIENT_HEADER))
        if visitor is not None:
            return str(visitor)
    return str(edge)


def _scope_headers(scope: Scope) -> dict[str, str]:
    """The scope's headers as lower-cased names, keeping the last of each."""
    return {
        name.decode("latin-1").lower(): value.decode("latin-1") for name, value in scope["headers"]
    }


def client_address(request: Request) -> str:
    """The trusted client address of a request, the key anonymous rate limits use."""
    peer = request.client.host if request.client else None
    headers = _scope_headers(request.scope)
    return resolve_client_address(headers, peer, proxy_headers_trusted()) or "127.0.0.1"


class TrustedClientMiddleware:
    """Set the request's client and scheme from the trusted proxy only.

    The client becomes `resolve_client_address`'s answer. On trusted ingress
    the scheme follows Railway's `X-Forwarded-Proto`, which only ever changes
    how the API writes its own URLs, such as a trailing-slash redirect.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        if os.environ.get(RAILWAY_DEPLOYMENT_VARIABLE) and not proxy_headers_trusted():
            logger.error(
                "A TCP proxy reaches this Railway service: proxy headers are ignored, "
                "so every client is keyed on the TCP peer (#776)."
            )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in ("http", "websocket"):
            trusted = proxy_headers_trusted()
            headers = _scope_headers(scope)
            peer = scope.get("client")
            address = resolve_client_address(headers, peer[0] if peer else None, trusted)
            if address is not None:
                scope["client"] = (address, peer[1] if peer else 0)
            if not trusted:
                await self.app(scope, receive, send)
                return
            proto = headers.get(FORWARDED_PROTO_HEADER, "").strip().lower()
            if scope["type"] == "http" and proto in ("http", "https"):
                scope["scheme"] = proto
        await self.app(scope, receive, send)
