"""Property tests for API bugs that were fixed once and must stay fixed.

Each test states the general rule a past bug broke, over generated inputs,
rather than the single case that exposed it.
"""

from __future__ import annotations

import math
import re
from types import SimpleNamespace

import psycopg2
import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from api import auth, db
from api.an_links import an_scrutin_url
from api.main import _drop_private_request_data, _traces_sample_rate
from api.routers.feed import rollup_of
from api.routers.groups import _majority_position
from api.routers.quiz import ranking_score, select_opposite, to_match

PROPERTY = settings(
    max_examples=200,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)

counts = st.integers(0, 600)


@PROPERTY
@given(counts, counts, counts)
def test_group_majority_is_the_plurality_with_an_alphabetical_tiebreak(pour, contre, abstention):
    """MON-228, ADR-034: every group surface uses one majority formula.

    For any tally, the majority is a position holding the largest count, and a
    tie goes to the alphabetically first position, as `int_party_vote_majority`
    computes it.
    """
    tally = {"pour": pour, "contre": contre, "abstention": abstention}
    top = max(tally.values())
    assert (
        _majority_position(pour, contre, abstention)
        == sorted(p for p, n in tally.items() if n == top)[0]
    )


@PROPERTY
@given(st.integers(1, 40), st.integers(0, 40), st.integers(2, 10))
def test_quiz_ranking_rewards_evidence_at_the_same_ratio(compared, matches_seed, factor):
    """MON-172: at the same agreement ratio, more compared votes rank higher.

    For any ratio with at least one match, multiplying matches and comparisons
    by the same factor strictly raises the ranking score, and the score stays
    in [0, 1].
    """
    matches = 1 + matches_seed % compared
    small = ranking_score(matches, compared)
    large = ranking_score(matches * factor, compared * factor)
    assert 0.0 <= small < large <= 1.0


@PROPERTY
@given(st.integers(1, 40), st.data())
def test_quiz_ranking_is_monotonic_in_matches(compared, data):
    """MON-172: one more agreement never lowers a deputy's rank."""
    matches = data.draw(st.integers(0, compared - 1))
    assert ranking_score(matches, compared) < ranking_score(matches + 1, compared)


@st.composite
def eligible_deputies(draw):
    size = draw(st.integers(1, 6))
    names = draw(
        st.lists(
            st.sampled_from(["Alice", "Bruno", "Chloé", "Denis", "Emma", "Farid"]),
            min_size=size,
            max_size=size,
            unique=True,
        )
    )
    out = []
    for i, name in enumerate(names):
        compared = draw(st.integers(2, 6))
        out.append(
            {
                "deputy_id": f"PA{i}",
                "full_name": name,
                "party": None,
                "party_short": None,
                "department": None,
                "photo_url": None,
                "matches": draw(st.integers(0, compared)),
                "compared": compared,
            }
        )
    return out


@PROPERTY
@given(eligible_deputies(), st.data())
def test_quiz_opposite_is_stable_and_never_the_top_match(eligible, data):
    """MON-177: the least-agreeing deputy does not depend on row order.

    For any eligible set, every ordering of the rows picks the same opposite
    deputy, and that deputy is never the one shown as the top match.
    """
    top = [to_match(data.draw(st.sampled_from(eligible)))]
    shuffled = data.draw(st.permutations(eligible))
    first = select_opposite(eligible, top)
    second = select_opposite(shuffled, top)
    assert (first or {}).get("deputy_id") == (second or {}).get("deputy_id")
    if first is not None:
        assert first["deputy_id"] != top[0].deputy_id


positions = st.sampled_from(["pour", "contre", "abstention", "nonVotant"])
kinds = st.sampled_from(["amendement", "article", "autre", "ensemble", "motion", None])


@PROPERTY
@given(st.lists(st.tuples(positions, kinds), max_size=30))
def test_feed_rollup_never_counts_an_uncast_vote(rows):
    """GH #562: a `nonVotant` position is not one of "N autres votes".

    For any week of positions, the rollup's total is exactly the cast votes,
    split by kind, and every `nonVotant` is counted apart.
    """
    feed_rows = [
        {"vote_id": f"V{i}", "scrutin_kind": kind, "positions": {"PA1": position}}
        for i, (position, kind) in enumerate(rows)
    ]
    rollup = rollup_of(feed_rows, "PA1")
    if not rows:
        assert rollup is None
        return
    uncast = sum(1 for position, _ in rows if position == "nonVotant")
    assert rollup.non_votant == uncast
    assert rollup.total == len(rows) - uncast
    assert rollup.total == rollup.amendement + rollup.article + rollup.autre


@PROPERTY
@given(raw=st.text(st.characters(exclude_categories=("Cs",), exclude_characters="\x00")))
def test_traces_sample_rate_never_breaks_startup(monkeypatch, raw):
    """A malformed SENTRY_TRACES_SAMPLE_RATE must not stop the API from booting.

    For any value of the variable, the rate is a float; a value that does not
    parse falls back to the default.
    """
    monkeypatch.setenv("SENTRY_TRACES_SAMPLE_RATE", raw)
    rate = _traces_sample_rate()
    assert isinstance(rate, float)
    try:
        parsed = float(raw)
    except ValueError:
        assert rate == 0.1
    else:
        assert rate == parsed or (math.isnan(rate) and math.isnan(parsed))


private_keys = st.sampled_from(["data", "query_string", "cookies"])


@PROPERTY
@given(
    path=st.sampled_from(
        ["/search/", "/verify/", "/quiz/match", "/feed", "/circonscriptions/locate"]
    ),
    query=st.text(min_size=1, max_size=20),
    present=st.sets(private_keys),
    payload=st.text(max_size=20),
)
def test_sentry_events_carry_no_visitor_data(path, query, present, payload):
    """GH #716: an error report or trace carries the method and the path only.

    For any request on any route, the event sent to Sentry has no body, no
    query string, no cookies and no query in its URL.
    """
    request = {"method": "POST", "url": f"https://api.test{path}?{query}"}
    for key in present:
        request[key] = payload
    event = _drop_private_request_data({"request": request}, None)
    sent = event["request"]
    assert not set(sent) & {"data", "query_string", "cookies"}
    assert sent["url"] == f"https://api.test{path}"
    assert sent["method"] == "POST"


class _FakePool:
    def __init__(self, conn):
        self.conn = conn
        self.returned: list[bool] = []

    def getconn(self):
        return self.conn

    def putconn(self, conn, close=False):
        self.returned.append(close)


class _FakeConn:
    def __init__(self, rollback_fails: bool):
        self.rollback_fails = rollback_fails

    def rollback(self):
        if self.rollback_fails:
            raise psycopg2.InterfaceError("connection already closed")


errors = st.sampled_from(
    [psycopg2.OperationalError, psycopg2.InterfaceError, ValueError, psycopg2.DataError, None]
)


@PROPERTY
@given(error=errors, rollback_fails=st.booleans())
def test_a_broken_connection_never_goes_back_into_the_pool(monkeypatch, error, rollback_fails):
    """GH #87, GH #9: a dead socket is discarded, a healthy one is reused.

    For any outcome of a request's block, the connection is returned to the
    pool with `close=True` exactly when it failed at the connection level or
    could not be rolled back.
    """
    pool = _FakePool(_FakeConn(rollback_fails))
    monkeypatch.setattr(db, "_pool", pool)
    connection_level = error in (psycopg2.OperationalError, psycopg2.InterfaceError)
    if error is None:
        with db.get_conn():
            pass
        assert pool.returned == [False]
        return
    with pytest.raises(error):
        with db.get_conn():
            raise error("boom")
    assert pool.returned == [connection_level or rollback_fails]


class _Clock:
    def __init__(self):
        self.now = 1_000.0

    def __call__(self):
        return self.now


@PROPERTY
@given(steps=st.lists(st.floats(0, 120, allow_nan=False), min_size=1, max_size=40))
def test_api_key_lookups_do_not_hammer_a_failing_database(monkeypatch, steps):
    """MON-229: while the database is down, keys reload at most once per TTL.

    For any sequence of requests carrying a key, with every reload failing,
    the number of reload attempts never exceeds one per elapsed TTL window
    plus the first.
    """
    clock = _Clock()
    attempts: list[float] = []

    class _Down:
        def __enter__(self):
            attempts.append(clock.now)
            raise psycopg2.OperationalError("down")

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(auth, "time", SimpleNamespace(monotonic=clock))
    monkeypatch.setattr(auth, "get_conn", lambda: _Down())
    monkeypatch.setattr(auth, "_cache_loaded_at", 0.0)
    monkeypatch.setattr(auth, "_cache_by_hash", {})
    start = clock.now
    for step in steps:
        clock.now += step
        assert auth.resolve_api_key("mk_test") is None
    windows = int((clock.now - start) // auth._CACHE_TTL_SECONDS) + 1
    assert len(attempts) <= windows


@PROPERTY
@given(
    st.integers(1, 999),
    st.integers(1, 999_999_999),
    st.text(max_size=10),
    st.text(max_size=10),
)
def test_official_scrutin_link_is_the_page_the_an_serves(legislature, number, before, after):
    """GH #617: the AN serves a scrutin at /dyn/<legislature>/scrutins/<number>.

    For any scrutin uid the link is that page, never the full uid in the path
    (a 404), and a uid with anything around it gets no link at all.
    """
    uid = f"VTANR5L{legislature}V{number}"
    assert an_scrutin_url(uid) == (
        f"https://www.assemblee-nationale.fr/dyn/{legislature}/scrutins/{number}"
    )
    wrapped = before + uid + after
    if wrapped != uid and not re.fullmatch(r"VTANR5L[0-9]{1,3}V[0-9]{1,9}", wrapped):
        assert an_scrutin_url(wrapped) is None
