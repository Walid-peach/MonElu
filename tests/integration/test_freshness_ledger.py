"""The freshness address read against the real ledger (#795, review of PR #820).

A feed refreshed on its own (`run_alone`) opens a successful run of its own. It
must never stand in for the daily pipeline: with Friday's pipeline, Monday's
agenda refreshed alone and no Monday pipeline, only `pipeline_run` is red once
the 06:00 slot is past its grace.
"""

import datetime as dt
import os

import psycopg2
import psycopg2.extras
import pytest

from api import freshness

UTC = dt.UTC


def _first_weekday_of_next_january(weekday: int) -> dt.datetime:
    day = dt.datetime(dt.datetime.now(UTC).year + 2, 1, 1, tzinfo=UTC)
    return day + dt.timedelta(days=(weekday - day.weekday()) % 7)


FRIDAY = _first_weekday_of_next_january(4)
MONDAY = FRIDAY + dt.timedelta(days=3)


def _open_run(cur, finished_at: dt.datetime, steps: list[str]) -> int:
    cur.execute(
        "INSERT INTO ingestion_runs (started_at, finished_at, status) "
        "VALUES (%s, %s, 'succeeded') RETURNING run_id",
        (finished_at - dt.timedelta(minutes=20), finished_at),
    )
    run_id = cur.fetchone()["run_id"]
    for step in steps:
        cur.execute(
            "INSERT INTO ingestion_run_steps (run_id, step, status, critical, finished_at) "
            "VALUES (%s, %s, 'succeeded', TRUE, %s)",
            (run_id, step, finished_at),
        )
    return run_id


@pytest.fixture
def ledger(db_conn):
    conn = psycopg2.connect(
        os.environ["DATABASE_URL"], cursor_factory=psycopg2.extras.RealDictCursor
    )
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()


@pytest.mark.integration
def test_a_feed_run_alone_never_hides_a_missed_daily_pipeline(ledger):
    friday_run = FRIDAY.replace(hour=6, minute=25)
    monday_agenda = MONDAY.replace(hour=8)
    with ledger.cursor() as cur:
        pipeline = _open_run(
            cur, friday_run, ["ingest_deputies", freshness.PIPELINE_STEP, "ingest_agenda"]
        )
        cur.execute(
            "INSERT INTO releases (run_id, published_at) VALUES (%s, %s)", (pipeline, friday_run)
        )
        _open_run(cur, monday_agenda, ["ingest_agenda"])
        cur.execute(
            "INSERT INTO votes (vote_id, voted_at, vote_title, vote_type, result) "
            "VALUES ('VTANR5L17V9795', %s, 'Vote de test 795', 'SPO', 'adopté')",
            (FRIDAY.replace(hour=16),),
        )

    moments = freshness.read_moments(ledger)
    assert (moments.run_source, moments.run_at) == ("ingestion_runs.finished_at", friday_run)

    body = freshness.evaluate(moments, MONDAY.replace(hour=3, minute=1) + dt.timedelta(days=1))
    statuses = {name: signal["status"] for name, signal in body["signals"].items()}
    assert statuses == {
        "pipeline_run": freshness.STALE,
        "publication": freshness.OK,
        "latest_vote": freshness.OK,
    }

    before_grace = freshness.evaluate(
        moments, MONDAY.replace(hour=2, minute=59) + dt.timedelta(days=1)
    )
    assert before_grace["signals"]["pipeline_run"]["status"] == freshness.OK
