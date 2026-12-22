"""
api/cache_headers.py
`Cache-Control` for every response: an explicit allowlist of cacheable public
reads, `private, no-store` for everything else (ADR-054 §2 step 2, #792).

The website never sends one request per visitor to this API, but a native app
would, and ADR-054 puts a Cloudflare proxy with a public edge cache in front of
it (#793). That cache must never hold anything that depends on who is asking,
so the rule is inverted from the old denylist: a response is public only if its
route is named below, and only when the request carries nothing that identifies
a caller. Every other response, including errors, writes, unknown routes and a
route added tomorrow, is `private, no-store`.

A test walks the OpenAPI schema and fails on a `GET` route that is in neither
`CACHEABLE_ROUTES` nor `NEVER_CACHED_ROUTES`, so adding a read forces a choice.

The values (ADR-041 §5's note records them with their reasons):

* `max-age=300` - a browser or the app's `URLCache` keeps a read five minutes.
  Nothing can purge a phone, so this stays short.
* `s-maxage=3600` - the edge keeps it an hour. Ingestion purges the edge by
  `Cache-Tag` (below) once #793 wires it; until then an hour is the whole cost.
* `stale-if-error=604800` - with the origin down, the edge may serve a public
  read up to seven days old, the same horizon as the iOS page store's offline
  promise (ADR-054 §1, §16). Private responses never get it (§15).

`/app/config` has its own, shorter policy: its remote switches (ADR-041 §5) must
reach phones within a minute, while an outage may still serve the last day's.

Allowlisted templates are matched on the request path (`api/route_templates.py`
says why the routing scope cannot be used), exact templates first,
so `/votes/latest` is never read as `/votes/{vote_id}`, and a `/v1` copy of a
route (#791) shares its original's entry. `NEVER_CACHED_ROUTES` is not consulted
at runtime, since anything off the allowlist is private: it holds the reason for
each read that is not cached, for the OpenAPI test.

A response is private, whatever its route, when it sets a cookie, carries
`X-RateLimit-*` or already says `private` or `no-store` (#814 review).

`Cache-Tag` names what a cached read depends on, in ADR-039's vocabulary
(`scripts/_cache_scope.py`): every public read carries `api` (the full purge,
which is what any scope ingestion cannot name falls back to), the data families
the route reads, and `vote:<id>` / `deputy:<id>` when the path names one.
Over-tagging is the safe direction, exactly as in ADR-039: a family tag on a
route that does not read it costs one extra miss, a missing one serves stale data.
"""

from __future__ import annotations

from dataclasses import dataclass

from starlette.requests import Request

from api.auth import API_KEY_HEADER
from api.route_templates import template_regex

PRIVATE_NO_STORE = "private, no-store"

VERSION_PREFIX = "/v1"

VOTES, SUMMARIES, DEPUTIES, POSITIONS, MARTS, AGENDA = (
    "votes",
    "summaries",
    "deputies",
    "positions",
    "marts",
    "agenda",
)
ALL_FAMILIES = (VOTES, SUMMARIES, DEPUTIES, POSITIONS, MARTS, AGENDA)
PURGE_ALL_TAG = "api"


@dataclass(frozen=True)
class CachePolicy:
    """How long an allowlisted public read may be kept, and where."""

    max_age: int
    s_maxage: int
    stale_if_error: int

    @property
    def header(self) -> str:
        return (
            f"public, max-age={self.max_age}, s-maxage={self.s_maxage}, "
            f"stale-if-error={self.stale_if_error}"
        )


CIVIC = CachePolicy(max_age=300, s_maxage=3600, stale_if_error=7 * 24 * 3600)
CONFIG = CachePolicy(max_age=60, s_maxage=60, stale_if_error=24 * 3600)


@dataclass(frozen=True)
class CacheableRoute:
    """An allowlisted read: its policy, the ADR-039 families it reads, and the
    query parameters that make a request personal (the reader's follows,
    VISION.md, ADR-054 §11), with any of which the response is private."""

    policy: CachePolicy
    families: tuple[str, ...]
    private_query: frozenset[str] = frozenset()


def _civic(*families: str, private_query: frozenset[str] = frozenset()) -> CacheableRoute:
    return CacheableRoute(CIVIC, families, private_query)


_EVERYTHING = ALL_FAMILIES
_FOLLOWS = frozenset({"deputy_id", "deputies", "theme"})

CACHEABLE_ROUTES: dict[str, CacheableRoute] = {
    "/agenda": _civic(AGENDA, VOTES),
    "/app/config": CacheableRoute(CONFIG, ()),
    "/circonscriptions/abroad": _civic(DEPUTIES),
    "/departments/{code}": _civic(*_EVERYTHING),
    "/deputies/": _civic(DEPUTIES, MARTS),
    "/deputies/scorecard.csv": _civic(DEPUTIES, MARTS, POSITIONS, VOTES),
    "/deputies/scorecards": _civic(DEPUTIES, MARTS, POSITIONS, VOTES),
    "/deputies/stats": _civic(DEPUTIES, MARTS, POSITIONS, VOTES),
    "/deputies/{deputy_id}": _civic(*_EVERYTHING),
    "/deputies/{deputy_id}/alignment": _civic(DEPUTIES, MARTS, POSITIONS, VOTES),
    "/deputies/{deputy_id}/dissident-votes": _civic(*_EVERYTHING),
    "/deputies/{deputy_id}/diverging-votes": _civic(*_EVERYTHING),
    "/deputies/{deputy_id}/scorecard": _civic(DEPUTIES, MARTS, POSITIONS, VOTES),
    "/deputies/{deputy_id}/votes": _civic(*_EVERYTHING),
    "/deputies/{deputy_id}/votes.csv": _civic(*_EVERYTHING),
    "/election/2027": _civic(*_EVERYTHING),
    "/feed": _civic(*_EVERYTHING, private_query=_FOLLOWS),
    "/feed/week": _civic(*_EVERYTHING, private_query=_FOLLOWS),
    "/groups": _civic(*_EVERYTHING),
    "/groups/{slug}": _civic(*_EVERYTHING),
    "/lois": _civic(*_EVERYTHING),
    "/lois/{dossier_uid}": _civic(*_EVERYTHING),
    "/lois/{dossier_uid}/amendements": _civic(*_EVERYTHING),
    "/quiz/questions": _civic(*_EVERYTHING),
    "/quiz/weekly": _civic(*_EVERYTHING),
    "/themes/{slug}": _civic(*_EVERYTHING),
    "/votes/": _civic(*_EVERYTHING),
    "/votes/latest": _civic(*_EVERYTHING),
    "/votes/{vote_id}": _civic(*_EVERYTHING),
    "/votes/{vote_id}/positions.csv": _civic(VOTES, POSITIONS, DEPUTIES),
}

NEVER_CACHED_ROUTES: dict[str, str] = {
    "/account/bookmarks": "per-account",
    "/account/export": "per-account",
    "/account/follows/deputies": "per-account",
    "/account/follows/themes": "per-account",
    "/account/me": "per-account",
    "/account/preferences": "per-account",
    "/health": "live state; a cached copy would hide an outage",
    "/health/freshness": "live state; a copy older than a threshold would hide a stale signal",
    "/keys/usage": "per-key",
    "/quiz/share/{share_id}": "one reader's shared result, reachable only by its link",
    "/search/share/{share_id}": "a chat answer (VISION.md): /search is never cached",
    "/verify/{verification_id}": "a verify answer: /verify is never cached",
}

IDENTIFYING_HEADERS = ("cookie", "authorization", API_KEY_HEADER.lower())


_PARAMETRISED = [
    (template_regex(t, VERSION_PREFIX), entry) for t, entry in CACHEABLE_ROUTES.items() if "{" in t
]


def match_allowlist(path: str) -> tuple[CacheableRoute, dict[str, str]] | None:
    """The allowlist entry for a request path (with or without `/v1`) and its path parameters."""
    unversioned = path[len(VERSION_PREFIX) :] if path.startswith(VERSION_PREFIX + "/") else path
    entry = CACHEABLE_ROUTES.get(unversioned)
    if entry is not None and "{" not in unversioned:
        return entry, {}
    for pattern, candidate in _PARAMETRISED:
        match = pattern.match(path)
        if match:
            return candidate, match.groupdict()
    return None


def _is_identified(request: Request) -> bool:
    return any(request.headers.get(name) for name in IDENTIFYING_HEADERS)


def _is_personal_response(response_headers) -> bool:
    """A response that sets a cookie, carries a caller's rate-limit headers, or
    whose handler already chose `private` or `no-store`."""
    names = {name.lower() for name in response_headers.keys()}
    if "set-cookie" in names or any(name.startswith("x-ratelimit-") for name in names):
        return True
    directives = {d.strip().lower() for d in response_headers.get("cache-control", "").split(",")}
    return bool(directives & {"private", "no-store"})


def cacheable_route(
    request: Request, status_code: int, response_headers
) -> tuple[CacheableRoute, dict[str, str]] | None:
    """The allowlist entry this response may be cached under, or None if it is private."""
    if request.method != "GET" or not 200 <= status_code < 300:
        return None
    if _is_identified(request):
        return None
    matched = match_allowlist(request.url.path)
    if matched is None:
        return None
    entry, _ = matched
    if entry.private_query & set(request.query_params.keys()):
        return None
    if _is_personal_response(response_headers):
        return None
    return matched


def cache_tags(entry: CacheableRoute, params: dict[str, str]) -> str:
    tags = [PURGE_ALL_TAG, *entry.families]
    if "vote_id" in params:
        tags.append(f"vote:{params['vote_id']}")
    if "deputy_id" in params:
        tags.append(f"deputy:{params['deputy_id']}")
    return ",".join(tags)


async def add_cache_control(request: Request, call_next):
    """HTTP middleware: the allowlist's policy on public reads, `private, no-store` on the rest.

    The allowlist is the only place a response can become public: a handler's
    `public` is overwritten, while its `private` or `no-store` is kept as
    `private, no-store`, and so is any response that sets a cookie.
    """
    response = await call_next(request)
    matched = cacheable_route(request, response.status_code, response.headers)
    if matched is None:
        response.headers["Cache-Control"] = PRIVATE_NO_STORE
        if "cache-tag" in response.headers:
            del response.headers["Cache-Tag"]
        return response
    entry, params = matched
    response.headers["Cache-Control"] = entry.policy.header
    response.headers["Cache-Tag"] = cache_tags(entry, params)
    return response
