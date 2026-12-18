"""The database pools wait for a free connection, then answer 503 (#775).

psycopg2's pool fails the moment `maxconn` connections are out, so a burst one
request above it answered 500. These tests run the real pool classes over fake
connections; tests/integration/test_pool_wait.py runs them on a live Postgres.
"""

from __future__ import annotations

import threading
import time
import uuid
from unittest.mock import MagicMock, patch

import psycopg2
import psycopg2.extensions
import pytest

import api.db as _db


def _fake_connection(*_args, **_kwargs):
    conn = MagicMock()
    conn.closed = 0
    conn.info.transaction_status = psycopg2.extensions.TRANSACTION_STATUS_IDLE
    return conn


@pytest.fixture(autouse=True)
def fake_connect(monkeypatch):
    monkeypatch.setattr(psycopg2, "connect", _fake_connection)


def _held_pool(maxconn: int, wait_seconds: float):
    pool = _db._AutocommitPool(1, maxconn, dsn="", wait_seconds=wait_seconds)
    held = [pool.getconn() for _ in range(maxconn)]
    return pool, held


def test_request_past_maxconn_waits_and_succeeds_once_a_connection_is_released():
    pool, held = _held_pool(maxconn=2, wait_seconds=2.0)
    threading.Timer(0.2, pool.putconn, args=(held[0],)).start()

    started = time.monotonic()
    conn = pool.getconn()
    waited = time.monotonic() - started

    assert conn is held[0]
    assert 0.1 < waited < 2.0
    pool.putconn(conn)
    pool.putconn(held[1])


def test_request_that_gets_no_connection_in_time_raises_database_busy():
    pool, held = _held_pool(maxconn=1, wait_seconds=0.1)

    started = time.monotonic()
    with pytest.raises(_db.DatabaseBusy):
        pool.getconn()
    assert time.monotonic() - started >= 0.1
    pool.putconn(held[0])


def test_a_connection_closed_on_return_frees_its_slot():
    pool, held = _held_pool(maxconn=1, wait_seconds=0.1)
    pool.putconn(held[0], close=True)

    conn = pool.getconn()
    assert conn is not held[0]
    pool.putconn(conn)


def test_a_failed_connect_frees_its_slot():
    pool = _db._AutocommitPool(0, 1, dsn="", wait_seconds=0.1)
    with patch.object(psycopg2, "connect", side_effect=psycopg2.OperationalError("down")):
        with pytest.raises(psycopg2.OperationalError):
            pool.getconn()

    conn = pool.getconn()
    pool.putconn(conn)


def test_public_pool_keeps_autocommit_and_the_timed_cursor():
    _db.init_pool(minconn=1, maxconn=1)
    try:
        assert isinstance(_db._pool, _db._WaitingPool)
        conn = _db._pool.getconn()
        assert conn.autocommit is True
        assert _db._pool._kwargs["cursor_factory"] is _db._TimedCursor
        _db._pool.putconn(conn)
    finally:
        _db.close_pool()
        _db._pool = None


def test_account_pool_answers_unavailable_when_no_connection_comes_free():
    pool = _db._WaitingPool(0, 1, dsn="", wait_seconds=0.1)
    held = pool.getconn()

    with pytest.raises(_db.AccountStoreUnavailable):
        _db._begin_account_transaction(pool, uuid.uuid4())
    pool.putconn(held)


@pytest.fixture
def exhausted_public_pool():
    pool, held = _held_pool(maxconn=1, wait_seconds=0.05)
    with patch.object(_db, "_pool", pool):
        yield
    pool.putconn(held[0])


def test_route_answers_503_with_retry_after_when_the_pool_stays_full(client, exhausted_public_pool):
    resp = client.get("/votes/VTANR5L17V1")

    assert resp.status_code == 503
    assert resp.headers["Retry-After"] == "2"
    assert resp.json()["error"] == "Service Unavailable"


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("/feedback/chat", {"vote": "up", "question": "Q", "answer": "A", "sources": []}),
        ("/feedback/report", {"entity_type": "vote", "message": "Wrong tally"}),
        ("/install-events", {"event": "app_installed"}),
        ("/search/share", {"question": "Q", "answer": "A"}),
    ],
)
def test_write_route_that_catches_errors_still_answers_503(
    client, exhausted_public_pool, path, body
):
    resp = client.post(path, json=body)

    assert resp.status_code == 503
    assert resp.headers["Retry-After"] == "2"


def test_large_responses_are_gzipped(client):
    resp = client.get("/openapi.json", headers={"Accept-Encoding": "gzip"})

    assert resp.status_code == 200
    assert resp.headers["Content-Encoding"] == "gzip"
    assert "Accept-Encoding" in resp.headers["Vary"]


def test_small_responses_are_not_gzipped(client):
    resp = client.get("/", headers={"Accept-Encoding": "gzip"}, follow_redirects=False)

    assert "Content-Encoding" not in resp.headers
