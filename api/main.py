"""
api/main.py
FastAPI application entry point for MonÉlu.
"""

import logging
import os
import threading
import time
import traceback
from contextlib import asynccontextmanager
from datetime import UTC, datetime

import psycopg2.errors
import sentry_sdk
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.routing import APIRoute
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from starlette.requests import Request

from api.config import frontend_base_url, is_placeholder

load_dotenv()

logger = logging.getLogger(__name__)


def _traces_sample_rate() -> float:
    raw = os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.1")
    try:
        return float(raw)
    except ValueError:
        logger.warning(
            "⚠️  SENTRY_TRACES_SAMPLE_RATE=%r is not a valid float — defaulting to 0.1", raw
        )
        return 0.1


_SENTRY_PRIVATE_REQUEST_KEYS = ("data", "query_string", "cookies")


def _drop_private_request_data(event, _hint):
    request = event.get("request")
    if not request:
        return event
    for key in _SENTRY_PRIVATE_REQUEST_KEYS:
        request.pop(key, None)
    if request.get("url"):
        request["url"] = request["url"].split("?", 1)[0]
    return event


_SENTRY_PRIVATE_SPAN_ATTRIBUTES = (
    "http.query",
    "url.query",
    "http.fragment",
    "url.fragment",
    "http.request.body.data",
    "client.address",
)
_SENTRY_PRIVATE_SPAN_PREFIXES = ("user.", "http.request.header.cookie")
_SENTRY_URL_ATTRIBUTES = ("url.full", "http.url")


def _drop_private_span_attributes(span, _hint):
    attributes = span.get("attributes")
    if not attributes:
        return span
    for key in list(attributes):
        if key in _SENTRY_PRIVATE_SPAN_ATTRIBUTES or key.startswith(_SENTRY_PRIVATE_SPAN_PREFIXES):
            del attributes[key]
    for key in _SENTRY_URL_ATTRIBUTES:
        if isinstance(attributes.get(key), str):
            attributes[key] = attributes[key].split("?", 1)[0].split("#", 1)[0]
    return span


_SENTRY_IP_HEADER_TERMS = ["forwarded", "-ip", "remote-", "via", "-user"]


sentry_sdk.init(
    dsn=os.getenv("SENTRY_DSN"),
    environment=os.getenv("SENTRY_ENVIRONMENT", "production"),
    traces_sample_rate=_traces_sample_rate(),
    max_request_body_size="never",
    data_collection={
        "user_info": False,
        "cookies": {"mode": "off"},
        "http_headers": {"request": {"mode": "denylist", "terms": _SENTRY_IP_HEADER_TERMS}},
        "http_bodies": [],
        "url_query_params": {"mode": "off"},
        "graphql": {"document": False, "variables": False},
        "gen_ai": {"inputs": False, "outputs": False},
        "mcp": {"inputs": False, "outputs": False},
        "database_query_data": False,
        "queues": False,
        "stack_frame_variables": False,
    },
    before_send=_drop_private_request_data,
    before_send_span=_drop_private_span_attributes,
)


class _DropQueryString(logging.Filter):
    """Keeps query strings out of uvicorn's access log.

    GET /feed carries the followed deputies and themes as query parameters,
    and each access log line also names the client IP; together they would
    keep a list of followed deputies next to an address in the Railway logs.
    The method, the path and the status stay, which is what the log is for.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if isinstance(args, tuple) and len(args) == 5 and isinstance(args[2], str):
            record.args = (args[0], args[1], args[2].split("?", 1)[0], args[3], args[4])
        return True


logging.getLogger("uvicorn.access").addFilter(_DropQueryString())


def _warn_if_placeholder(var: str, value: str | None, *, context: str = "RAG features") -> None:
    if is_placeholder(value):
        logger.warning("⚠️  %s is not set or looks like a placeholder — %s may fail", var, context)


_warn_if_placeholder("OPENAI_API_KEY", os.getenv("OPENAI_API_KEY"))
_warn_if_placeholder("GROQ_API_KEY", os.getenv("GROQ_API_KEY"))
_warn_if_placeholder("DATABASE_URL", os.getenv("DATABASE_URL"), context="the API")

from starlette.concurrency import run_in_threadpool  # noqa: E402

from api import freshness, groq_health  # noqa: E402
from api.auth import API_KEY_HEADER, record_usage, resolve_api_key  # noqa: E402
from api.cache_headers import PRIVATE_NO_STORE, add_cache_control  # noqa: E402
from api.client_address import TrustedClientMiddleware  # noqa: E402
from api.db import (  # noqa: E402
    POOL_WAIT_SECONDS,
    DatabaseBusy,
    close_account_pool,
    close_pool,
    get_conn,
    init_account_pool,
    init_pool,
)
from api.limiter import limiter  # noqa: E402
from api.route_templates import route_template  # noqa: E402
from api.versioning import VersionPrefixMiddleware  # noqa: E402
from rag.chain.sql_router import warm_pool as _warm_sql_pool  # noqa: E402


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_pool()
    init_account_pool()
    _warm_sql_pool()
    yield
    close_account_pool()
    close_pool()


API_DESCRIPTION = """\
The complete voting record of every deputy in the French Assemblée nationale,
17th legislature (elected 2024-07-07). Data comes from the Assemblée's own open
data exports, is refreshed every weekday morning, and is served here as JSON.

**Data horizon.** Production holds scrutins from **2025-07-01** onward, not from
the start of the legislature. A question about an earlier vote has no answer in
this dataset - say so rather than inferring one. Deputy profiles cover all 577
seats regardless of that horizon.

**`position` has four values, and two of them are not the same thing.**
`pour`, `contre`, `abstention`, and `nonVotant`. An `abstention` is a formal,
deliberate abstention cast in the chamber. A `nonVotant` did not cast anything
on that scrutin. Never report a `nonVotant` as an abstention, and never add the
two together.

**`presence_rate` counts `nonVotant` as present, and you cannot recompute it
from the response.** Its numerator is every recorded position including
`nonVotant`; its denominator is the number of scrutins held while that deputy
sat (every legislature-17 seat they held, each from the day they took it up),
which is not returned by any endpoint. In particular it is
*not* `present_votes / total_votes`: `present_votes` uses the opposite
convention and excludes `nonVotant`. Quote `presence_rate` as published rather
than deriving your own.

A deputy who sat only before the data horizon has an
empty denominator, and `presence_rate` is then `0` by convention rather than a
real 0% - check `mandate_end` before reporting a zero as absenteeism. The
Présidente de l'Assemblée sits at 100% by design; she appears on every scrutin.

For participation in the votes that matter most politically, prefer
`solennel_participation_rate`; for spread across sitting days,
`voting_days_rate`.

**Pagination.** `offset` is capped at 2000 on `/deputies` and `/votes` (not on
`/themes/{slug}`). To walk past that ceiling on `/votes`, page with the opaque
`next_cursor` returned by each response (`?before=<cursor>`), which has no depth
limit; `/deputies` has no cursor, but 577 seats fit inside the ceiling anyway.

**Versioned paths.** Every route below also answers under `/v1`, identically
(`/v1/deputies` is `/deputies`); `/health`, `/docs`, `/redoc` and
`/openapi.json` stay unversioned.

**Rates are 0-1 floats, not percentages.** `0.87` means 87%.

Methodology, definitions and known caveats: __FRONTEND__/methodologie
Data licence: Licence Ouverte / Open Licence 2.0 (Etalab 2.0), attribution required.
"""

OPENAPI_TAGS = [
    {
        "name": "Deputies",
        "description": (
            "Deputy profiles, voting records and computed scorecards. Start here to "
            "answer anything about one named person."
        ),
    },
    {
        "name": "Votes",
        "description": (
            "Scrutins (recorded votes): outcome, tallies, plain-French summary, and "
            "the per-deputy breakdown. Start here to answer anything about one bill "
            "or one vote."
        ),
    },
    {
        "name": "Lois",
        "description": (
            "Bills (dossiers législatifs): where one stands, from deposit to "
            "promulgation, with its headline scrutins attached. Only bills with at "
            "least one scrutin have a page; the AN linked scrutins to bills only from "
            "March 2026, so older stages carry no vote."
        ),
    },
    {
        "name": "Groups",
        "description": (
            "Parliamentary groups: roster, cohesion, and the votes that split the "
            "group hardest. Group membership is the deputy's current group only."
        ),
    },
    {
        "name": "Departments",
        "description": "Deputies by département, with local aggregates and split votes.",
    },
    {
        "name": "Circonscriptions",
        "description": (
            "Which circonscription a point is in, and its sitting deputy. Send coordinates "
            "the client geocoded itself, never an address; near a boundary every possible "
            "seat is returned rather than a guess."
        ),
    },
    {
        "name": "Themes",
        "description": (
            "Votes grouped by policy theme, with per-group positioning. Themes are "
            "assigned by MonÉlu, not by the Assemblée."
        ),
    },
    {
        "name": "Agenda",
        "description": (
            "Upcoming séance publique sittings. Forward-looking and volatile - items "
            "are cancelled and rescheduled routinely."
        ),
    },
    {
        "name": "Election",
        "description": (
            "The legislature's record ahead of the 2027 presidential election (ADR-049): "
            "headline figures, the closest whole-text and motion scrutins, and each "
            "group's majority position on them. Facts only, nothing about candidates."
        ),
    },
    {
        "name": "Feed",
        "description": (
            "The iPhone app's Accueil: ready-to-show cards for a followed deputy and "
            "themes, one ISO week at a time (ADR-042). Follows are query parameters, "
            "never stored."
        ),
    },
    {
        "name": "Search",
        "description": (
            "Natural-language question answering over the corpus (RAG). Costs an LLM "
            "call; prefer the structured endpoints when the question maps onto one."
        ),
    },
    {
        "name": "Verify",
        "description": "Fact-check a claim about how a deputy voted, with citations.",
    },
    {
        "name": "Quiz",
        "description": (
            'The "which deputy votes like you" questionnaire and its stateless '
            "matching. Question content is curated, not derived from the database."
        ),
    },
    {
        "name": "API Keys",
        "description": "Usage accounting for an issued API key.",
    },
    {
        "name": "Feedback",
        "description": "User-submitted feedback sinks. Write-only.",
    },
    {
        "name": "Install events",
        "description": (
            "Daily totals for the web app install flow (#598, ADR-041 §2 trigger). "
            "Write-only; nothing about the caller is stored."
        ),
    },
    {
        "name": "Account",
        "description": (
            "The signed-in caller's own account (ADR-040): profile, followed deputies "
            "and themes, bookmarked votes, notification preferences (stored only - "
            "nothing is ever sent), data export and deletion. Requires a Supabase "
            "access token as a bearer; not needed for any public data, which stays "
            "anonymous."
        ),
    },
    {
        "name": "App",
        "description": (
            "Launch configuration for the MonÉlu mobile app (ADR-041): minimum supported "
            "version, remote feature switches, data horizon and caveat texts. Public and "
            "anonymous."
        ),
    },
    {
        "name": "Health",
        "description": (
            "Service status and data freshness. Check this before trusting a stale answer."
        ),
    },
]


def _operation_id(route: APIRoute) -> str:
    """Name each operation after its handler, in camelCase (ADR-041 §5, #438).

    FastAPI's default joins the handler name, path and method
    (`list_deputies_deputies__get`), and generated clients - the iOS app's Swift
    OpenAPI Generator, ChatGPT Actions, MCP bridges - expose that string as the
    method name. Handler names are unique across the API, and
    tests/unit/test_operation_ids.py keeps them so: renaming a handler is now an
    API change for any generated client.
    """
    head, *rest = route.name.split("_")
    return head + "".join(part.capitalize() for part in rest)


app = FastAPI(
    title="MonÉlu API",
    description=API_DESCRIPTION.replace("__FRONTEND__", frontend_base_url()),
    version="0.1.0",
    openapi_tags=OPENAPI_TAGS,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    generate_unique_id_function=_operation_id,
)

app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)
app.add_middleware(TrustedClientMiddleware)


async def _rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """Return a clear 429 JSON response with Retry-After and rate-limit headers."""
    limit_item = exc.limit.limit
    retry_after = limit_item.GRANULARITY.seconds * (limit_item.multiples or 1)

    response = JSONResponse(
        status_code=429,
        content={
            "error": "Too Many Requests",
            "detail": f"Rate limit exceeded: {exc.detail}. Retry after {retry_after} seconds.",
        },
        headers={"Retry-After": str(retry_after)},
    )
    if hasattr(request.state, "view_rate_limit"):
        response = request.app.state.limiter._inject_headers(
            response, request.state.view_rate_limit
        )
    return response


app.add_exception_handler(RateLimitExceeded, _rate_limit_handler)


async def _database_busy_handler(request: Request, exc: DatabaseBusy) -> JSONResponse:
    """Answer 503 with `Retry-After` when no database connection came free in time (#775)."""
    logger.warning("Database pool busy on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=503,
        content={
            "error": "Service Unavailable",
            "detail": "Service temporairement indisponible. Réessayez dans quelques secondes.",
        },
        headers={"Retry-After": str(max(1, round(POOL_WAIT_SECONDS)))},
    )


app.add_exception_handler(DatabaseBusy, _database_busy_handler)


async def _unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "Unhandled exception on %s %s\n%s",
        request.method,
        request.url.path,
        traceback.format_exc(),
    )
    sentry_sdk.capture_exception(exc)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "status": 500},
        headers={"Cache-Control": PRIVATE_NO_STORE},
    )


app.add_exception_handler(Exception, _unhandled_exception_handler)


@app.middleware("http")
async def _log_api_key_usage(request: Request, call_next):
    response = await call_next(request)
    record = await run_in_threadpool(resolve_api_key, request.headers.get(API_KEY_HEADER))
    if record:
        await run_in_threadpool(record_usage, record.id, route_template(request))
    return response


app.middleware("http")(add_cache_control)


ALLOWED_ORIGINS = [o for o in os.getenv("CORS_ORIGINS", "").split(",") if o]
if not ALLOWED_ORIGINS:
    logger.warning(
        "⚠️  CORS_ORIGINS is not set — the allowlist is empty and ALL cross-origin "
        "requests will be blocked. Set CORS_ORIGINS (e.g. '*' or a comma-separated list)."
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.add_middleware(VersionPrefixMiddleware)
app.add_middleware(GZipMiddleware, minimum_size=1000)

from api.routers import (  # noqa: E402
    account,
    agenda,
    app_config,
    circonscriptions,
    departments,
    deputies,
    election,
    feed,
    feedback,
    groups,
    install_events,
    keys,
    lois,
    quiz,
    themes,
    votes,
)
from api.routers.search import router as search_router  # noqa: E402
from api.routers.verify import router as verify_router  # noqa: E402

app.include_router(deputies.router, prefix="/deputies", tags=["Deputies"])
app.include_router(departments.router, prefix="/departments", tags=["Departments"])
app.include_router(circonscriptions.router, prefix="/circonscriptions", tags=["Circonscriptions"])
app.include_router(groups.router, prefix="/groups", tags=["Groups"])
app.include_router(themes.router, prefix="/themes", tags=["Themes"])
app.include_router(quiz.router, prefix="/quiz", tags=["Quiz"])
app.include_router(votes.router, prefix="/votes", tags=["Votes"])
app.include_router(lois.router, prefix="/lois", tags=["Lois"])
app.include_router(search_router, prefix="/search", tags=["Search"])
app.include_router(verify_router, prefix="/verify", tags=["Verify"])
app.include_router(keys.router, prefix="/keys", tags=["API Keys"])
app.include_router(feedback.router, prefix="/feedback", tags=["Feedback"])
app.include_router(install_events.router, prefix="/install-events", tags=["Install events"])
app.include_router(agenda.router, prefix="/agenda", tags=["Agenda"])
app.include_router(feed.router, prefix="/feed", tags=["Feed"])
app.include_router(election.router, prefix="/election", tags=["Election"])
app.include_router(account.router, prefix="/account", tags=["Account"])
app.include_router(app_config.router, prefix="/app", tags=["App"])


_STATS_TTL_SECONDS = 60.0
_DB_SIZE_WARN_MB = 400
_stats_lock = threading.Lock()
_stats_cache: dict | None = None
_stats_cached_at = 0.0


def _get_db_stats() -> dict:
    """Return counts, last ingestion, and mart row counts; raises if the DB is down.

    Keys: deputies, votes, positions, last_ingestion, mart_scorecards,
    mart_vote_summaries (mart keys are None when the marts are absent), and
    rag_staging_chunks (None unless document_chunks_staging exists).
    """
    global _stats_cache, _stats_cached_at
    with _stats_lock:
        if _stats_cache is not None and time.monotonic() - _stats_cached_at < _STATS_TTL_SECONDS:
            return _stats_cache

    stats: dict = {"mart_scorecards": None, "mart_vote_summaries": None, "rag_staging_chunks": None}
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM deputies)        AS deputies,
                    (SELECT COUNT(*) FROM votes)           AS votes,
                    (SELECT COUNT(*) FROM vote_positions)  AS positions,
                    (SELECT MAX(voted_at) FROM votes)      AS last_vote,
                    pg_database_size(current_database())   AS db_size_bytes
                """
            )
            row = cur.fetchone()
            stats.update(
                {
                    "deputies": row["deputies"],
                    "votes": row["votes"],
                    "positions": row["positions"],
                    "last_ingestion": row["last_vote"].isoformat() if row["last_vote"] else None,
                    "db_size_mb": round(row["db_size_bytes"] / (1024 * 1024), 1),
                }
            )
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM analytics_marts.mart_deputy_scorecard")
                stats["mart_scorecards"] = cur.fetchone()["count"]
                cur.execute("SELECT COUNT(*) FROM analytics_marts.mart_vote_summary")
                stats["mart_vote_summaries"] = cur.fetchone()["count"]
        except psycopg2.errors.UndefinedTable:
            conn.rollback()
        except Exception as exc:
            conn.rollback()
            logger.warning("Stats mart check error: %s", exc)

        try:
            with conn.cursor() as cur:
                cur.execute("SELECT to_regclass('public.document_chunks_staging') AS oid")
                if cur.fetchone()["oid"] is not None:
                    cur.execute("SELECT COUNT(*) AS total FROM document_chunks_staging")
                    stats["rag_staging_chunks"] = cur.fetchone()["total"]
        except Exception as exc:
            conn.rollback()
            logger.warning("Stats staging check error: %s", exc)

    with _stats_lock:
        _stats_cache = stats
        _stats_cached_at = time.monotonic()
    return stats


@app.get("/", include_in_schema=False)
def landing() -> RedirectResponse:
    return RedirectResponse(url=frontend_base_url(), status_code=307)


@app.get(
    "/health",
    tags=["Health"],
    summary="Service health, record counts, and data freshness",
)
def health() -> JSONResponse:
    """Liveness plus the numbers that say whether the data behind it is current.

    `last_ingestion` is the date of the most recent scrutin in the database
    (`MAX(voted_at)`), not the clock time of the last pipeline run - the honest
    answer to "how fresh is this data" rather than "when did the job last
    succeed". So it moves when the Assemblée sits, and a recess legitimately
    stalls it for weeks; the cron-death signal is dbt source freshness over
    `deputies.ingested_at`, not this field. Two consumers depend on the
    distinction: the frontend's freshness badge prints it, and its cache tag
    rides the `votes` invalidation scope for exactly this reason (GH #353).

    `services.dbt_marts` reports `degraded` when the analytics layer is missing.
    The API stays up in that state, but the scorecard, alignment and vote-summary
    endpoints return 503 and the group and department pages serve null rates.

    `rag_staging_chunks` is normally `null`. A number means the RAG index's
    staging table exists: either a rebuild is running right now, or one was
    killed mid-flight and left a second copy of the vectors behind. It clears
    on the next successful rebuild.

    `groq` comes from a probe of Groq's model catalog, cached for 10 minutes: `ok`
    means the key is accepted and every configured model is still served;
    `failing` means the key was rejected or a model was decommissioned, so chat
    and fact-check are down; `degraded` means no usable key is configured;
    `unknown` means the probe itself could not reach Groq, and does not change
    `status`. `groq_detail` says why whenever `groq` is not `ok`.

    Returns 200 when every service is ok and 207 when one is degraded; the body
    has the same shape either way.
    """
    services: dict[str, str] = {}
    stats: dict = {}
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        services["db"] = "ok"
        stats = _get_db_stats()
        services["dbt_marts"] = "ok" if stats["mart_scorecards"] is not None else "degraded"
    except Exception as exc:
        logger.error("Health check DB error: %s", exc)
        services["db"] = "degraded"
        services["dbt_marts"] = "degraded"

    services["openai"] = "degraded" if is_placeholder(os.getenv("OPENAI_API_KEY")) else "ok"
    groq_key = os.getenv("GROQ_API_KEY")
    if is_placeholder(groq_key):
        services["groq"], groq_detail = "degraded", "GROQ_API_KEY is missing or a placeholder"
    else:
        services["groq"], groq_detail = groq_health.groq_status(groq_key)

    all_ok = all(
        v == "ok" or (k == "groq" and v == groq_health.UNKNOWN)
        for k, v in services.items()
        if k != "dbt_marts"
    )

    body: dict = {"status": "ok" if all_ok else "degraded", **services, "groq_detail": groq_detail}
    if services["db"] == "ok":
        body.update(
            {
                "last_ingestion": stats["last_ingestion"],
                "deputies": stats["deputies"],
                "votes": stats["votes"],
                "positions": stats["positions"],
                "db_size_mb": stats["db_size_mb"],
                "db_size_warning": stats["db_size_mb"] >= _DB_SIZE_WARN_MB,
                "rag_staging_chunks": stats["rag_staging_chunks"],
            }
        )
    if services["dbt_marts"] == "ok":
        body.update(
            {
                "mart_scorecards": stats["mart_scorecards"],
                "mart_vote_summaries": stats["mart_vote_summaries"],
            }
        )

    return JSONResponse(content=body, status_code=200 if all_ok else 207)


@app.get(
    "/health/freshness",
    tags=["Health"],
    summary="Three freshness signals for the external checker",
)
def health_freshness() -> JSONResponse:
    """Whether the pipeline, the publication and the parliamentary record are current.

    The external checker (ADR-054 layer 10) reads this address. `signals` holds
    `pipeline_run` (the last finished ingestion run), `publication` (the last
    approved publication) and `latest_vote` (the latest scrutin). Each carries
    its `status`, the `source` it was read from, its moment `at`, the oldest
    moment it accepts (`required_since`) and its `threshold` in words.

    A signal is `ok`, `stale` (older than its threshold), `missing` (no row to
    read) or, for `latest_vote` only, `recess` (stale during the summer break,
    which is expected). Returns 200 when every signal is `ok` or `recess`, 503
    with `status: stale` otherwise, and 503 with `status: unavailable` when the
    database cannot be read. It is never cached and carries no personal data.
    """
    try:
        with get_conn() as conn:
            moments = freshness.read_moments(conn)
    except Exception as exc:
        logger.error("Freshness check DB error: %s", exc)
        return JSONResponse(content={"status": "unavailable", "signals": None}, status_code=503)
    body = freshness.evaluate(moments, datetime.now(UTC))
    return JSONResponse(content=body, status_code=200 if body["status"] == freshness.OK else 503)
