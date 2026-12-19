"""The public pool waits for a free connection on a real Postgres (#775).

Every one of `maxconn` connections is held; one more request waits, gets the
connection the first holder releases, and runs on it. A request whose wait runs
out gets `DatabaseBusy`, which the API answers with 503.
"""

from __future__ import annotations

import threading

import pytest

import api.db as _db

pytestmark = pytest.mark.integration


@pytest.fixture
def full_public_pool(monkeypatch):
    previous = _db._pool
    _db.init_pool(minconn=1, maxconn=2)
    monkeypatch.setattr(_db._pool, "_wait_seconds", 2.0)
    held = [_db._pool.getconn() for _ in range(2)]
    try:
        yield held
    finally:
        _db.close_pool()
        _db._pool = previous


def _backend_pid(conn) -> int:
    with conn.cursor() as cur:
        cur.execute("SELECT pg_backend_pid() AS pid")
        return cur.fetchone()["pid"]


def test_request_past_maxconn_waits_and_runs_once_a_connection_is_released(full_public_pool):
    first, second = full_public_pool
    released_pid = _backend_pid(first)
    threading.Timer(0.3, _db._pool.putconn, args=(first,)).start()

    with _db.get_conn() as conn:
        assert _backend_pid(conn) == released_pid

    _db._pool.putconn(second)


def test_request_that_gets_no_connection_in_time_raises_database_busy(full_public_pool):
    _db._pool._wait_seconds = 0.2

    with pytest.raises(_db.DatabaseBusy):
        with _db.get_conn():
            pass

    for conn in full_public_pool:
        _db._pool.putconn(conn)
