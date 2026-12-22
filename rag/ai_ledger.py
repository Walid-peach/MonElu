"""The AI spend ledger: the absolute $10 monthly ceiling (ADR-054 §8, rule 39, #802).

Every model call MonÉlu makes, chat, verify, summaries, embeddings and any
script, goes through a metered client from this module, and this module is the
only place that builds a Groq or OpenAI client (`tests/unit/test_ai_ledger_lint.py`
fails on any other).

A call is one row of `ai_spend_calls` (migration 027):

1. Before the request is sent, the call reserves its maximum cost in the month's
   `ai_spend_months` row, in one statement. The statement adds the reservation
   only while reserved plus spent plus it stays at or under the ceiling, and the
   row's CHECK constraint holds the same bound, so concurrent callers can never
   overshoot it: the row lock orders them, and the last one to fit is the last
   one served. A call that does not fit is refused before it is made, with
   `AISpendRefused`, and counted in `ai_spend_refusals`.
2. After the response, the call settles its real cost from the provider's
   `usage`, and the reservation is released. A request the provider refused
   before running it (401, 403, 404, 413, 429) settles at zero. Any other
   failure, a timeout included, may have been billed, so it is charged at its
   maximum (`charged_max`), and so is a response whose usage is missing or
   incomplete: an unknown cost never counts as zero.
3. A reservation whose process died stays counted at its maximum. It is never
   released by age: `sweep` moves it to `charged_max` at its maximum, and only
   `reconcile`, from a complete provider usage record for its request id,
   lowers it.

The maximum is a strict upper bound. Groq and OpenAI tokenizers are byte-level
BPE, so a prompt never has more tokens than its UTF-8 bytes; the bound adds the
chat template's overhead and takes `max_tokens` for the output, which Groq
counts reasoning tokens against. A call without `max_tokens`, a streamed call
or a model without a price is refused, because nothing would bound it.

Costs are integers in micro-dollars: a price in dollars per million tokens is
the same number in micro-dollars per token.

The ledger needs the database. When it cannot be reached the call is refused,
never sent unmetered.

    python -m rag.ai_ledger status
    python -m rag.ai_ledger sweep
    python -m rag.ai_ledger reconcile usage.jsonl
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import threading
import time
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import ROUND_CEILING, Decimal
from types import SimpleNamespace

import psycopg2
import psycopg2.pool

log = logging.getLogger(__name__)

MONTHLY_CEILING_MICROS = 10_000_000
ABANDONED_AFTER_SECONDS = 900
LONGEST_CALL_TIMEOUT_SECONDS = 120.0
UNAVAILABLE_RETRY_AFTER_SECONDS = 30
PROMPT_OVERHEAD_TOKENS = 1024
MESSAGE_OVERHEAD_TOKENS = 16
EMBEDDING_INPUT_OVERHEAD_TOKENS = 8
NO_CHARGE_STATUSES = frozenset({401, 403, 404, 413, 429})
CLIENT_REQUEST_ID_HEADER = "X-Client-Request-Id"
MAX_RETRY_SLEEP_SECONDS = 2.0

CEILING = "ceiling"
UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class Price:
    """Dollars per million tokens, which is micro-dollars per token.

    `has_output` is False for an embeddings model, whose usage reports no
    completion tokens.
    """

    input_per_million: Decimal
    output_per_million: Decimal
    has_output: bool = True

    def micros(self, input_tokens: int, output_tokens: int) -> int:
        total = (
            Decimal(input_tokens) * self.input_per_million
            + Decimal(output_tokens) * self.output_per_million
        )
        return int(total.to_integral_value(rounding=ROUND_CEILING))


PRICES: dict[tuple[str, str], Price] = {
    ("groq", "openai/gpt-oss-120b"): Price(Decimal("0.33"), Decimal("0.71")),
    ("groq", "openai/gpt-oss-20b"): Price(Decimal("0.17"), Decimal("0.36")),
    ("openai", "text-embedding-3-small"): Price(Decimal("0.02"), Decimal("0"), has_output=False),
}


def _token_count(value) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def billed_tokens(price: Price, prompt_tokens, completion_tokens) -> tuple[int, int] | None:
    """The prompt and completion tokens a usage report proves were billed, or None.

    Only a complete report is evidence: every count present, an integer and not
    negative. A chat model needs both counts; an embeddings model needs the
    prompt count and may omit the completion count. Anything else is None, and
    the call keeps its maximum.
    """
    prompt = _token_count(prompt_tokens)
    if prompt is None:
        return None
    if completion_tokens is None and not price.has_output:
        return prompt, 0
    completion = _token_count(completion_tokens)
    if completion is None:
        return None
    return prompt, completion


class AISpendRefused(Exception):
    """A model call was refused before it was sent.

    `reason` is `ceiling` when the month's spend would pass the ceiling and
    `unavailable` when the ledger could not be reached; `retry_after` is the
    number of seconds a client should wait, for the `Retry-After` header.
    """

    def __init__(self, reason: str, retry_after: int):
        super().__init__(f"AI call refused ({reason}); retry after {retry_after} s")
        self.reason = reason
        self.retry_after = retry_after


def month_of(moment: datetime) -> date:
    return date(moment.year, moment.month, 1)


def seconds_until_next_month(moment: datetime) -> int:
    year, month = (moment.year + 1, 1) if moment.month == 12 else (moment.year, moment.month + 1)
    start = datetime(year, month, 1, tzinfo=UTC)
    return max(1, int((start - moment).total_seconds()) + 1)


def price_for(provider: str, model: str) -> Price:
    try:
        return PRICES[(provider, model)]
    except KeyError:
        raise ValueError(
            f"no price for {provider} model {model!r}: nothing bounds its cost"
        ) from None


def chat_token_bounds(request: dict) -> tuple[int, int]:
    """The most prompt and completion tokens a chat completion request can be billed."""
    if request.get("stream"):
        raise ValueError("a streamed call cannot be metered")
    max_output = request.get("max_completion_tokens") or request.get("max_tokens")
    if not max_output:
        raise ValueError("a model call needs max_tokens: nothing else bounds its output")
    messages = list(request.get("messages") or [])
    shown = {
        key: request.get(key)
        for key in ("messages", "tools", "tool_choice", "response_format", "functions")
    }
    prompt_bytes = len(json.dumps(shown, ensure_ascii=False, default=str).encode("utf-8"))
    prompt = prompt_bytes + PROMPT_OVERHEAD_TOKENS + MESSAGE_OVERHEAD_TOKENS * len(messages)
    return prompt, int(max_output) * int(request.get("n") or 1)


def embedding_token_bounds(request: dict) -> tuple[int, int]:
    """The most input tokens an embeddings request can be billed; embeddings have no output."""
    inputs = request["input"]
    if isinstance(inputs, str):
        inputs = [inputs]
    tokens = 0
    for item in inputs:
        tokens += (
            len(item.encode("utf-8")) if isinstance(item, str) else len(item)
        ) + EMBEDDING_INPUT_OVERHEAD_TOKENS
    return tokens, 0


_STATEMENT_TIMEOUT_PREFIX = "SET LOCAL statement_timeout = '5s'; "

_SQL_RESERVE = """
WITH reserved AS (
    INSERT INTO ai_spend_months AS m (month, ceiling_micros, reserved_micros)
    VALUES (%(month)s, %(ceiling)s, %(max)s)
    ON CONFLICT (month) DO UPDATE
        SET reserved_micros = m.reserved_micros + EXCLUDED.reserved_micros
        WHERE m.reserved_micros + m.spent_micros + EXCLUDED.reserved_micros <= m.ceiling_micros
    RETURNING m.month
), call AS (
    INSERT INTO ai_spend_calls (call_id, month, purpose, provider, model, max_micros)
    SELECT %(call_id)s, month, %(purpose)s, %(provider)s, %(model)s, %(max)s FROM reserved
    RETURNING call_id
), refused AS (
    INSERT INTO ai_spend_refusals (day, purpose, refusals)
    SELECT %(day)s, %(purpose)s, 1 WHERE NOT EXISTS (SELECT 1 FROM reserved)
    ON CONFLICT (day, purpose) DO UPDATE SET refusals = ai_spend_refusals.refusals + 1
    RETURNING 1
)
SELECT (SELECT call_id FROM call)::text, (SELECT COUNT(*) FROM refused)
"""

_SQL_SETTLE = """
WITH call AS (
    UPDATE ai_spend_calls
    SET state = %(state)s,
        settled_micros = CASE WHEN %(state)s = 'charged_max' THEN max_micros
                              ELSE LEAST(%(micros)s, max_micros) END,
        settled_at = clock_timestamp(),
        provider_request_id = COALESCE(%(request_id)s, provider_request_id),
        prompt_tokens = %(prompt_tokens)s,
        completion_tokens = %(completion_tokens)s
    WHERE call_id = %(call_id)s AND state = 'reserved'
    RETURNING month, max_micros, settled_micros
)
UPDATE ai_spend_months m
SET reserved_micros = m.reserved_micros - call.max_micros,
    spent_micros = m.spent_micros + call.settled_micros
FROM call
WHERE m.month = call.month
RETURNING call.settled_micros
"""

_SQL_SWEEP = """
WITH call AS (
    UPDATE ai_spend_calls
    SET state = 'charged_max', settled_micros = max_micros, settled_at = clock_timestamp()
    WHERE state = 'reserved' AND reserved_at < clock_timestamp() - make_interval(secs => %(age)s)
    RETURNING month, max_micros
), per_month AS (
    SELECT month, SUM(max_micros) AS micros, COUNT(*) AS calls FROM call GROUP BY month
), moved AS (
    UPDATE ai_spend_months m
    SET reserved_micros = m.reserved_micros - per_month.micros,
        spent_micros = m.spent_micros + per_month.micros
    FROM per_month
    WHERE m.month = per_month.month
    RETURNING per_month.calls
)
SELECT COALESCE(SUM(calls), 0)::int FROM moved
"""

_SQL_FIND_CALL = """
SELECT call_id::text, provider, model, state
FROM ai_spend_calls
WHERE call_id::text = %(request_id)s OR provider_request_id = %(request_id)s
"""

_SQL_RECONCILE = """
WITH before AS (
    SELECT call_id, settled_micros FROM ai_spend_calls
    WHERE call_id = %(call_id)s AND state = 'charged_max'
    FOR UPDATE
), call AS (
    UPDATE ai_spend_calls c
    SET state = 'reconciled',
        settled_micros = LEAST(%(micros)s, c.max_micros),
        prompt_tokens = %(prompt_tokens)s,
        completion_tokens = %(completion_tokens)s,
        settled_at = clock_timestamp()
    FROM before
    WHERE c.call_id = before.call_id
    RETURNING c.month, before.settled_micros - c.settled_micros AS refund
)
UPDATE ai_spend_months m
SET spent_micros = m.spent_micros - call.refund
FROM call
WHERE m.month = call.month
RETURNING call.refund
"""

_SQL_STATUS = """
SELECT m.ceiling_micros, m.reserved_micros, m.spent_micros,
       (SELECT COUNT(*) FROM ai_spend_calls c WHERE c.month = m.month AND c.state = 'reserved'),
       (SELECT COUNT(*) FROM ai_spend_calls c WHERE c.month = m.month AND c.state = 'charged_max'),
       (SELECT COUNT(*) FROM ai_spend_calls c WHERE c.month = m.month
            AND c.state IN ('settled', 'reconciled') AND c.settled_micros > 0),
       (SELECT COALESCE(SUM(r.refusals), 0) FROM ai_spend_refusals r
            WHERE r.day >= m.month AND r.day < (m.month + INTERVAL '1 month'))
FROM ai_spend_months m
WHERE m.month = %(month)s
"""


class LedgerStore:
    """A few autocommit connections to DATABASE_URL; every ledger write is one statement.

    One statement per operation keeps the ledger atomic on Supabase's
    transaction-mode pooler, and the statement timeout travels with it, as the
    public pool's does (`api/db.py`). A caller waits at most `wait_seconds` for a
    free connection.
    """

    def __init__(self, maxconn: int = 4, wait_seconds: float = 2.0):
        self._maxconn = maxconn
        self._wait_seconds = wait_seconds
        self._slots = threading.BoundedSemaphore(maxconn)
        self._lock = threading.Lock()
        self._pool: psycopg2.pool.ThreadedConnectionPool | None = None

    def _get_pool(self) -> psycopg2.pool.ThreadedConnectionPool:
        with self._lock:
            if self._pool is None:
                self._pool = psycopg2.pool.ThreadedConnectionPool(
                    0, self._maxconn, dsn=os.getenv("DATABASE_URL"), connect_timeout=5
                )
            return self._pool

    def execute(self, query: str, params: dict) -> list[tuple]:
        if not self._slots.acquire(timeout=self._wait_seconds):
            raise psycopg2.OperationalError("no ledger connection came free")
        try:
            pool = self._get_pool()
            conn = pool.getconn()
            broken = False
            try:
                conn.autocommit = True
                with conn.cursor() as cur:
                    cur.execute(_STATEMENT_TIMEOUT_PREFIX + query, params)
                    return cur.fetchall() if cur.description else []
            except (psycopg2.OperationalError, psycopg2.InterfaceError):
                broken = True
                raise
            finally:
                pool.putconn(conn, close=broken)
        finally:
            self._slots.release()

    def close(self) -> None:
        with self._lock:
            if self._pool is not None and not self._pool.closed:
                self._pool.closeall()
            self._pool = None


_store = LedgerStore()


def reset_store() -> None:
    """Drop the ledger's connections, so the next call reads DATABASE_URL again."""
    _store.close()


def reserve(
    purpose: str,
    provider: str,
    model: str,
    max_micros: int,
    now: datetime | None = None,
) -> uuid.UUID:
    """Reserve `max_micros` in the current month, or raise `AISpendRefused`."""
    moment = now or datetime.now(UTC)
    if max_micros > MONTHLY_CEILING_MICROS:
        raise AISpendRefused(CEILING, seconds_until_next_month(moment))
    call_id = uuid.uuid4()
    try:
        rows = _store.execute(
            _SQL_RESERVE,
            {
                "month": month_of(moment),
                "day": moment.date(),
                "ceiling": MONTHLY_CEILING_MICROS,
                "max": max(1, max_micros),
                "call_id": str(call_id),
                "purpose": purpose,
                "provider": provider,
                "model": model,
            },
        )
    except psycopg2.Error as exc:
        log.error("AI ledger unreachable, refusing the %s call: %s", purpose, exc)
        raise AISpendRefused(UNAVAILABLE, UNAVAILABLE_RETRY_AFTER_SECONDS) from exc
    if not rows or rows[0][0] is None:
        log.warning("AI ceiling reached, refusing the %s call", purpose)
        raise AISpendRefused(CEILING, seconds_until_next_month(moment))
    return call_id


def settle(
    call_id: uuid.UUID,
    micros: int,
    request_id: str | None = None,
    prompt_tokens: int | None = None,
    completion_tokens: int | None = None,
) -> None:
    """Settle a reservation at its real cost, capped at its maximum."""
    _settle("settled", call_id, micros, request_id, prompt_tokens, completion_tokens)


def charge_max(call_id: uuid.UUID, request_id: str | None = None) -> None:
    """Settle a reservation at its maximum, until `reconcile` reads its usage record."""
    _settle("charged_max", call_id, 0, request_id, None, None)


def _settle(state, call_id, micros, request_id, prompt_tokens, completion_tokens) -> None:
    rows = _store.execute(
        _SQL_SETTLE,
        {
            "state": state,
            "call_id": str(call_id),
            "micros": micros,
            "request_id": request_id,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
        },
    )
    if not rows:
        log.warning("AI ledger call %s was not open when it settled", call_id)


def sweep(older_than_seconds: float = ABANDONED_AFTER_SECONDS) -> int:
    """Charge every reservation older than any live call at its maximum; returns how many."""
    rows = _store.execute(_SQL_SWEEP, {"age": older_than_seconds})
    return rows[0][0] if rows else 0


@dataclass
class ReconcileReport:
    """What `reconcile` did with each usage record it was given."""

    reconciled: int = 0
    rejected: int = 0
    unmatched: int = 0
    not_charged: int = 0


def reconcile(records: Iterable[dict]) -> ReconcileReport:
    """Lower `charged_max` calls to the cost their provider usage records show.

    A record names the `request_id` (MonÉlu's call id, which every request
    carries as `X-Client-Request-Id`, or the provider's own request id) and the
    `prompt_tokens` and `completion_tokens` the provider billed. A record that
    does not prove its usage, a count missing, null, negative or not an integer
    (`billed_tokens`), is rejected and its call keeps its maximum, so the
    month's remaining budget never grows without evidence. A call reconciles at
    most once: only a call still `charged_max` is lowered, under a row lock.
    """
    report = ReconcileReport()
    for record in records:
        request_id = record.get("request_id") if isinstance(record, dict) else None
        if not isinstance(request_id, str) or not request_id:
            log.warning("usage record without a request id rejected: %r", record)
            report.rejected += 1
            continue
        found = _store.execute(_SQL_FIND_CALL, {"request_id": request_id})
        if not found:
            log.warning("usage record %s matches no AI ledger call", request_id)
            report.unmatched += 1
            continue
        call_id, provider, model, state = found[0]
        price = price_for(provider, model)
        tokens = billed_tokens(price, record.get("prompt_tokens"), record.get("completion_tokens"))
        if tokens is None:
            log.warning("usage record %s is incomplete; its call keeps its maximum", request_id)
            report.rejected += 1
            continue
        if state != "charged_max":
            report.not_charged += 1
            continue
        prompt_tokens, completion_tokens = tokens
        if _store.execute(
            _SQL_RECONCILE,
            {
                "call_id": call_id,
                "micros": price.micros(prompt_tokens, completion_tokens),
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
            },
        ):
            report.reconciled += 1
        else:
            report.not_charged += 1
    return report


def month_status(month: date | None = None) -> dict | None:
    """The month's ceiling, reservations, spend and refusals, in micro-dollars and counts."""
    month = month or month_of(datetime.now(UTC))
    rows = _store.execute(_SQL_STATUS, {"month": month})
    if not rows:
        return None
    ceiling, reserved, spent, open_calls, charged_max, paid_calls, refusals = rows[0]
    return {
        "month": month.isoformat(),
        "ceiling_micros": ceiling,
        "reserved_micros": reserved,
        "spent_micros": spent,
        "open_calls": open_calls,
        "charged_max_calls": charged_max,
        "paid_calls": paid_calls,
        "refusals": refusals,
    }


def _quietly(operation: Callable, *args) -> None:
    try:
        operation(*args)
    except Exception:
        log.exception("AI ledger settlement failed; the reservation stays at its maximum")


def _request_id_of(exc: BaseException) -> str | None:
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", None)
    return headers.get("x-request-id") if headers is not None else None


def _is_connection_error(exc: BaseException) -> bool:
    return any(
        cls.__name__ in ("APIConnectionError", "APITimeoutError") for cls in type(exc).__mro__
    )


def _is_retryable(exc: BaseException) -> bool:
    status = getattr(exc, "status_code", None)
    if isinstance(status, int):
        return status == 429 or status >= 500
    return _is_connection_error(exc)


def _retry_sleep(exc: BaseException, attempt: int) -> float:
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", None)
    try:
        hinted = float(headers.get("retry-after")) if headers is not None else None
    except (TypeError, ValueError):
        hinted = None
    wait = hinted if hinted is not None else 0.5 * 2**attempt
    return min(max(wait, 0.0), MAX_RETRY_SLEEP_SECONDS)


class _MeteredEndpoint:
    def __init__(self, meter: _Meter, kind: str):
        self._meter = meter
        self._kind = kind

    def create(self, **request):
        return self._meter.call(self._kind, request)


class _Meter:
    """One provider SDK client, built lazily, whose every request goes through the ledger."""

    provider = ""

    def __init__(self, purpose: str, *, timeout: float, retries: int):
        if timeout > LONGEST_CALL_TIMEOUT_SECONDS:
            raise ValueError(
                f"a metered call may last at most {LONGEST_CALL_TIMEOUT_SECONDS} s, "
                f"so a sweep after {ABANDONED_AFTER_SECONDS} s never charges a live one"
            )
        self.purpose = purpose
        self.timeout = timeout
        self.retries = retries
        self._sdk_client = None
        self._sdk_lock = threading.Lock()

    def _build_sdk_client(self):
        raise NotImplementedError

    def _sdk_endpoint(self, kind: str):
        raise NotImplementedError

    def _bounds(self, kind: str, request: dict) -> tuple[int, int]:
        raise NotImplementedError

    def _sdk(self):
        with self._sdk_lock:
            if self._sdk_client is None:
                self._sdk_client = self._build_sdk_client()
            return self._sdk_client

    def call(self, kind: str, request: dict):
        price = price_for(self.provider, request["model"])
        max_micros = price.micros(*self._bounds(kind, request))
        for attempt in range(self.retries + 1):
            call_id = reserve(self.purpose, self.provider, request["model"], max_micros)
            headers = {
                **(request.get("extra_headers") or {}),
                CLIENT_REQUEST_ID_HEADER: str(call_id),
            }
            try:
                raw = self._sdk_endpoint(kind).with_raw_response.create(
                    **{**request, "extra_headers": headers}
                )
                response = raw.parse()
            except Exception as exc:
                status = getattr(exc, "status_code", None)
                if status in NO_CHARGE_STATUSES:
                    _quietly(settle, call_id, 0, _request_id_of(exc))
                else:
                    _quietly(charge_max, call_id, _request_id_of(exc))
                if attempt < self.retries and _is_retryable(exc):
                    time.sleep(_retry_sleep(exc, attempt))
                    continue
                raise
            request_id = raw.headers.get("x-request-id") or getattr(response, "id", None)
            usage = getattr(response, "usage", None)
            tokens = (
                billed_tokens(
                    price,
                    getattr(usage, "prompt_tokens", None),
                    getattr(usage, "completion_tokens", None),
                )
                if usage is not None
                else None
            )
            if tokens is None:
                log.warning("AI call %s reported incomplete usage; charged at maximum", call_id)
                _quietly(charge_max, call_id, request_id)
                return response
            prompt_tokens, completion_tokens = tokens
            micros = price.micros(prompt_tokens, completion_tokens)
            if micros > max_micros:
                log.error(
                    "AI call %s cost %d micro-dollars, above its bound of %d",
                    call_id,
                    micros,
                    max_micros,
                )
            _quietly(settle, call_id, micros, request_id, prompt_tokens, completion_tokens)
            return response
        raise AssertionError("unreachable")


class MeteredGroq(_Meter):
    """A Groq client whose `chat.completions.create` reserves and settles every call."""

    provider = "groq"

    def __init__(self, purpose: str, *, timeout: float = 30.0, retries: int = 2):
        super().__init__(purpose, timeout=timeout, retries=retries)
        self.chat = SimpleNamespace(completions=_MeteredEndpoint(self, "chat"))

    def _build_sdk_client(self):
        from groq import Groq

        return Groq(api_key=os.getenv("GROQ_API_KEY"), timeout=self.timeout, max_retries=0)

    def _sdk_endpoint(self, kind: str):
        return self._sdk().chat.completions

    def _bounds(self, kind: str, request: dict) -> tuple[int, int]:
        return chat_token_bounds(request)


class MeteredOpenAI(_Meter):
    """An OpenAI client whose `embeddings.create` reserves and settles every call."""

    provider = "openai"

    def __init__(self, purpose: str, *, timeout: float = 60.0, retries: int = 2):
        super().__init__(purpose, timeout=timeout, retries=retries)
        self.embeddings = _MeteredEndpoint(self, "embedding")

    def _build_sdk_client(self):
        from openai import OpenAI

        return OpenAI(api_key=os.getenv("OPENAI_API_KEY"), timeout=self.timeout, max_retries=0)

    def _sdk_endpoint(self, kind: str):
        return self._sdk().embeddings

    def _bounds(self, kind: str, request: dict) -> tuple[int, int]:
        return embedding_token_bounds(request)


def _dollars(micros: int) -> str:
    return f"${Decimal(micros) / Decimal(1_000_000):.6f}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m rag.ai_ledger", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status", help="this month's ceiling, reservations, spend and refusals")
    sweep_parser = commands.add_parser(
        "sweep", help="charge abandoned reservations at their maximum"
    )
    sweep_parser.add_argument("--older-than", type=float, default=ABANDONED_AFTER_SECONDS)
    reconcile_parser = commands.add_parser(
        "reconcile", help="lower charged calls from provider usage records (JSON lines)"
    )
    reconcile_parser.add_argument("usage_file")
    args = parser.parse_args(argv)

    if args.command == "status":
        status = month_status()
        if status is None:
            print("No AI spend recorded this month.")
            return 0
        print(f"Month      : {status['month']}")
        print(f"Ceiling    : {_dollars(status['ceiling_micros'])}")
        print(f"Spent      : {_dollars(status['spent_micros'])}")
        print(f"Reserved   : {_dollars(status['reserved_micros'])} ({status['open_calls']} open)")
        print(f"Charged max: {status['charged_max_calls']} calls awaiting a usage record")
        print(f"Paid calls : {status['paid_calls']}")
        print(f"Refusals   : {status['refusals']}")
        return 0
    if args.command == "sweep":
        print(f"Charged {sweep(args.older_than)} abandoned reservations at their maximum.")
        return 0
    with open(args.usage_file, encoding="utf-8") as usage_file:
        records = [json.loads(line) for line in usage_file if line.strip()]
    swept = sweep()
    print(f"Charged {swept} abandoned reservations at their maximum.")
    report = reconcile(records)
    print(f"Reconciled {report.reconciled} of {len(records)} usage records.")
    print(f"Rejected as incomplete: {report.rejected}")
    print(f"Matching no call: {report.unmatched}")
    print(f"Matching a call not charged at its maximum: {report.not_charged}")
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    sys.exit(main())
