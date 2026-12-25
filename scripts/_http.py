"""
scripts/_http.py
Shared download / DB-connection helpers for the ingestion scripts.

Single source of truth for the retry logic that was previously copy-pasted
in ingest_deputies.py, ingest_votes.py and ingest_positions.py.
"""

from __future__ import annotations

import logging
import os
import time

import psycopg2
import requests

log = logging.getLogger(__name__)

MAX_RETRIES = 5
BACKOFF_BASE = 2

CONNECT_TIMEOUT_S = 10
IDLE_TIMEOUT_S = 30
SPEED_WINDOW_S = 15
MIN_BYTES_PER_S = 1_000_000
CHUNK_BYTES = 16 * 1024
DOWNLOAD_DEADLINE_S = 300

# Abort an ingestion run when more than this share of records fail to parse — a
# silent AN format change should fail loudly, not ship a skeleton dataset
# (MON-220). Shared by all four parsers (deputies, votes, positions, agenda) so
# the four guards can never drift apart (MON-249).
SKIP_RATE_THRESHOLD = 0.05


class StalledDownload(requests.RequestException):
    """A connection that delivers too little to be worth waiting for."""


class _Body:
    """The bytes received so far, and the validator that lets a new connection resume them."""

    def __init__(self) -> None:
        self.data = bytearray()
        self.etag: str | None = None

    def range_headers(self) -> dict[str, str]:
        if not (self.data and self.etag):
            return {}
        return {"Range": f"bytes={len(self.data)}-", "If-Range": self.etag}

    def accept(self, resp: requests.Response) -> None:
        """Keep the bytes held only when `resp` continues them, else start over."""
        if resp.status_code == 206:
            if resp.headers.get("Content-Range", "").startswith(f"bytes {len(self.data)}-"):
                return
            self.data.clear()
            self.etag = None
            raise requests.RequestException("the server resumed at the wrong offset")
        self.data.clear()
        etag = resp.headers.get("ETag", "")
        resumable = resp.headers.get("Accept-Ranges") == "bytes" and etag.startswith('"')
        self.etag = etag if resumable else None


def _receive(url: str, body: _Body, give_up_at: float) -> None:
    """Read `url` into `body` over one connection, resuming what it already holds.

    A resumable transfer below MIN_BYTES_PER_S is dropped: the AN server stalls
    single connections while a new one runs at full speed. One that cannot
    resume is left to finish, since dropping it would lose everything received.
    """
    headers = {"Accept-Encoding": "identity", **body.range_headers()}
    timeout = (CONNECT_TIMEOUT_S, IDLE_TIMEOUT_S)
    with requests.get(url, headers=headers, stream=True, timeout=timeout) as resp:
        resp.raise_for_status()
        body.accept(resp)
        window_start, window_bytes = time.monotonic(), 0
        for chunk in resp.iter_content(CHUNK_BYTES):
            body.data += chunk
            window_bytes += len(chunk)
            now = time.monotonic()
            if now >= give_up_at:
                raise StalledDownload("download deadline reached")
            elapsed = now - window_start
            if elapsed >= SPEED_WINDOW_S:
                if body.etag and window_bytes < MIN_BYTES_PER_S * elapsed:
                    raise StalledDownload(f"only {window_bytes} bytes in {elapsed:.0f}s")
                window_start, window_bytes = now, 0


def download_with_retry(url: str, deadline_s: float = DOWNLOAD_DEADLINE_S) -> bytes:
    """GET with exponential backoff on 429 / 5xx / network errors; returns raw bytes.

    A broken or stalled transfer resumes where it stopped when the server
    supports it, and MAX_RETRIES counts attempts in a row that gained nothing.
    `deadline_s` bounds the whole download, so a slow server fails the step
    instead of using up the job (the 2026-12-25 ingestion was cancelled that way).

    Other 4xx errors are permanent (e.g. a moved/removed ZIP path) and are
    raised immediately rather than retried.
    """
    body = _Body()
    give_up_at = time.monotonic() + deadline_s
    failures = 0
    while True:
        held = len(body.data)
        try:
            _receive(url, body, give_up_at)
            return bytes(body.data)
        except requests.RequestException as exc:
            status = exc.response.status_code if exc.response is not None else None
            if status is not None and 400 <= status < 500 and status != 429:
                raise RuntimeError(f"Failed to download {url}: HTTP {status}") from exc
            gained = body.etag is not None and len(body.data) > held
            failures = 1 if gained else failures + 1
            wait = BACKOFF_BASE ** (failures - 1)
            suffix = f" (last status: {status})" if status is not None else ""
            if failures >= MAX_RETRIES:
                raise RuntimeError(
                    f"Failed to download {url} after {MAX_RETRIES} attempts{suffix}"
                ) from exc
            if time.monotonic() + wait >= give_up_at:
                raise RuntimeError(
                    f"Failed to download {url} within {deadline_s:.0f}s{suffix}"
                ) from exc
            log.warning(
                "Request failed (%s) with %d bytes held. Retrying in %ss…",
                exc,
                len(body.data),
                wait,
            )
            time.sleep(wait)


def connect_with_retry(dsn: str | None = None) -> psycopg2.extensions.connection:
    """Connect to Postgres with exponential backoff (handles transient proxy drops)."""
    dsn = dsn or os.getenv("DATABASE_URL")
    last_exc: Exception | None = None
    for attempt in range(MAX_RETRIES):
        try:
            return psycopg2.connect(dsn)
        except psycopg2.OperationalError as exc:
            last_exc = exc
            if attempt < MAX_RETRIES - 1:
                wait = BACKOFF_BASE**attempt
                log.warning("DB connection failed (%s). Retrying in %ss…", exc, wait)
                time.sleep(wait)
    raise RuntimeError(f"Could not connect to DB after {MAX_RETRIES} attempts") from last_exc
