"""
Integration tests for GET /agenda's SQL (MON-212, ADR-030).

Exercises the real query against a live Postgres — a mocked cursor can't
catch a date-vs-timestamp comparison bug or IN-clause tuple binding.
"""

import os
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

import psycopg2
import pytest
from fastapi.testclient import TestClient

from api.main import app
from api.routers.agenda import _AGENDA_QUERY
from scripts._runs import record_step
from scripts.ingest_agenda import upsert_agenda_items
from scripts.run_ingestion_prod import visible_agenda_count
from tests.integration.conftest import AGENDA_STEP, ingestion_run

_AGENDA_UPSERT = """
INSERT INTO agenda_items (
    point_uid, reunion_uid, sitting_start, objet, dossier_id,
    reunion_etat, point_etat, last_seen_at, last_seen_run_id
) VALUES (
    %(point_uid)s, %(reunion_uid)s, %(sitting_start)s, %(objet)s, %(dossier_id)s,
    %(reunion_etat)s, %(point_etat)s, NOW(), %(run_id)s
)
ON CONFLICT (point_uid) DO UPDATE SET
    sitting_start    = EXCLUDED.sitting_start,
    reunion_etat     = EXCLUDED.reunion_etat,
    point_etat       = EXCLUDED.point_etat,
    last_seen_at     = EXCLUDED.last_seen_at,
    last_seen_run_id = EXCLUDED.last_seen_run_id
"""

_VOTE_UPSERT = """
INSERT INTO votes (vote_id, voted_at, vote_title, result, dossier_id)
VALUES (%(vote_id)s, %(voted_at)s, 'Vote de test agenda', 'adopté', %(dossier_id)s)
ON CONFLICT (vote_id) DO UPDATE SET
    voted_at    = EXCLUDED.voted_at,
    dossier_id  = EXCLUDED.dossier_id
"""


def _run_query(cur, from_date: date, to_date: date) -> list[dict]:
    cur.execute(
        _AGENDA_QUERY,
        (from_date, to_date + timedelta(days=1)),
    )
    return cur.fetchall()


@pytest.fixture
def _cleanup_agenda(db_conn):
    yield
    with db_conn.cursor() as cur:
        cur.execute("DELETE FROM agenda_items WHERE point_uid LIKE 'IT-AGENDA-%'")
        cur.execute("DELETE FROM votes WHERE vote_id LIKE 'VT-AGENDA-%'")
        cur.execute("DELETE FROM dossiers WHERE dossier_uid LIKE 'DLR-AGENDA-%'")


@pytest.mark.integration
def test_dossier_links_to_earlier_same_day_scrutin(db_conn, _cleanup_agenda):
    """A same-day scrutin still links (ADR-030 §4: 'sitting date', not sitting time)."""
    now = datetime.now(timezone.utc)
    with db_conn.cursor() as cur:
        run_id = ingestion_run(cur, AGENDA_STEP)
        cur.execute(
            _AGENDA_UPSERT,
            {
                "point_uid": "IT-AGENDA-SAMEDAY",
                "reunion_uid": "RU-AGENDA-SAMEDAY",
                "sitting_start": now.replace(hour=15, minute=0, second=0, microsecond=0),
                "objet": "Vote solennel",
                "dossier_id": "DLR-AGENDA-1",
                "reunion_etat": "Confirmé",
                "point_etat": None,
                "run_id": run_id,
            },
        )
        cur.execute(
            _VOTE_UPSERT,
            {
                "vote_id": "VT-AGENDA-EARLIER",
                # Earlier the same day than the point's 15:00 slot.
                "voted_at": now.replace(hour=9, minute=0, second=0, microsecond=0),
                "dossier_id": "DLR-AGENDA-1",
            },
        )
        rows = _run_query(cur, now.date(), now.date())
        row = next(r for r in rows if r["point_uid"] == "IT-AGENDA-SAMEDAY")
        assert row["vote_id"] == "VT-AGENDA-EARLIER"


@pytest.mark.integration
def test_dossier_does_not_link_to_earlier_day_scrutin(db_conn, _cleanup_agenda):
    """A scrutin from a strictly earlier day must not link (an unrelated earlier reading)."""
    now = datetime.now(timezone.utc)
    with db_conn.cursor() as cur:
        run_id = ingestion_run(cur, AGENDA_STEP)
        cur.execute(
            _AGENDA_UPSERT,
            {
                "point_uid": "IT-AGENDA-PASTVOTE",
                "reunion_uid": "RU-AGENDA-PASTVOTE",
                "sitting_start": now,
                "objet": "Vote solennel",
                "dossier_id": "DLR-AGENDA-2",
                "reunion_etat": "Confirmé",
                "point_etat": None,
                "run_id": run_id,
            },
        )
        cur.execute(
            _VOTE_UPSERT,
            {
                "vote_id": "VT-AGENDA-PAST",
                "voted_at": now - timedelta(days=5),
                "dossier_id": "DLR-AGENDA-2",
            },
        )
        rows = _run_query(cur, now.date(), now.date())
        row = next(r for r in rows if r["point_uid"] == "IT-AGENDA-PASTVOTE")
        assert row["vote_id"] is None


@pytest.mark.integration
def test_cancelled_reunion_excluded(db_conn, _cleanup_agenda):
    now = datetime.now(timezone.utc)
    with db_conn.cursor() as cur:
        run_id = ingestion_run(cur, AGENDA_STEP)
        cur.execute(
            _AGENDA_UPSERT,
            {
                "point_uid": "IT-AGENDA-CANCELLED",
                "reunion_uid": "RU-AGENDA-CANCELLED",
                "sitting_start": now,
                "objet": "Texte annulé",
                "dossier_id": None,
                "reunion_etat": "Annulé",
                "point_etat": None,
                "run_id": run_id,
            },
        )
        rows = _run_query(cur, now.date(), now.date())
        assert all(r["point_uid"] != "IT-AGENDA-CANCELLED" for r in rows)


@pytest.mark.integration
def test_stale_item_excluded(db_conn, _cleanup_agenda):
    """An item the latest completed run did not see is invisible regardless of etat (ADR-030 §2)."""
    now = datetime.now(timezone.utc)
    with db_conn.cursor() as cur:
        stale_run = ingestion_run(cur, AGENDA_STEP)
        run_id = ingestion_run(cur, AGENDA_STEP)
        # The later run saw the fresh row only, so the stale one was dropped.
        cur.execute(
            _AGENDA_UPSERT,
            {
                "point_uid": "IT-AGENDA-FRESH",
                "reunion_uid": "RU-AGENDA-FRESH",
                "sitting_start": now,
                "objet": "Item frais",
                "dossier_id": None,
                "reunion_etat": "Confirmé",
                "point_etat": None,
                "run_id": run_id,
            },
        )
        cur.execute(
            _AGENDA_UPSERT,
            {
                "point_uid": "IT-AGENDA-STALE",
                "reunion_uid": "RU-AGENDA-STALE",
                "sitting_start": now,
                "objet": "Item disparu",
                "dossier_id": None,
                "reunion_etat": "Confirmé",
                "point_etat": None,
                "run_id": stale_run,
            },
        )
        rows = _run_query(cur, now.date(), now.date())
        assert all(r["point_uid"] != "IT-AGENDA-STALE" for r in rows)


@pytest.mark.integration
def test_item_carries_its_dossier_title(db_conn, _cleanup_agenda):
    """The bill's short title comes from `dossiers` (#525); no dossier row, no title."""
    now = datetime.now(timezone.utc)
    with db_conn.cursor() as cur:
        run_id = ingestion_run(cur, AGENDA_STEP)
        cur.execute(
            "INSERT INTO dossiers (dossier_uid, titre, status, last_seen_at) "
            "VALUES ('DLR-AGENDA-TITLE', 'Fraudes sociales et fiscales', 'en_cours', %s)",
            (now,),
        )
        for uid, dossier in (
            ("IT-AGENDA-TITLED", "DLR-AGENDA-TITLE"),
            ("IT-AGENDA-NOTITLE", "DLR-AGENDA-NONE"),
        ):
            cur.execute(
                _AGENDA_UPSERT,
                {
                    "point_uid": uid,
                    "reunion_uid": f"RU-{uid}",
                    "sitting_start": now,
                    "objet": "Discussion générale",
                    "dossier_id": dossier,
                    "reunion_etat": "Confirmé",
                    "point_etat": None,
                    "run_id": run_id,
                },
            )
        rows = {r["point_uid"]: r for r in _run_query(cur, now.date(), now.date())}
        assert rows["IT-AGENDA-TITLED"]["dossier_title"] == "Fraudes sociales et fiscales"
        assert rows["IT-AGENDA-NOTITLE"]["dossier_title"] is None


# --- Visibility by run (#684) ----------------------------------------------
#
# An item is shown when the latest completed agenda run that wrote items saw it,
# or a later run did. These tests write through the real upsert and read through
# the real endpoint, so the rule holds for the code that runs in production.


def _agenda_record(point_uid: str, sitting_start: datetime) -> dict:
    return {
        "point_uid": point_uid,
        "reunion_uid": f"RU-{point_uid}",
        "sitting_start": sitting_start,
        "sitting_end": None,
        "objet": f"Discussion du texte de test {point_uid}",
        "point_type": "Discussion",
        "travaux_nature": None,
        "procedure_label": None,
        "dossier_id": None,
        "reunion_etat": "Confirmé",
        "point_etat": None,
        "published_at": None,
        "cancelled_at": None,
        "objet_hash": f"hash-{point_uid}",
    }


@pytest.fixture
def agenda_api(db_conn, _cleanup_agenda):
    with (
        patch("scripts.ingest_agenda.DATABASE_URL", os.environ["DATABASE_URL"]),
        patch("api.main._warm_sql_pool"),
        TestClient(app) as client,
    ):
        yield client


def _shown(client, day: date) -> set[str]:
    resp = client.get("/agenda", params={"from": day.isoformat(), "to": day.isoformat()})
    assert resp.status_code == 200
    return {i["point_uid"] for d in resp.json()["days"] for i in d["items"]}


_BATCH_A = ("IT-AGENDA-BATCH-A1", "IT-AGENDA-BATCH-A2")
_BATCH_B = ("IT-AGENDA-BATCH-B1",)


def _sitting() -> datetime:
    return datetime.now(timezone.utc).replace(hour=12, minute=0, second=0, microsecond=0)


def _agenda_step_ended(db_conn, run_id: int, succeeded: bool = True) -> None:
    record_step(db_conn, run_id, AGENDA_STEP, succeeded=succeeded, critical=False, duration_s=None)


@pytest.mark.integration
def test_one_transaction_run_shows_every_item(agenda_api, db_conn):
    """Both halves of a run written in one upsert are all on the feed."""
    sitting = _sitting()
    with db_conn.cursor() as cur:
        run_id = ingestion_run(cur, AGENDA_STEP)
    upsert_agenda_items([_agenda_record(uid, sitting) for uid in _BATCH_A + _BATCH_B], run_id)

    assert set(_BATCH_A + _BATCH_B) <= _shown(agenda_api, sitting.date())


@pytest.mark.integration
def test_a_run_committed_in_two_transactions_shows_both_batches(agenda_api, db_conn):
    """Every batch of a run carries its run id, so none of them hides another.

    Under the timestamp rule this run lost its first batch: each commit stamped
    its own NOW() and only the latest stamp was shown.
    """
    sitting = _sitting()
    with db_conn.cursor() as cur:
        run_id = ingestion_run(cur)
    upsert_agenda_items([_agenda_record(uid, sitting) for uid in _BATCH_A], run_id)
    upsert_agenda_items([_agenda_record(uid, sitting) for uid in _BATCH_B], run_id)
    assert set(_BATCH_A + _BATCH_B) <= _shown(agenda_api, sitting.date())

    _agenda_step_ended(db_conn, run_id)
    assert set(_BATCH_A + _BATCH_B) <= _shown(agenda_api, sitting.date())


@pytest.mark.integration
def test_a_dropped_item_leaves_once_the_next_run_completes(agenda_api, db_conn):
    """An item the feed withdrew stays until the run that missed it succeeds."""
    sitting = _sitting()
    with db_conn.cursor() as cur:
        first = ingestion_run(cur, AGENDA_STEP)
    upsert_agenda_items([_agenda_record(uid, sitting) for uid in _BATCH_A + _BATCH_B], first)

    with db_conn.cursor() as cur:
        second = ingestion_run(cur)
    upsert_agenda_items([_agenda_record(uid, sitting) for uid in _BATCH_A], second)
    assert set(_BATCH_A + _BATCH_B) <= _shown(agenda_api, sitting.date())

    _agenda_step_ended(db_conn, second)
    shown = _shown(agenda_api, sitting.date())
    assert set(_BATCH_A) <= shown
    assert shown.isdisjoint(_BATCH_B)


@pytest.mark.integration
def test_a_failed_agenda_step_withdraws_nothing(agenda_api, db_conn):
    """A run whose agenda step failed after its upsert committed hides nothing."""
    sitting = _sitting()
    with db_conn.cursor() as cur:
        first = ingestion_run(cur, AGENDA_STEP)
    upsert_agenda_items([_agenda_record(uid, sitting) for uid in _BATCH_A + _BATCH_B], first)

    with db_conn.cursor() as cur:
        failed = ingestion_run(cur)
        cur.execute(
            "INSERT INTO ingestion_run_steps (run_id, step, status, critical) "
            "VALUES (%s, %s, 'failed', FALSE)",
            (failed, AGENDA_STEP),
        )
    upsert_agenda_items([_agenda_record(uid, sitting) for uid in _BATCH_A], failed)

    assert set(_BATCH_A + _BATCH_B) <= _shown(agenda_api, sitting.date())


@pytest.mark.integration
def test_a_completed_run_that_wrote_nothing_changes_nothing(agenda_api, db_conn):
    """As under the timestamp rule, an empty run leaves the previous items up."""
    sitting = _sitting()
    with db_conn.cursor() as cur:
        run_id = ingestion_run(cur, AGENDA_STEP)
    upsert_agenda_items([_agenda_record(uid, sitting) for uid in _BATCH_A], run_id)

    with db_conn.cursor() as cur:
        empty = ingestion_run(cur)
    _agenda_step_ended(db_conn, empty)

    assert set(_BATCH_A) <= _shown(agenda_api, sitting.date())


@pytest.mark.parametrize("third_run_ends", ["in progress", "failed"])
@pytest.mark.integration
def test_a_withdrawn_item_stays_gone_when_a_later_run_restamps_the_rest(
    agenda_api, db_conn, third_run_ends
):
    """Run 2 withdrew B; run 3 restamps A and has not succeeded: B stays hidden.

    No item carries run 2's id any more, so a cutoff read from the items would
    fall back to run 1 and bring B back. The cutoff is read from run 2's
    `rows_seen`, written when its step ended and never changed since.
    """
    sitting = _sitting()
    a, b = _BATCH_A[0], _BATCH_B[0]
    for uids in ((a, b), (a,)):
        with db_conn.cursor() as cur:
            run_id = ingestion_run(cur)
        upsert_agenda_items([_agenda_record(uid, sitting) for uid in uids], run_id)
        _agenda_step_ended(db_conn, run_id)

    with db_conn.cursor() as cur:
        third = ingestion_run(cur)
    upsert_agenda_items([_agenda_record(a, sitting)], third)
    if third_run_ends == "failed":
        _agenda_step_ended(db_conn, third, succeeded=False)

    shown = _shown(agenda_api, sitting.date())
    assert a in shown
    assert b not in shown


@pytest.mark.integration
def test_visible_agenda_count_matches_what_the_feed_shows(db_conn, _cleanup_agenda):
    """The cache scope's withdrawn-item check counts what GET /agenda shows (#684).

    Before #684 it counted cancelled items too, so dropping an item the API
    already hid still purged the agenda pages.
    """
    now = datetime.now(timezone.utc)
    with db_conn.cursor() as cur:
        run_id = ingestion_run(cur, AGENDA_STEP)
        for uid, etat in (("IT-AGENDA-COUNT-OK", "Confirmé"), ("IT-AGENDA-COUNT-OFF", "Annulé")):
            cur.execute(
                _AGENDA_UPSERT,
                {
                    "point_uid": uid,
                    "reunion_uid": f"RU-{uid}",
                    "sitting_start": now,
                    "objet": "Texte de test",
                    "dossier_id": None,
                    "reunion_etat": etat,
                    "point_etat": None,
                    "run_id": run_id,
                },
            )
    # A plain connection, as run_ingestion_prod.py's own: db_conn returns dict rows.
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        assert visible_agenda_count(conn) == 1
    finally:
        conn.close()
