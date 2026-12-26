"""The freshness address and its three signals (ADR-054 layer 10, #795)."""

from __future__ import annotations

import datetime as dt
import pathlib
from unittest.mock import patch

import pytest

from api import freshness
from api.freshness import MISSING, OK, RECESS, STALE, Moments, evaluate, last_scheduled_run

yaml = pytest.importorskip("yaml")

UTC = dt.UTC
WORKFLOWS = pathlib.Path(__file__).resolve().parents[2] / ".github" / "workflows"

TUESDAY_NOON = dt.datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
TUESDAY_RUN = dt.datetime(2026, 12, 15, 6, 25, tzinfo=UTC)


def _moments(**overrides) -> Moments:
    values = {
        "run_at": TUESDAY_RUN,
        "run_source": "ingestion_runs.finished_at",
        "publication_at": TUESDAY_RUN,
        "publication_source": "deputies.ingested_at",
        "vote_at": dt.datetime(2026, 12, 11, tzinfo=UTC),
    }
    values.update(overrides)
    return Moments(**values)


def _statuses(body: dict) -> dict[str, str]:
    return {name: signal["status"] for name, signal in body["signals"].items()}


def test_the_schedule_matches_the_ingestion_workflow():
    workflow = yaml.safe_load((WORKFLOWS / "ingest_prod.yml").read_text())
    crons = [entry["cron"] for entry in workflow[True]["schedule"]]
    assert crons == [freshness.INGEST_CRON]


@pytest.mark.parametrize(
    ("moment", "slot"),
    [
        (dt.datetime(2026, 12, 15, 5, 59, tzinfo=UTC), dt.datetime(2026, 12, 14, 6, tzinfo=UTC)),
        (dt.datetime(2026, 12, 15, 6, 0, tzinfo=UTC), dt.datetime(2026, 12, 15, 6, tzinfo=UTC)),
        (dt.datetime(2026, 12, 19, 9, 0, tzinfo=UTC), dt.datetime(2026, 12, 18, 6, tzinfo=UTC)),
        (dt.datetime(2026, 12, 21, 5, 0, tzinfo=UTC), dt.datetime(2026, 12, 18, 6, tzinfo=UTC)),
    ],
)
def test_last_scheduled_run_skips_weekends(moment, slot):
    assert last_scheduled_run(moment) == slot


def test_all_green_on_a_normal_weekday():
    body = evaluate(_moments(), TUESDAY_NOON)
    assert body["status"] == OK
    assert _statuses(body) == {"pipeline_run": OK, "publication": OK, "latest_vote": OK}
    assert body["signals"]["pipeline_run"]["source"] == "ingestion_runs.finished_at"


def test_a_missed_run_turns_the_run_signal_red_before_the_next_slot():
    yesterday = TUESDAY_RUN - dt.timedelta(days=1)
    before_grace = dt.datetime(2026, 12, 16, 2, 59, tzinfo=UTC)
    after_grace = dt.datetime(2026, 12, 16, 3, 0, tzinfo=UTC)
    assert _statuses(evaluate(_moments(run_at=yesterday), before_grace))["pipeline_run"] == OK
    body = evaluate(_moments(run_at=yesterday), after_grace)
    assert _statuses(body)["pipeline_run"] == STALE
    assert body["status"] == STALE


def test_the_grace_covers_a_late_github_start_but_not_a_whole_day():
    latest_start_seen = dt.timedelta(hours=20, minutes=15)
    assert latest_start_seen < freshness.RUN_GRACE < dt.timedelta(days=1)


def test_a_weekend_without_runs_stays_green():
    friday_run = dt.datetime(2026, 12, 18, 6, 25, tzinfo=UTC)
    monday_early = dt.datetime(2026, 12, 21, 8, 0, tzinfo=UTC)
    body = evaluate(_moments(run_at=friday_run, publication_at=friday_run), monday_early)
    assert _statuses(body)["pipeline_run"] == OK


def test_a_stale_publication_is_red_on_its_own():
    old = TUESDAY_NOON - freshness.PUBLICATION_MAX_AGE - dt.timedelta(minutes=1)
    body = evaluate(_moments(publication_at=old), TUESDAY_NOON)
    assert _statuses(body) == {"pipeline_run": OK, "publication": STALE, "latest_vote": OK}
    assert body["status"] == STALE


def test_a_stale_vote_is_red_during_the_session():
    old = TUESDAY_NOON - freshness.VOTE_MAX_AGE - dt.timedelta(days=1)
    body = evaluate(_moments(vote_at=old), TUESDAY_NOON)
    assert _statuses(body)["latest_vote"] == STALE
    assert body["status"] == STALE


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (dt.datetime(2026, 7, 14, 12, tzinfo=UTC), STALE),
        (dt.datetime(2026, 7, 15, 12, tzinfo=UTC), RECESS),
        (dt.datetime(2026, 9, 1, 12, tzinfo=UTC), RECESS),
        (dt.datetime(2026, 10, 14, 12, tzinfo=UTC), RECESS),
        (dt.datetime(2026, 10, 15, 12, tzinfo=UTC), STALE),
    ],
)
def test_the_summer_break_suspends_the_vote_signal(now, expected):
    old = now - dt.timedelta(days=60)
    body = evaluate(_moments(run_at=now, publication_at=now, vote_at=old), now)
    assert _statuses(body)["latest_vote"] == expected
    assert body["status"] == (OK if expected == RECESS else STALE)


def test_a_signal_with_no_row_is_missing_and_red():
    body = evaluate(_moments(run_at=None), TUESDAY_NOON)
    assert _statuses(body)["pipeline_run"] == MISSING
    assert body["status"] == STALE


class _Cursor:
    def __init__(self, answers: dict[str, object]):
        self.answers = answers
        self.queries: list[str] = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=()):
        self.queries.append(sql)
        self._last = next(value for key, value in self.answers.items() if key in sql)

    def fetchone(self):
        return {"value": self._last}


class _Conn:
    def __init__(self, cursor):
        self._cursor = cursor

    def cursor(self):
        return self._cursor


STAMP = dt.datetime(2026, 12, 15, 6, 20, tzinfo=UTC)


def _read(**answers) -> Moments:
    base = {
        "ingestion_runs') IS NOT NULL": True,
        "releases') IS NOT NULL": True,
        "FROM deputies": STAMP,
        "FROM ingestion_runs": TUESDAY_RUN,
        "FROM releases": None,
        "FROM votes": dt.datetime(2026, 12, 11, tzinfo=UTC),
    }
    base.update(answers)
    return freshness.read_moments(_Conn(_Cursor(base)))


def test_before_the_cutover_publication_reads_ingested_at():
    moments = _read()
    assert (moments.run_source, moments.run_at) == ("ingestion_runs.finished_at", TUESDAY_RUN)
    assert (moments.publication_source, moments.publication_at) == ("deputies.ingested_at", STAMP)


def test_after_the_cutover_publication_reads_releases():
    published = dt.datetime(2026, 12, 15, 6, 40, tzinfo=UTC)
    moments = _read(**{"FROM releases": published})
    assert (moments.publication_source, moments.publication_at) == (
        "releases.published_at",
        published,
    )


def test_without_ingestion_runs_the_run_signal_reads_ingested_at():
    moments = _read(**{"ingestion_runs') IS NOT NULL": False, "releases') IS NOT NULL": False})
    assert (moments.run_source, moments.run_at) == ("deputies.ingested_at", STAMP)
    assert moments.publication_source == "deputies.ingested_at"


def test_with_the_ledger_and_no_pipeline_run_the_run_signal_is_missing():
    moments = _read(**{"FROM ingestion_runs": None})
    assert (moments.run_source, moments.run_at) == ("ingestion_runs.finished_at", None)
    assert _statuses(evaluate(moments, TUESDAY_NOON))["pipeline_run"] == MISSING


def test_the_run_signal_counts_only_runs_whose_pipeline_step_succeeded():
    sql = " ".join(freshness.PIPELINE_RUN_SQL.split())
    assert "JOIN ingestion_run_steps s ON s.run_id = r.run_id" in sql
    assert "s.step = %s AND s.status = 'succeeded'" in sql


def test_only_the_daily_pipeline_runs_the_pipeline_step():
    scripts = pathlib.Path(__file__).resolve().parents[2] / "scripts"
    step_script = f'"{freshness.PIPELINE_STEP}.py"'
    orchestrator = (scripts / "run_ingestion_prod.py").read_text()
    call = orchestrator[orchestrator.index(step_script) :].split("run=run", 1)[0]
    assert "critical=False" not in call
    alone = {path.name for path in scripts.glob("*.py") if "run_alone(" in path.read_text()}
    assert alone and f"{freshness.PIPELINE_STEP}.py" not in alone


def test_endpoint_answers_200_when_green_and_is_never_cached(client):
    with (
        patch("api.main.get_conn") as get_conn,
        patch.object(freshness, "read_moments", return_value=_moments()),
        patch("api.main.datetime") as clock,
    ):
        get_conn.return_value.__enter__.return_value = object()
        clock.now.return_value = TUESDAY_NOON
        resp = client.get("/health/freshness")
    assert resp.status_code == 200
    assert resp.json()["status"] == OK
    assert set(resp.json()["signals"]) == {"pipeline_run", "publication", "latest_vote"}
    assert resp.headers["cache-control"] == "private, no-store"


def test_endpoint_answers_503_on_a_stale_signal(client):
    stale = _moments(run_at=TUESDAY_RUN - dt.timedelta(days=2))
    with (
        patch("api.main.get_conn"),
        patch.object(freshness, "read_moments", return_value=stale),
        patch("api.main.datetime") as clock,
    ):
        clock.now.return_value = TUESDAY_NOON
        resp = client.get("/health/freshness")
    assert resp.status_code == 503
    assert resp.json()["signals"]["pipeline_run"]["status"] == STALE
    assert resp.headers["cache-control"] == "private, no-store"


def test_endpoint_answers_503_unavailable_when_the_database_is_down(client):
    with patch("api.main.get_conn", side_effect=RuntimeError("down")):
        resp = client.get("/health/freshness")
    assert resp.status_code == 503
    assert resp.json() == {"status": "unavailable", "signals": None}


def test_body_carries_no_personal_data():
    body = evaluate(_moments(), TUESDAY_NOON)
    keys = {key for signal in body["signals"].values() for key in signal}
    assert keys == {"status", "source", "at", "required_since", "threshold"}
