"""Property test for the agenda's link from a sitting to its scrutin, on a live Postgres.

MON-212: the link compared the sitting's timestamp with the scrutin's, so a
vote held earlier in the day than the point's slot was never linked. The rule
is about dates, which only the real query can show.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from api.routers.agenda import _AGENDA_QUERY
from tests.integration.conftest import AGENDA_STEP, ingestion_run

pytestmark = pytest.mark.integration

DAY = datetime(2031, 3, 12, tzinfo=timezone.utc)

_POINT = """
INSERT INTO agenda_items (point_uid, reunion_uid, sitting_start, objet, dossier_id,
                          reunion_etat, point_etat, last_seen_at, last_seen_run_id)
VALUES ('IT-PROP-AGENDA', 'RU-PROP-AGENDA', %(start)s, 'Vote solennel', 'DLR-PROP-AGENDA',
        'Confirmé', NULL, NOW(), %(run_id)s)
"""

_VOTE = """
INSERT INTO votes (vote_id, voted_at, vote_title, result, dossier_id)
VALUES (%(vote_id)s, %(voted_at)s, 'Vote de test agenda', 'adopté', 'DLR-PROP-AGENDA')
"""

minutes_of_day = st.integers(0, 24 * 60 - 1)


@settings(
    max_examples=30,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(
    sitting=minutes_of_day,
    scrutins=st.lists(st.tuples(st.integers(-2, 2), minutes_of_day), max_size=4, unique=True),
)
def test_a_sitting_links_to_the_first_scrutin_on_or_after_its_date(db_conn, sitting, scrutins):
    """For any sitting time and any scrutins on its dossier, the linked one is the
    earliest scrutin dated on or after the sitting's day, whatever its hour."""
    start = DAY + timedelta(minutes=sitting)
    votes = [
        (f"VT-PROP-AGENDA-{i}", DAY + timedelta(days=day, minutes=minute))
        for i, (day, minute) in enumerate(scrutins)
    ]
    try:
        with db_conn.cursor() as cur:
            cur.execute(_POINT, {"start": start, "run_id": ingestion_run(cur, AGENDA_STEP)})
            for vote_id, voted_at in votes:
                cur.execute(_VOTE, {"vote_id": vote_id, "voted_at": voted_at})
            cur.execute("SET TIME ZONE 'UTC'")
            cur.execute(_AGENDA_QUERY, (DAY.date(), DAY.date() + timedelta(days=1)))
            row = next(r for r in cur.fetchall() if r["point_uid"] == "IT-PROP-AGENDA")
    finally:
        with db_conn.cursor() as cur:
            cur.execute("RESET TIME ZONE")
            cur.execute("DELETE FROM agenda_items WHERE point_uid = 'IT-PROP-AGENDA'")
            cur.execute("DELETE FROM votes WHERE vote_id LIKE 'VT-PROP-AGENDA-%'")
    eligible = sorted((v for v in votes if v[1].date() >= start.date()), key=lambda v: v[1])
    assert row["vote_id"] == (eligible[0][0] if eligible else None)
