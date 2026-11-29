"""
The public pool's statement timeout against a real Postgres (#720).

`get_conn()` must cancel a query that runs past the timeout through any pooler,
so the timeout is set with `SET LOCAL` in the same message as each statement,
which runs as its own transaction, rather than as a startup option or a session
`SET`. Only a live server can show the query is really cancelled, the setting
really ends with its statement, and no statement waits on a `BEGIN`.
"""

from __future__ import annotations

import psycopg2
import psycopg2.errors
import psycopg2.extensions
import pytest

import api.db as _db

pytestmark = pytest.mark.integration


@pytest.fixture
def public_pool(monkeypatch):
    monkeypatch.setattr(_db, "_STATEMENT_TIMEOUT", "200ms")
    previous = _db._pool
    _db.init_pool(minconn=1, maxconn=1)
    try:
        yield _db._pool
    finally:
        _db.close_pool()
        _db._pool = previous


def test_query_past_the_timeout_is_cancelled(public_pool):
    with pytest.raises(psycopg2.errors.QueryCanceled):
        with _db.get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT pg_sleep(2)")


def test_every_statement_is_timed_including_after_commit_and_rollback(public_pool):
    with _db.get_conn() as conn:
        for end in (conn.rollback, conn.commit):
            with conn.cursor() as cur:
                cur.execute("SHOW statement_timeout")
                assert cur.fetchone()["statement_timeout"] == "200ms"
            end()
        with pytest.raises(psycopg2.errors.QueryCanceled):
            with conn.cursor() as cur:
                cur.execute("SELECT pg_sleep(2)")


def test_timeout_ends_with_its_statement(public_pool):
    with _db.get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT pg_backend_pid() AS pid")
            backend = cur.fetchone()["pid"]
    with _db.get_conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extensions.cursor) as cur:
            cur.execute("SELECT pg_backend_pid(), current_setting('statement_timeout')")
            pid, timeout = cur.fetchone()
    assert pid == backend
    assert timeout != "200ms"


def test_no_transaction_outlives_a_statement(public_pool):
    with _db.get_conn() as conn:
        assert conn.autocommit
        with conn.cursor() as cur:
            cur.execute("SELECT 1 AS one")
            assert cur.fetchone()["one"] == 1
        assert conn.info.transaction_status == psycopg2.extensions.TRANSACTION_STATUS_IDLE


def test_an_absent_relation_leaves_the_connection_usable(public_pool):
    with _db.get_conn() as conn:
        with conn.cursor() as cur:
            assert _db.fetch_mart_rows(cur, "SELECT * FROM analytics_marts.no_such_mart") is None
            cur.execute("SELECT 1 AS one")
            assert cur.fetchone()["one"] == 1


def test_named_cursor_is_refused(public_pool):
    with pytest.raises(psycopg2.ProgrammingError):
        with _db.get_conn() as conn:
            with conn.cursor(name="slow") as cur:
                cur.execute("SELECT pg_sleep(2)")
                cur.fetchall()


def test_executemany_is_timed(public_pool):
    with pytest.raises(psycopg2.errors.QueryCanceled):
        with _db.get_conn() as conn:
            with conn.cursor() as cur:
                cur.executemany("SELECT pg_sleep(%s)", [(2,)])
