"""Integration tests for presence over a deputy's stints (#747, migration 022).

`deputies` holds one mandate window, the current one, so a deputy whose seat was
interrupted (a minister who comes back, an annulled election re-run) had their
presence counted over the wrong scrutins. `deputy_stints` and `deputy_presence`
count it over every seat AMO20 records, and the mart is pinned to the view.
"""

from datetime import datetime, timezone

import pytest

pytestmark = pytest.mark.integration

STINTS = [
    ("PM_T1", "PA001", "2025-12-01", "2026-01-05"),
    ("PM_T2", "PA001", "2026-01-20", None),
    ("PM_T3", "PA001", "2026-01-21", "2026-01-22"),
]


def _in_stint(voted_at: datetime) -> bool:
    for _, _, start, end in STINTS:
        lower = datetime.fromisoformat(start).replace(tzinfo=timezone.utc)
        upper = datetime.fromisoformat(end).replace(tzinfo=timezone.utc) if end else None
        if voted_at >= lower and (upper is None or voted_at <= upper):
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
