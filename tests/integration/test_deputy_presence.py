"""Integration tests for presence over a deputy's stints (#747, migration 022).

`deputies` holds one mandate window, the current one, so a deputy whose seat was
interrupted (a minister who comes back, an annulled election re-run) had their
presence counted over the wrong scrutins. `deputy_stints` and `deputy_presence`
count it over every seat AMO20 records, and the mart is pinned to the view.
"""

import re
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

pytestmark = pytest.mark.integration

DBT_TESTS = Path(__file__).resolve().parents[2] / "transform" / "tests"

STINTS = [
    ("PM_T1", "PA001", "2025-12-01", "2026-01-05"),
    ("PM_T2", "PA001", "2026-01-20", None),
    ("PM_T3", "PA001", "2026-01-21", "2026-01-22"),
]


def _in_stint(voted_at: datetime) -> bool:
    voted_on = voted_at.astimezone(ZoneInfo("Europe/Paris")).date()
    for _, _, start, end in STINTS:
        if date.fromisoformat(start) <= voted_on and (
            end is None or voted_on <= date.fromisoformat(end)
        ):
            return True
    return False


@pytest.fixture
def stints(db_conn):
    with db_conn.cursor() as cur:
        for uid, deputy, start, end in STINTS:
            cur.execute(
                "INSERT INTO deputy_mandates (mandate_uid, deputy_id, started_on, ended_on) "
                "VALUES (%s, %s, %s, %s)",
                (uid, deputy, start, end),
            )
    yield
    with db_conn.cursor() as cur:
        cur.execute("DELETE FROM deputy_mandates WHERE mandate_uid LIKE 'PM_T%'")


def _presence(cur, deputy_id):
    cur.execute("SELECT * FROM deputy_presence WHERE deputy_id = %s", (deputy_id,))
    return cur.fetchone()


def test_overlapping_seats_merge_into_one_stint(db_conn, stints):
    with db_conn.cursor() as cur:
        cur.execute(
            "SELECT started_at, ended_at FROM deputy_stints WHERE deputy_id = 'PA001' "
            "ORDER BY started_at"
        )
        rows = [(str(r["started_at"].date()), r["ended_at"].year) for r in cur.fetchall()]
    assert rows == [("2025-12-01", 2026), ("2026-01-20", 9999)]


def test_presence_counts_only_the_scrutins_held_during_a_stint(db_conn, stints):
    with db_conn.cursor() as cur:
        cur.execute("SELECT vote_id, voted_at FROM votes")
        held = {r["vote_id"] for r in cur.fetchall() if _in_stint(r["voted_at"])}
        cur.execute("SELECT vote_id FROM vote_positions WHERE deputy_id = 'PA001'")
        cast = {r["vote_id"] for r in cur.fetchall()} & held
        row = _presence(cur, "PA001")
    assert 0 < row["eligible_votes"] == len(held)
    assert row["votes_cast"] == len(cast)
    assert float(row["presence_rate"]) == pytest.approx(len(cast) / len(held))


def test_a_deputy_with_no_seat_recorded_keeps_the_deputies_window(db_conn, stints):
    with db_conn.cursor() as cur:
        cur.execute("SELECT mandate_start FROM deputies WHERE deputy_id = 'PA002'")
        start = cur.fetchone()["mandate_start"]
        cur.execute("SELECT COUNT(*) AS n FROM votes WHERE voted_at >= %s", (start,))
        held = cur.fetchone()["n"]
        row = _presence(cur, "PA002")
    assert row["eligible_votes"] == held


def test_positions_never_outnumber_the_scrutins_they_are_counted_against(db_conn, stints):
    with db_conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) AS n FROM deputy_presence WHERE votes_cast > eligible_votes")
        assert cur.fetchone()["n"] == 0


@pytest.fixture
def seats(db_conn):
    def record(*rows):
        with db_conn.cursor() as cur:
            for i, (start, end) in enumerate(rows):
                cur.execute(
                    "INSERT INTO deputy_mandates (mandate_uid, deputy_id, started_on, ended_on) "
                    "VALUES (%s, 'PA001', %s, %s)",
                    (f"PM_E{i}", start, end),
                )

    yield record
    with db_conn.cursor() as cur:
        cur.execute("DELETE FROM deputy_mandates WHERE mandate_uid LIKE 'PM_E%'")
        cur.execute("RESET TIME ZONE")


def _stint_dates(cur):
    cur.execute(
        "SELECT started_at, ended_at FROM deputy_stints WHERE deputy_id = 'PA001' "
        "ORDER BY started_at"
    )
    return [
        (
            str(r["started_at"].date()),
            None if r["ended_at"].year == 9999 else str(r["ended_at"].date()),
        )
        for r in cur.fetchall()
    ]


def test_seats_that_share_a_day_merge_and_count_that_day_once(db_conn, seats):
    seats(("2026-01-01", "2026-01-10"), ("2026-01-10", "2026-01-15"))
    with db_conn.cursor() as cur:
        assert _stint_dates(cur) == [("2026-01-01", "2026-01-15")]
        row = _presence(cur, "PA001")
    assert (row["eligible_votes"], row["votes_cast"]) == (14, 14)


def test_back_to_back_seats_stay_apart_and_leave_no_gap(db_conn, seats):
    seats(("2026-01-01", "2026-01-10"), ("2026-01-11", "2026-01-15"))
    with db_conn.cursor() as cur:
        assert _stint_dates(cur) == [("2026-01-01", "2026-01-10"), ("2026-01-11", "2026-01-15")]
        row = _presence(cur, "PA001")
    assert (row["eligible_votes"], row["votes_cast"]) == (14, 14)


def test_a_running_seat_beside_a_closed_one_runs_on(db_conn, seats):
    seats(("2026-01-01", "2026-01-05"), ("2026-01-03", None))
    with db_conn.cursor() as cur:
        assert _stint_dates(cur) == [("2026-01-01", None)]
        row = _presence(cur, "PA001")
    assert (row["eligible_votes"], row["votes_cast"]) == (25, 25)


def test_a_seat_with_no_scrutin_has_no_rate(db_conn, seats):
    seats(("2025-01-01", "2025-02-01"))
    with db_conn.cursor() as cur:
        row = _presence(cur, "PA001")
    assert (row["eligible_votes"], row["votes_cast"], row["presence_rate"]) == (0, 0, None)


def test_a_scrutin_on_the_last_day_of_a_seat_counts(db_conn, seats):
    seats(("2026-01-01", "2026-01-07"))
    with db_conn.cursor() as cur:
        row = _presence(cur, "PA001")
    assert (row["eligible_votes"], row["votes_cast"]) == (6, 6)


@pytest.mark.parametrize("zone", ["UTC", "Europe/Paris", "America/New_York", "Asia/Tokyo"])
def test_presence_does_not_depend_on_the_session_time_zone(db_conn, seats, zone):
    seats(("2026-01-01", "2026-01-07"), ("2026-01-12", "2026-01-12"))
    with db_conn.cursor() as cur:
        cur.execute(f"SET TIME ZONE '{zone}'")
        row = _presence(cur, "PA001")
    assert (row["eligible_votes"], row["votes_cast"]) == (7, 7)


def _dbt_test_rows(cur, name: str) -> list[dict]:
    sql = re.sub(
        r"\{\{\s*source\('raw',\s*'(\w+)'\)\s*\}\}",
        r"public.\1",
        (DBT_TESTS / f"{name}.sql").read_text(),
    )
    cur.execute(sql)
    return cur.fetchall()


def test_dbt_test_fails_on_a_sitting_deputy_with_no_running_seat(db_conn, seats):
    seats(("2026-01-01", "2026-01-07"))
    with db_conn.cursor() as cur:
        cur.execute("SELECT deputy_id FROM deputy_seat_status WHERE seat_status = 'sitting'")
        sitting = {r["deputy_id"] for r in cur.fetchall()}
        flagged = {
            r["deputy_id"] for r in _dbt_test_rows(cur, "assert_sitting_deputy_has_an_open_seat")
        }
    assert "PA001" in sitting
    assert flagged == sitting


def test_dbt_test_passes_once_every_sitting_deputy_has_a_running_seat(db_conn, seats):
    seats(("2026-01-01", "2026-01-07"), ("2026-01-12", None))
    with db_conn.cursor() as cur:
        cur.execute(
            "INSERT INTO deputy_mandates (mandate_uid, deputy_id, started_on) "
            "SELECT 'PM_E_' || deputy_id, deputy_id, '2024-07-07' FROM deputy_seat_status "
            "WHERE seat_status = 'sitting' AND deputy_id <> 'PA001'"
        )
        assert _dbt_test_rows(cur, "assert_sitting_deputy_has_an_open_seat") == []


def test_dbt_test_fails_on_a_position_outside_every_stint(db_conn, seats):
    seats(("2026-01-01", "2026-01-07"))
    with db_conn.cursor() as cur:
        rows = _dbt_test_rows(cur, "assert_positions_within_stints")
    assert [(r["deputy_id"], r["positions"]) for r in rows] == [("PA001", 19)]


def test_dbt_test_passes_when_every_position_falls_in_a_stint(db_conn, seats):
    seats(("2026-01-01", None))
    with db_conn.cursor() as cur:
        assert _dbt_test_rows(cur, "assert_positions_within_stints") == []
