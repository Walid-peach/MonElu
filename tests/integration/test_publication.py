"""
Integration tests for B3 publication (#809, ADR-054 §7, rule 38).

Most tests publish a scratch candidate schema over a scratch published schema,
so they can change, add and remove rows freely without touching the shared
fixtures. One test publishes a candidate copied from every real published
table, to pin `PUBLISHED_TABLES` to the migrated schema.
"""

from __future__ import annotations

import os
import threading
import time

import psycopg2
import pytest
from psycopg2 import sql

from scripts._publish import (
    PUBLISHED_TABLES,
    CandidateMismatch,
    IngestionLockNotHeld,
    PublishedTable,
    publish,
)
from scripts._runs import release_ingestion_lock, try_acquire_ingestion_lock

PUB = "it_published"
CAND = "it_candidate"
TABLES = (PublishedTable("parents", ("changed_at",)), PublishedTable("children", ("changed_at",)))

_SCHEMA_DDL = f"""
DROP SCHEMA IF EXISTS {CAND} CASCADE;
DROP SCHEMA IF EXISTS {PUB} CASCADE;
CREATE SCHEMA {PUB};
CREATE TABLE {PUB}.parents (
    parent_id       TEXT PRIMARY KEY,
    label           TEXT,
    ingested_at     TIMESTAMPTZ,
    changed_at      TIMESTAMPTZ,
    last_release_id BIGINT NOT NULL DEFAULT 0
);
CREATE TABLE {PUB}.children (
    parent_id       TEXT REFERENCES {PUB}.parents (parent_id) ON DELETE CASCADE,
    n               INTEGER,
    val             TEXT,
    ingested_at     TIMESTAMPTZ,
    changed_at      TIMESTAMPTZ,
    last_release_id BIGINT NOT NULL DEFAULT 0,
    PRIMARY KEY (parent_id, n)
);
INSERT INTO {PUB}.parents (parent_id, label, ingested_at, changed_at) VALUES
    ('p1', 'un', '2026-01-01', '2026-01-01'),
    ('p2', 'deux', '2026-01-01', '2026-01-01');
INSERT INTO {PUB}.children (parent_id, n, val, ingested_at, changed_at) VALUES
    ('p1', 1, 'a', '2026-01-01', '2026-01-01'),
    ('p1', 2, 'b', '2026-01-01', '2026-01-01'),
    ('p2', 1, 'c', '2026-01-01', '2026-01-01');
CREATE SCHEMA {CAND};
CREATE TABLE {CAND}.parents (LIKE {PUB}.parents INCLUDING ALL);
CREATE TABLE {CAND}.children (LIKE {PUB}.children INCLUDING ALL);
INSERT INTO {CAND}.parents SELECT * FROM {PUB}.parents;
INSERT INTO {CAND}.children SELECT * FROM {PUB}.children;
"""


def _connect(autocommit: bool):
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    conn.autocommit = autocommit
    return conn


@pytest.fixture
def scratch(db_conn):
    with db_conn.cursor() as cur:
        cur.execute(_SCHEMA_DDL)
        cur.execute("INSERT INTO ingestion_runs DEFAULT VALUES RETURNING run_id")
        run_id = cur.fetchone()["run_id"]
    yield run_id
    with db_conn.cursor() as cur:
        cur.execute(
            "DELETE FROM release_deletions WHERE release_id IN "
            "(SELECT release_id FROM releases WHERE run_id = %s)",
            (run_id,),
        )
        cur.execute("DELETE FROM releases WHERE run_id = %s", (run_id,))
        cur.execute(f"DROP SCHEMA IF EXISTS {CAND} CASCADE; DROP SCHEMA IF EXISTS {PUB} CASCADE")


@pytest.fixture
def locked():
    conn = _connect(autocommit=False)
    assert try_acquire_ingestion_lock(conn)
    yield conn
    if not conn.closed:
        conn.rollback()
        release_ingestion_lock(conn)
        conn.close()


def _publish(conn, run_id):
    return publish(conn, run_id, candidate=CAND, published=PUB, tables=TABLES)


def _all(db_conn, query, args=None):
    with db_conn.cursor() as cur:
        cur.execute(query, args)
        return cur.fetchall()


def _parents(db_conn):
    return {r["parent_id"]: r for r in _all(db_conn, f"SELECT * FROM {PUB}.parents")}


def _children(db_conn):
    return {(r["parent_id"], r["n"]): r for r in _all(db_conn, f"SELECT * FROM {PUB}.children")}


@pytest.mark.integration
def test_only_changed_new_and_removed_rows_are_written(db_conn, scratch, locked):
    with db_conn.cursor() as cur:
        cur.execute(f"UPDATE {CAND}.parents SET label = 'UN' WHERE parent_id = 'p1'")
        cur.execute(f"UPDATE {CAND}.parents SET ingested_at = NOW() WHERE parent_id = 'p2'")
        cur.execute(f"UPDATE {CAND}.children SET ingested_at = NOW()")
        cur.execute(f"INSERT INTO {CAND}.parents (parent_id, label) VALUES ('p3', 'trois')")
        cur.execute(f"DELETE FROM {CAND}.children WHERE parent_id = 'p1' AND n = 2")

    release = _publish(locked, scratch)

    assert release is not None
    assert {name: (c.inserted, c.updated, c.deleted) for name, c in release.counts.items()} == {
        "parents": (1, 1, 0),
        "children": (0, 0, 1),
    }
    parents = _parents(db_conn)
    assert parents["p1"]["label"] == "UN"
    assert parents["p1"]["last_release_id"] == release.release_id
    assert parents["p1"]["changed_at"] == release.published_at
    assert parents["p3"]["last_release_id"] == release.release_id
    assert parents["p3"]["changed_at"] == release.published_at
    assert parents["p2"]["last_release_id"] == 0
    assert parents["p2"]["changed_at"].year == 2026 and parents["p2"]["changed_at"].month == 1

    children = _children(db_conn)
    assert ("p1", 2) not in children
    assert {child["last_release_id"] for child in children.values()} == {0}

    deletions = _all(
        db_conn,
        "SELECT table_name, row_key, row_data FROM release_deletions WHERE release_id = %s",
        (release.release_id,),
    )
    assert len(deletions) == 1
    assert deletions[0]["table_name"] == "children"
    assert deletions[0]["row_key"] == {"parent_id": "p1", "n": 2}
    assert deletions[0]["row_data"]["val"] == "b"

    row = _all(db_conn, "SELECT * FROM releases WHERE release_id = %s", (release.release_id,))[0]
    assert row["run_id"] == scratch
    assert row["row_counts"]["parents"] == {"inserted": 1, "updated": 1, "deleted": 0}


@pytest.mark.integration
def test_a_removed_parent_records_its_children_before_the_cascade(db_conn, scratch, locked):
    with db_conn.cursor() as cur:
        cur.execute(f"DELETE FROM {CAND}.parents WHERE parent_id = 'p2'")
        cur.execute(f"DELETE FROM {CAND}.children WHERE parent_id = 'p2'")

    release = _publish(locked, scratch)

    deletions = _all(
        db_conn,
        "SELECT table_name, row_key FROM release_deletions WHERE release_id = %s "
        "ORDER BY table_name",
        (release.release_id,),
    )
    assert [(d["table_name"], d["row_key"]) for d in deletions] == [
        ("children", {"parent_id": "p2", "n": 1}),
        ("parents", {"parent_id": "p2"}),
    ]


@pytest.mark.integration
def test_a_child_left_without_its_parent_publishes_nothing(db_conn, scratch, locked):
    with db_conn.cursor() as cur:
        cur.execute(f"DELETE FROM {CAND}.parents WHERE parent_id = 'p2'")
        cur.execute(f"UPDATE {CAND}.parents SET label = 'UN' WHERE parent_id = 'p1'")

    with pytest.raises(psycopg2.errors.ForeignKeyViolation):
        _publish(locked, scratch)

    assert _parents(db_conn)["p1"]["label"] == "un"
    assert ("p2", 1) in _children(db_conn)
    assert not _all(db_conn, "SELECT 1 FROM releases WHERE run_id = %s", (scratch,))


@pytest.mark.integration
def test_an_unchanged_candidate_writes_nothing_and_no_release(db_conn, scratch, locked):
    with db_conn.cursor() as cur:
        cur.execute(f"UPDATE {CAND}.parents SET ingested_at = NOW()")
        cur.execute(f"UPDATE {CAND}.children SET ingested_at = NOW()")

    assert _publish(locked, scratch) is None

    assert not _all(db_conn, "SELECT 1 FROM releases WHERE run_id = %s", (scratch,))
    assert {r["last_release_id"] for r in _parents(db_conn).values()} == {0}
    assert {r["ingested_at"].year for r in _parents(db_conn).values()} == {2026}
    assert {r["ingested_at"].month for r in _parents(db_conn).values()} == {1}


@pytest.mark.integration
def test_an_unchanged_copy_of_the_real_tables_writes_no_release(db_conn, scratch, locked):
    with db_conn.cursor() as cur:
        cur.execute("DROP SCHEMA IF EXISTS candidate CASCADE; CREATE SCHEMA candidate")
        for table in PUBLISHED_TABLES:
            name = sql.Identifier(table.name)
            cur.execute(
                sql.SQL(
                    "CREATE TABLE candidate.{} (LIKE public.{} INCLUDING ALL); "
                    "INSERT INTO candidate.{} SELECT * FROM public.{}"
                ).format(name, name, name, name)
            )
    try:
        assert publish(locked, scratch) is None
    finally:
        with db_conn.cursor() as cur:
            cur.execute("DROP SCHEMA candidate CASCADE")
    assert not _all(db_conn, "SELECT 1 FROM releases WHERE run_id = %s", (scratch,))


@pytest.mark.integration
def test_a_candidate_with_other_columns_is_refused_before_any_write(db_conn, scratch, locked):
    with db_conn.cursor() as cur:
        cur.execute(f"UPDATE {CAND}.parents SET label = 'UN' WHERE parent_id = 'p1'")
        cur.execute(f"ALTER TABLE {CAND}.children DROP COLUMN val")

    with pytest.raises(CandidateMismatch, match="children"):
        _publish(locked, scratch)

    assert _parents(db_conn)["p1"]["label"] == "un"
    assert not _all(db_conn, "SELECT 1 FROM releases WHERE run_id = %s", (scratch,))


@pytest.mark.integration
def test_publication_needs_the_ingestion_lock(db_conn, scratch):
    conn = _connect(autocommit=False)
    try:
        with pytest.raises(IngestionLockNotHeld):
            _publish(conn, scratch)
    finally:
        conn.close()


@pytest.mark.integration
def test_an_interrupted_publication_leaves_readers_on_the_previous_release(
    db_conn, scratch, locked
):
    with db_conn.cursor() as cur:
        cur.execute(f"UPDATE {CAND}.parents SET label = 'UN' WHERE parent_id = 'p1'")
        cur.execute(f"UPDATE {CAND}.children SET val = 'A' WHERE parent_id = 'p1' AND n = 1")

    blocker = _connect(autocommit=False)
    with blocker.cursor() as cur:
        cur.execute(f"SELECT 1 FROM {PUB}.children WHERE parent_id = 'p1' AND n = 1 FOR UPDATE")

    publisher_pid = locked.get_backend_pid()
    outcome: list[BaseException] = []

    def run():
        try:
            _publish(locked, scratch)
        except BaseException as exc:
            outcome.append(exc)

    thread = threading.Thread(target=run)
    thread.start()
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            waiting = _all(
                db_conn,
                "SELECT 1 FROM pg_stat_activity WHERE pid = %s AND wait_event_type = 'Lock'",
                (publisher_pid,),
            )
            if waiting:
                break
            time.sleep(0.05)
        else:
            pytest.fail("the publication never reached the locked row")

        assert _parents(db_conn)["p1"]["label"] == "un"

        _all(db_conn, "SELECT pg_terminate_backend(%s)", (publisher_pid,))
        thread.join(timeout=10)
    finally:
        blocker.rollback()
        blocker.close()

    assert outcome and isinstance(outcome[0], psycopg2.Error)
    assert _parents(db_conn)["p1"]["label"] == "un"
    assert _children(db_conn)[("p1", 1)]["val"] == "a"
    assert {r["last_release_id"] for r in _parents(db_conn).values()} == {0}
    assert not _all(db_conn, "SELECT 1 FROM releases WHERE run_id = %s", (scratch,))
