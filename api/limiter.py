"""
api/limiter.py
Shared SlowAPI limiter instance, imported by main.py and individual routers.
Keeping it in its own module avoids circular imports.

Who gets a bucket (ADR-054 §4 and §17, rule 37):

- A request carrying an API key the limiter recognises is limited per key,
  times its `rate_limit_multiplier` (MON-98, ADR-029). Only a key held by a
  trusted server is ever an `api_keys` row. An identifier shipped inside the
  website or the app is public: it labels traffic for metrics and is never
  stored as a key, so a request carrying it is limited exactly as if it were
  absent. Were it a key, every install would share that key's one bucket.
- Every other request is limited per client address, taken only from the
  trusted proxy (`api/client_address.py`, #776).
- `/account/*` is limited per verified account in `api/account_auth.py`.

Public reads, the cacheable `GET` routes a reader's screens make, share one
per-address bucket of `PUBLIC_READ_PER_MINUTE`, sized from launch gate 6
(ADR-054 §15): 13 requests a second held for three hours with zero 429 to
readers, shared carrier addresses included. Readers behind one carrier
address open different screens, so the bucket is shared across those routes
rather than counted per route, and it holds the whole gate load arriving from
one address: 13 requests a second is 780 a minute, and 1,200 a minute (20 a
second) leaves 50% headroom, about 15 standard deviations above the mean of
13-a-second Poisson arrivals in one minute's window, while one address still
cannot take more than about 1.5 times the gate's whole load. Writes and
cost-bearing routes (`POST /search/`, `POST /verify/`, the bulk exports) keep
their own smaller per-route limits.
"""

from slowapi import Limiter
from starlette.requests import Request

from api.auth import API_KEY_HEADER, resolve_api_key
from api.client_address import client_address

GATE_6_REQUESTS_PER_SECOND = 13
PUBLIC_READ_PER_MINUTE = 1200
PUBLIC_READ_SCOPE = "public-read"


def rate_limit_key(request: Request) -> str:
    """Bucket keyed requests by API key id, anonymous requests by trusted client address.

    Only a key `resolve_api_key` recognises selects a key bucket; any other
    `X-API-Key` value, such as an identifier shipped in a client, falls through
    to the client address like a request without one.

    The key's rate_limit_multiplier is embedded in the returned string so
    `tiered_limit` below can read it back without a second cache lookup.
    """
    record = resolve_api_key(request.headers.get(API_KEY_HEADER))
    if record:
        return f"apikey:{record.id}:{record.rate_limit_multiplier}"
    return client_address(request)


def tiered_limit(base_per_minute: int):
    """Build a dynamic slowapi limit.

    Anonymous requests keep `base`; keyed requests get base * multiplier.
    """

    def _limit(key: str) -> str:
        if key.startswith("apikey:"):
            multiplier = int(key.rsplit(":", 1)[-1])
            return f"{base_per_minute * multiplier}/minute"
        return f"{base_per_minute}/minute"

    return _limit


limiter = Limiter(key_func=rate_limit_key, default_limits=[])


def public_read_limit():
    """The decorator for a public read: one bucket per address across all public reads.

    A keyed request gets `PUBLIC_READ_PER_MINUTE` times its multiplier, in its
    key's own bucket, as with `tiered_limit`.
    """
    return limiter.shared_limit(tiered_limit(PUBLIC_READ_PER_MINUTE), scope=PUBLIC_READ_SCOPE)
