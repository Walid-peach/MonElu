"""Property tests for per-transaction settings, against a real Postgres.

Supabase pools server connections by transaction (PgBouncer, then Supavisor),
so anything a request sets on its connection must end with its transaction or
it leaks into the next caller's request. These tests drive one pooled server
connection through generated sequences of requests and check that rule after
every step. Only a live server can show when a setting really ends.
"""

from __future__ import annotations

import os
import uuid

import psycopg2
import psycopg2.extensions
import psycopg2.extras
import psycopg2.pool
import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

import api.db as _db

pytestmark = pytest.mark.integration

PROPERTY = settings(
    max_examples=25,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)

TIMEOUT = "4321ms"

outcomes = st.sampled_from(["commit", "rollback", "error"])
requests_ = st.lists(st.lists(outcomes, min_size=1, max_size=3), min_size=1, max_size=5)


def _raw(conn, sql: str):
    with conn.cursor(cursor_factory=psycopg2.extensions.cursor) as cur:
        cur.execute(sql)
        return cur.fetchone()[0]


@pytest.fixture
def public_pool(db_conn, monkeypatch):
    monkeypatch.setattr(_db, "_STATEMENT_TIMEOUT", TIMEOUT)
    previous = _db._pool
    _db.init_pool(minconn=1, maxconn=1)
    try:
        yield
    finally:
        _db.close_pool()
        _db._pool = previous


@PROPERTY
@given(requests=requests_)
def test_public_pool_timeout_lives_and_dies_with_each_transaction(public_pool, requests):
    """GH #720: every transaction carries the timeout and none outlives it.

    For any sequence of requests, each ending its transactions by commit,
    rollback or a raised error, every transaction a timed cursor opens sees the
    configured timeout, and the server connection is back to the server
    default between transactions.
    """
    for request in requests:
        try:
            with _db.get_conn() as conn:
                assert _raw(conn, "SHOW statement_timeout") != TIMEOUT
                conn.rollback()
                for outcome in request:
                    with conn.cursor() as cur:
                        cur.execute("SHOW statement_timeout")
                        assert cur.fetchone()["statement_timeout"] == TIMEOUT
                    if outcome == "commit":
                        conn.commit()
                    elif outcome == "rollback":
                        conn.rollback()
                    else:
                        raise ValueError(outcome)
                    assert _raw(conn, "SHOW statement_timeout") != TIMEOUT
                    conn.rollback()
        except ValueError:
            pass


@pytest.fixture(scope="module")
def profiles(db_conn):
    ids = [uuid.uuid4() for _ in range(3)]
    with db_conn.cursor() as cur:
        for profile_id in ids:
            cur.execute(
                "INSERT INTO app_private.profiles (id, auth_user_id, display_name) "
                "VALUES (%s, %s, %s)",
                (str(profile_id), str(uuid.uuid4()), f"Profil {profile_id.hex[:6]}"),
            )
    yield ids
    with db_conn.cursor() as cur:
        cur.execute(
            "DELETE FROM app_private.profiles WHERE id = ANY(%s::uuid[])",
            ([str(p) for p in ids],),
        )


@pytest.fixture
def account_pool(db_conn):
    pool = psycopg2.pool.ThreadedConnectionPool(
        1, 1, dsn=os.environ["DATABASE_URL"], cursor_factory=psycopg2.extras.RealDictCursor
    )
    previous = _db._account_pool
    _db._account_pool = pool
    try:
        yield pool
    finally:
        _db._account_pool = previous
        pool.closeall()


def _identity_between_transactions(pool) -> str | None:
    conn = pool.getconn()
    try:
        value = _raw(conn, "SELECT current_setting('app.user_id', true)")
        conn.rollback()
        return value
    finally:
        pool.putconn(conn)


@PROPERTY
@given(steps=st.lists(st.tuples(st.integers(0, 2), st.booleans()), min_size=1, max_size=8))
def test_account_identity_never_reaches_the_next_request(account_pool, profiles, steps):
    """ADR-040: `app.user_id` is the profile of the open transaction, or nothing.

    For any sequence of account requests from different profiles, each ending
    in a commit or an error, every transaction sees exactly its own profile and
    the pooled connection carries no identity between requests: a session
    `SET` would hand one visitor's identity to the next request on it.
    """
    for index, fails in steps:
        profile_id = profiles[index]
        try:
            with _db.account_transaction(profile_id) as cur:
                cur.execute("SELECT current_setting('app.user_id', true) AS v")
                assert cur.fetchone()["v"] == str(profile_id)
                if fails:
                    raise ValueError("handler failed")
        except ValueError:
            pass
        assert _identity_between_transactions(account_pool) in (None, "")
