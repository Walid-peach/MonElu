"""
Integration tests for the ingestion run ledger (#684, ADR-030 as amended).

The orchestrator runs for real against the test database, with only its
subprocesses and downloads stubbed: what it writes to `ingestion_runs` and
`ingestion_run_steps` is read back with the queries an operator would use.
"""

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import psycopg2
import psycopg2.extras
import pytest

from api.agenda_visibility import CANCELLED_STATES
from api.agenda_visibility import visible_agenda_predicate as new_predicate
from api.routers.agenda import _AGENDA_QUERY
from api.routers.lois import SQL_ACTES
from scripts import ingest_agenda
from scripts._runs import (
    INGESTION_LOCK_KEY,
    LAST_RUNS_SQL,
    IngestionLockBusy,
)
from scripts.run_ingestion_prod import main

MIGRATION = Path(__file__).resolve().parents[2] / "data" / "migrations" / "025_ingestion_runs.sql"

_CANCELLED = ", ".join(f"'{state}'" for state in CANCELLED_STATES)
TIMESTAMP_PREDICATE = (
    "a.last_seen_at = (SELECT MAX(last_seen_at) FROM agenda_items)"
    f" AND a.reunion_etat NOT IN ({_CANCELLED})"
    f" AND (a.point_etat IS NULL OR a.point_etat NOT IN ({_CANCELLED}))"
)
TIMESTAMP_ACTES = SQL_ACTES.replace(
    "a.last_seen_run_id >= d.last_seen_run_id", "a.last_seen_at >= d.last_seen_at"
)


class _Result:
    def __init__(self, returncode: int):
        self.returncode = returncode


def _run_pipeline(failing_script: str | None = None, calls: list | None = None) -> None:
    def fake_run(cmd, **kwargs):
        if calls is not None:
            calls.append(cmd)
        return _Result(1 if os.path.basename(cmd[1]) == failing_script else 0)

    with (
        patch("scripts.run_ingestion_prod.subprocess.run", side_effect=fake_run),
        patch("scripts.run_ingestion_prod._download_zips", return_value=("a.zip", "b.zip")),
        patch.dict(os.environ, {"GITHUB_OUTPUT": ""}),
        patch("sys.argv", ["run_ingestion_prod.py", "--since", "2026-01-01"]),
    ):
        main()


def _last_runs(db_conn, n: int) -> list[dict]:
    with db_conn.cursor() as cur:
        cur.execute(LAST_RUNS_SQL, (n,))
        return cur.fetchall()


@pytest.mark.integration
def test_the_last_three_runs_are_one_query_away(db_conn):
    """A clean run, one with a failed non-critical step, one with a failed critical step."""
    _run_pipeline()
    _run_pipeline(failing_script="ingest_agenda.py")
    with pytest.raises(RuntimeError, match="Votes failed"):
        _run_pipeline(failing_script="ingest_votes.py")

    failed, partial, succeeded = _last_runs(db_conn, 3)

    assert [failed["status"], partial["status"], succeeded["status"]] == [
        "failed",
        "partial",
        "succeeded",
    ]
    assert all(run["finished_at"] is not None for run in (failed, partial, succeeded))
    assert succeeded["cache_scope_summary"]

    agenda = next(s for s in partial["steps"] if s["step"] == "ingest_agenda")
    assert agenda["status"] == "failed"
    assert agenda["critical"] is False
    assert {s["status"] for s in partial["steps"] if s["step"] != "ingest_agenda"} == {"succeeded"}

    assert [(s["step"], s["status"]) for s in failed["steps"]] == [
        ("ingest_deputies", "succeeded"),
        ("ingest_votes", "failed"),
    ]


@pytest.mark.integration
def test_the_feeds_are_told_which_run_they_belong_to(db_conn):
    calls: list = []
    _run_pipeline(calls=calls)
    run_id = _last_runs(db_conn, 1)[0]["run_id"]

    by_script = {os.path.basename(cmd[1]): cmd[2:] for cmd in calls}
    for script in ("ingest_agenda.py", "ingest_dossiers.py"):
        args = by_script[script]
        assert args[args.index("--run-id") + 1] == str(run_id)


@pytest.mark.integration
def test_a_run_that_died_is_closed_by_the_next(db_conn):
    with db_conn.cursor() as cur:
        cur.execute("INSERT INTO ingestion_runs DEFAULT VALUES RETURNING run_id")
        dead = cur.fetchone()["run_id"]

    _run_pipeline()

    with db_conn.cursor() as cur:
        cur.execute("SELECT status, finished_at FROM ingestion_runs WHERE run_id = %s", (dead,))
        row = cur.fetchone()
    assert row["status"] == "failed"
    assert row["finished_at"] is not None


def _agenda_main(argv: list[str]) -> None:
    sitting = datetime.now(timezone.utc).replace(hour=12, minute=0, second=0, microsecond=0)
    record = {
        "point_uid": "IT-RUNS-ALONE",
        "reunion_uid": "RU-IT-RUNS-ALONE",
        "sitting_start": sitting,
        "sitting_end": None,
        "objet": "Discussion du texte de test",
        "point_type": "Discussion",
        "travaux_nature": None,
        "procedure_label": None,
        "dossier_id": None,
        "reunion_etat": "Confirmé",
        "point_etat": None,
        "published_at": None,
        "cancelled_at": None,
        "objet_hash": "hash-alone",
    }
    with (
        patch.object(ingest_agenda, "DATABASE_URL", os.environ["DATABASE_URL"]),
        patch.object(ingest_agenda, "fetch_all_reunions", return_value=[]),
        patch.object(ingest_agenda, "parse_reunions", return_value=[record]),
        patch("sys.argv", ["ingest_agenda.py", *argv]),
    ):
        ingest_agenda.main()


@pytest.fixture
def _cleanup_alone(db_conn):
    yield
    with db_conn.cursor() as cur:
        cur.execute("DELETE FROM agenda_items WHERE point_uid = 'IT-RUNS-ALONE'")


@pytest.mark.integration
def test_a_feed_run_on_its_own_is_a_run_of_its_own(db_conn, _cleanup_alone):
    _agenda_main([])

    run = _last_runs(db_conn, 1)[0]
    assert run["status"] == "succeeded"
    assert [(s["step"], s["status"]) for s in run["steps"]] == [("ingest_agenda", "succeeded")]
    with db_conn.cursor() as cur:
        cur.execute("SELECT last_seen_run_id FROM agenda_items WHERE point_uid = 'IT-RUNS-ALONE'")
        assert cur.fetchone()["last_seen_run_id"] == run["run_id"]


@pytest.mark.integration
def test_a_feed_that_fails_on_its_own_records_the_failure(db_conn, _cleanup_alone):
    with (
        patch.object(ingest_agenda, "upsert_agenda_items", side_effect=SystemExit(1)),
        pytest.raises(SystemExit),
    ):
        _agenda_main([])

    run = _last_runs(db_conn, 1)[0]
    assert run["status"] == "failed"
    assert [(s["step"], s["status"]) for s in run["steps"]] == [("ingest_agenda", "failed")]


@pytest.mark.integration
def test_a_feed_given_a_run_id_writes_no_run_of_its_own(db_conn, _cleanup_alone):
    with db_conn.cursor() as cur:
        cur.execute("INSERT INTO ingestion_runs DEFAULT VALUES RETURNING run_id")
        run_id = cur.fetchone()["run_id"]

    _agenda_main(["--run-id", str(run_id)])

    assert _last_runs(db_conn, 1)[0]["run_id"] == run_id
    with db_conn.cursor() as cur:
        cur.execute(
            "UPDATE ingestion_runs SET status = 'failed', finished_at = NOW() WHERE run_id = %s",
            (run_id,),
        )
        cur.execute("SELECT last_seen_run_id FROM agenda_items WHERE point_uid = 'IT-RUNS-ALONE'")
        assert cur.fetchone()["last_seen_run_id"] == run_id


def _max_run_id(db_conn) -> int:
    with db_conn.cursor() as cur:
        cur.execute("SELECT COALESCE(MAX(run_id), 0) AS run_id FROM ingestion_runs")
        return cur.fetchone()["run_id"]


@pytest.mark.integration
def test_a_feed_on_its_own_waits_its_turn_while_the_pipeline_runs(db_conn, _cleanup_alone):
    """A second session holding the lock, as the pipeline does, keeps the feed out."""
    before = _max_run_id(db_conn)
    pipeline = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        with pipeline.cursor() as cur:
            cur.execute("SELECT pg_advisory_lock(%s)", (INGESTION_LOCK_KEY,))
        with pytest.raises(IngestionLockBusy):
            _agenda_main([])
    finally:
        pipeline.close()

    assert _max_run_id(db_conn) == before
    with db_conn.cursor() as cur:
        cur.execute("SELECT 1 FROM agenda_items WHERE point_uid = 'IT-RUNS-ALONE'")
        assert cur.fetchone() is None


@pytest.mark.integration
def test_the_pipeline_leaves_a_live_feed_run_alone(db_conn, _cleanup_alone):
    """The pipeline started while a feed runs on its own exits without touching its run."""
    seen: dict = {}

    def upsert_while_the_pipeline_starts(records, run_id):
        with pytest.raises(SystemExit) as exited:
            _run_pipeline()
        seen["exit_code"] = exited.value.code
        with db_conn.cursor() as cur:
            cur.execute("SELECT status FROM ingestion_runs WHERE run_id = %s", (run_id,))
            seen["status_meanwhile"] = cur.fetchone()["status"]
        seen["latest_meanwhile"] = _max_run_id(db_conn)
        seen["run_id"] = run_id

    with patch.object(
        ingest_agenda, "upsert_agenda_items", side_effect=upsert_while_the_pipeline_starts
    ):
        _agenda_main([])

    assert seen["exit_code"] == 0
    assert seen["status_meanwhile"] == "running"
    assert seen["latest_meanwhile"] == seen["run_id"]
    assert _last_runs(db_conn, 1)[0]["status"] == "succeeded"


_NOW = datetime(2031, 6, 2, 9, 0, tzinfo=timezone.utc)
_LEGACY_ITEMS = [
    ("IT-LEGACY-SEEN-1", "Confirmé", None, _NOW),
    ("IT-LEGACY-SEEN-2", "Confirmé", "Confirmé", _NOW),
    ("IT-LEGACY-CANCELLED", "Annulé", None, _NOW),
    ("IT-LEGACY-POINT-OFF", "Confirmé", "Supprimé", _NOW),
    ("IT-LEGACY-DROPPED", "Confirmé", None, _NOW - timedelta(days=1)),
]
_LEGACY_DOSSIER = "IT-LEGACY-DOSSIER"
_LEGACY_ACTES = [
    ("IT-LEGACY-ACTE-SEEN", _NOW),
    ("IT-LEGACY-ACTE-DROPPED", _NOW - timedelta(days=1)),
]


def _seed_legacy(cur) -> None:
    cur.execute("DELETE FROM agenda_items")
    cur.execute("DELETE FROM ingestion_run_steps")
    cur.execute("DELETE FROM ingestion_runs WHERE run_id = 0")
    for uid, reunion_etat, point_etat, seen in _LEGACY_ITEMS:
        cur.execute(
            "INSERT INTO agenda_items (point_uid, reunion_uid, sitting_start, objet, "
            "reunion_etat, point_etat, last_seen_at) VALUES (%s, %s, %s, 'Texte', %s, %s, %s)",
            (uid, f"RU-{uid}", _NOW, reunion_etat, point_etat, seen),
        )
    cur.execute(
        "INSERT INTO dossiers (dossier_uid, titre, status, last_seen_at) "
        "VALUES (%s, 'Dossier hérité', 'en_cours', %s)",
        (_LEGACY_DOSSIER, _NOW),
    )
    for ordinal, (acte_uid, seen) in enumerate(_LEGACY_ACTES):
        cur.execute(
            "INSERT INTO dossier_actes (dossier_uid, acte_uid, depth, ordinal, code_acte, "
            "last_seen_at) VALUES (%s, %s, 0, %s, 'AN1', %s)",
            (_LEGACY_DOSSIER, acte_uid, ordinal, seen),
        )


def _shown(cur, predicate: str, actes_sql: str) -> tuple[list[str], list[str]]:
    query = _AGENDA_QUERY.replace(new_predicate("a"), predicate)
    cur.execute(query, (_NOW.date(), _NOW.date() + timedelta(days=1)))
    agenda = [r["point_uid"] for r in cur.fetchall()]
    cur.execute(actes_sql, {"dossier_uid": _LEGACY_DOSSIER})
    actes = [r["acte_uid"] for r in cur.fetchall()]
    return agenda, actes


@pytest.mark.integration
def test_the_migration_shows_what_the_timestamp_rule_showed(db_conn):
    """GET /agenda and the bill parcours show the same rows before and after 025.

    Rows written before migration 025 carry no run id. Its backfill gives the
    ones the timestamp rule showed the legacy run 0, the only run on record at
    that point, which the test reproduces by emptying the step history. The test runs in one
    transaction on its own connection and rolls back, so it can empty the agenda
    and replay the migration without disturbing any other test.
    """
    assert new_predicate("a") in _AGENDA_QUERY
    conn = psycopg2.connect(
        os.environ["DATABASE_URL"], cursor_factory=psycopg2.extras.RealDictCursor
    )
    try:
        with conn.cursor() as cur:
            _seed_legacy(cur)
            before = _shown(cur, TIMESTAMP_PREDICATE, TIMESTAMP_ACTES)

            cur.execute(MIGRATION.read_text())
            after = _shown(cur, new_predicate("a"), SQL_ACTES)

            cur.execute(MIGRATION.read_text())
            replayed = _shown(cur, new_predicate("a"), SQL_ACTES)
    finally:
        conn.rollback()
        conn.close()

    assert before == (
        ["IT-LEGACY-SEEN-1", "IT-LEGACY-SEEN-2"],
        ["IT-LEGACY-ACTE-SEEN"],
    )
    assert after == before
    assert replayed == before
