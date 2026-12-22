"""Invariants the code relies on without stating them, checked exhaustively or by property.

Each test names the invariant it holds. Where the input space is finite (the
quiz has ten questions, a group's tally is three counts) the check is
exhaustive over it or over a box that covers every branch, which is a proof
for that domain. Elsewhere it is a seeded random search over shapes the
ingestion can produce.
"""

import random
from datetime import date, datetime, timedelta, timezone
from itertools import product
from pathlib import Path

import pytest

from api.quiz_data import QUIZ_QUESTIONS
from api.routers.election import majority_position as election_majority
from api.routers.feed import HEADLINE_KINDS, build_items, earns_card, week_bounds
from api.routers.groups import _majority_position
from api.routers.lois import _BINDABLE_ACTE_PATTERN, bind_scrutin
from api.routers.quiz import (
    MIN_ANSWERS,
    compute_group_alignment,
    eligibility_threshold,
    ranking_score,
    select_opposite,
    to_match,
)
from api.themes_data import THEME_NAMES as THEMES_BY_SLUG
from scripts.ingest_dossiers import STATUS_VALUES, derive_status, flatten_actes

POSITIONS = ("abstention", "contre", "pour")
KINDS = ("ensemble", "motion", "amendement", "article", "autre", None)
TALLY_BOX = range(0, 13)


def _dbt_majority(counts: dict[str, int]) -> str:
    """`int_party_vote_majority`: distinct on (party, vote) order by count desc, position."""
    return sorted(counts, key=lambda p: (-counts[p], p))[0]


@pytest.mark.parametrize("pour", TALLY_BOX)
def test_group_majority_matches_the_dbt_mart_on_every_tally(pour):
    for contre, abstention in product(TALLY_BOX, TALLY_BOX):
        counts = {"pour": pour, "contre": contre, "abstention": abstention}
        python = _majority_position(pour, contre, abstention)
        assert python == _dbt_majority(counts)
        assert counts[python] == max(counts.values())


def test_election_majority_is_the_group_formula_or_none_when_nothing_was_expressed():
    for pour, contre, abstention in product(TALLY_BOX, TALLY_BOX, TALLY_BOX):
        counts = {"pour": pour, "contre": contre, "abstention": abstention}
        expected = None if pour + contre + abstention == 0 else _dbt_majority(counts)
        assert election_majority(counts) == expected


def test_quiz_group_line_agrees_with_the_canonical_majority_except_on_a_tie():
    for pour, contre, abstention in product(range(0, 6), repeat=3):
        counts = {"pour": pour, "contre": contre, "abstention": abstention}
        if not any(counts.values()):
            continue
        rows = [
            {"party": "G", "party_short": "G", "deputy_id": f"{p}{i}", "vote_id": "V"}
            | {"position": p}
            for p in POSITIONS
            for i in range(counts[p])
        ]
        for answer in POSITIONS:
            [line] = compute_group_alignment(rows, {"V": answer}, 0) or [None]
            top = max(counts.values())
            tied = sum(1 for c in counts.values() if c == top) > 1
            if tied:
                assert line is None
            else:
                assert line.matches == int(_dbt_majority(counts) == answer)


QUIZ_DOMAIN = [(m, c) for c in range(0, len(QUIZ_QUESTIONS) + 1) for m in range(0, c + 1)]


def test_quiz_scores_stay_in_range_on_every_possible_comparison():
    for matches, compared in QUIZ_DOMAIN:
        assert 0.0 <= ranking_score(matches, compared) <= 1.0
        entry = {"deputy_id": "PA1", "matches": matches, "compared": compared}
        pct = to_match(entry).agreement_pct
        assert (pct is None) == (compared == 0)
        assert pct is None or 0.0 <= pct <= 100.0


def test_quiz_ranking_rises_with_each_extra_agreement():
    for compared in range(1, len(QUIZ_QUESTIONS) + 1):
        scores = [ranking_score(m, compared) for m in range(compared + 1)]
        assert scores == sorted(scores)
        assert len(set(scores)) == len(scores)


def test_quiz_ranking_prefers_more_evidence_at_the_same_raw_ratio():
    """The `ranking_score` docstring's claim, over every pair the quiz can produce."""
    for (m1, c1), (m2, c2) in product(QUIZ_DOMAIN, QUIZ_DOMAIN):
        if c1 == 0 or c2 <= c1 or m1 * c2 != m2 * c1:
            continue
        if m1 == 0:
            assert ranking_score(m2, c2) == pytest.approx(ranking_score(m1, c1), abs=1e-12)
        else:
            assert ranking_score(m2, c2) > ranking_score(m1, c1)


def test_every_quiz_length_the_api_accepts_leaves_a_deputy_eligible():
    for answered in range(MIN_ANSWERS, len(QUIZ_QUESTIONS) + 1):
        threshold = eligibility_threshold(answered)
        assert 2 <= threshold <= answered
        assert threshold * 2 >= answered


def test_the_opposite_is_never_the_top_match_and_agrees_the_least():
    rng = random.Random(683)
    for _ in range(2000):
        eligible = []
        for i in range(rng.randint(1, 8)):
            compared = rng.randint(2, len(QUIZ_QUESTIONS))
            eligible.append(
                {
                    "deputy_id": f"PA{i}",
                    "full_name": rng.choice(["Alice", "Bruno", "Chloé", None]),
                    "matches": rng.randint(0, compared),
                    "compared": compared,
                }
            )
        ranked = sorted(
            eligible,
            key=lambda e: (
                -ranking_score(e["matches"], e["compared"]),
                -e["compared"],
                e["full_name"] or "",
            ),
        )
        top = [to_match(e) for e in ranked[:10]]
        opposite = select_opposite(ranked, top)
        if opposite is None:
            continue
        assert opposite["deputy_id"] != top[0].deputy_id
        lowest = min(ranking_score(e["matches"], e["compared"]) for e in eligible)
        assert ranking_score(opposite["matches"], opposite["compared"]) == lowest


THEME_NAMES = list(THEMES_BY_SLUG.values())
FEED_DEPUTIES = ["PA1", "PA2", "PA3"]


def _random_week(rng: random.Random) -> list[dict]:
    rows = []
    for i in range(rng.randint(0, 14)):
        monday = datetime(2026, 10, 12, tzinfo=timezone.utc)
        voted_at = monday + timedelta(hours=rng.randint(0, 160))
        pour, contre = rng.randint(0, 300), rng.randint(0, 300)
        rows.append(
            {
                "vote_id": f"VTANR5L17V{i}",
                "voted_at": voted_at,
                "vote_title": f"Scrutin {i}",
                "result": rng.choice(["adopté", "rejeté", None]),
                "votes_for": rng.choice([pour, None]) if rng.random() < 0.1 else pour,
                "votes_against": contre,
                "abstentions": 0,
                "summary_plain": None,
                "theme": rng.choice(THEME_NAMES + [None]),
                "scrutin_kind": rng.choice(KINDS),
                "dossier_id": None,
                "has_scrutins": None,
                "positions": {
                    d: rng.choice(["pour", "contre", "abstention", "nonVotant"])
                    for d in FEED_DEPUTIES
                    if rng.random() < 0.6
                },
            }
        )
    return rows


@pytest.mark.parametrize("seed", range(300))
def test_feed_accounts_for_every_followed_position_exactly_once(seed):
    """Pour vous: each followed deputy's position is a card or one count in their roll-up."""
    rng = random.Random(seed)
    rows = _random_week(rng)
    deputies = rng.sample(FEED_DEPUTIES, rng.randint(1, 3))
    themes = set(rng.sample(THEME_NAMES, rng.randint(0, 3)))
    items = build_items("pour_vous", rows, [], deputy_ids=deputies, theme_names=themes)
    cards = [i.scrutin for i in items if i.type == "scrutin"]
    rollups = {i.rollup.deputy_id: i.rollup for i in items if i.type == "rollup"}
    carded = {c.vote_id for c in cards}

    assert len(carded) == len(cards)
    assert sum(c.closest for c in cards) <= 1
    stamps = [(c.voted_at, c.vote_id) for c in cards]
    assert stamps == sorted(stamps, reverse=True)

    for row in rows:
        followed = [d for d in deputies if d in row["positions"]]
        if followed and earns_card(row):
            assert row["vote_id"] in carded
        if row["theme"] in themes and (row["scrutin_kind"] or "autre") in HEADLINE_KINDS:
            assert row["vote_id"] in carded
    for deputy in deputies:
        uncarded = [r for r in rows if deputy in r["positions"] and r["vote_id"] not in carded]
        rollup = rollups.get(deputy)
        counted = (rollup.total + rollup.non_votant) if rollup else 0
        assert counted == len(uncarded)


@pytest.mark.parametrize("seed", range(300))
def test_the_assemblee_tab_never_drops_a_headline_scrutin(seed):
    rng = random.Random(seed)
    rows = _random_week(rng)
    items = build_items("assemblee", rows, [], deputy_ids=[], theme_names=set())
    carded = [i.scrutin.vote_id for i in items if i.type == "scrutin"]
    assert len(carded) == len(set(carded))
    for row in rows:
        if (row["scrutin_kind"] or "autre") in HEADLINE_KINDS:
            assert row["vote_id"] in carded


def test_week_bounds_is_the_iso_week_of_every_day_for_a_decade():
    day = date(2024, 1, 1)
    while day < date(2034, 1, 1):
        monday, sunday = week_bounds(day)
        assert monday.weekday() == 0 and sunday - monday == timedelta(days=6)
        assert monday <= day <= sunday
        assert monday.isocalendar()[:2] == day.isocalendar()[:2]
        day += timedelta(days=1)


def _random_actes(rng: random.Random) -> list[dict]:
    actes = []
    for ordinal in range(rng.randint(0, 12)):
        actes.append(
            {
                "acte_uid": f"A{ordinal}",
                "ordinal": ordinal,
                "bindable": rng.random() < 0.6,
                "date_acte": date(2026, 4, 1) + timedelta(days=rng.randint(0, 20)),
            }
        )
    return actes


@pytest.mark.parametrize("seed", range(500))
def test_bind_scrutin_picks_the_latest_bindable_acte_on_or_before_the_vote(seed):
    rng = random.Random(seed)
    actes = _random_actes(rng)
    rng.shuffle(actes)
    voted_at = datetime(2026, 4, 1, tzinfo=timezone.utc) + timedelta(days=rng.randint(-2, 22))
    bound = bind_scrutin(voted_at, actes)
    candidates = [a for a in actes if a["bindable"] and a["date_acte"] <= voted_at.date()]
    if not candidates:
        assert bound is None
        return
    chosen = next(a for a in actes if a["acte_uid"] == bound)
    assert chosen in candidates
    assert (chosen["date_acte"], chosen["ordinal"]) == max(
        (a["date_acte"], a["ordinal"]) for a in candidates
    )
    assert bind_scrutin(voted_at.date(), actes) == bound


def _random_tree(rng: random.Random, depth: int, counter: list[int]) -> dict:
    counter[0] += 1
    uid = f"N{counter[0]}"
    node = {
        "uid": uid,
        "codeActe": rng.choice(["AN1", "AN1-COM", "AN1-DEBATS-DEC", "SN1", "PROM", "CC", "CMP"]),
        "@xsi:type": rng.choice(["Decision_Type", "Etape_Type", None]),
        "dateActe": rng.choice([None, f"2026-0{rng.randint(1, 9)}-1{rng.randint(0, 9)}"]),
        "statutConclusion": rng.choice(
            [None, {"libelle": rng.choice(["adopté", "Rejeté", "modifié", ""])}]
        ),
    }
    if depth < 3 and rng.random() < 0.6:
        children = [_random_tree(rng, depth + 1, counter) for _ in range(rng.randint(1, 3))]
        node["actesLegislatifs"] = {
            "acteLegislatif": children[0] if len(children) == 1 and rng.random() < 0.5 else children
        }
    return node


def _subtree_size(rows: list[dict], index: int) -> int:
    depth = rows[index]["depth"]
    end = index + 1
    while end < len(rows) and rows[end]["depth"] > depth:
        end += 1
    return end - index


@pytest.mark.parametrize("seed", range(300))
def test_flattened_ordinals_replay_the_acte_tree_in_pre_order(seed):
    rng = random.Random(seed)
    counter = [0]
    top = [_random_tree(rng, 0, counter) for _ in range(rng.randint(1, 4))]
    rows = flatten_actes("DLR5L17N1", top)
    assert [r["ordinal"] for r in rows] == list(range(len(rows)))
    assert len(rows) == counter[0]
    by_uid = {r["acte_uid"]: r for r in rows}
    for row in rows:
        if row["parent_uid"] is None:
            assert row["depth"] == 0 and row["root_uid"] == row["acte_uid"]
            continue
        parent = by_uid[row["parent_uid"]]
        assert parent["ordinal"] < row["ordinal"]
        assert row["depth"] == parent["depth"] + 1
        assert row["root_uid"] == parent["root_uid"]
        span = _subtree_size(rows, parent["ordinal"])
        assert parent["ordinal"] < row["ordinal"] < parent["ordinal"] + span
    assert derive_status(rows)[0] in STATUS_VALUES


DBT_TESTS = Path(__file__).resolve().parents[2] / "transform" / "tests"
DBT_PATTERN_MACRO = DBT_TESTS.parent / "macros" / "bindable_acte_pattern.sql"


def test_the_dbt_pattern_macro_is_the_router_pattern():
    assert f"\n'{_BINDABLE_ACTE_PATTERN}'\n" in DBT_PATTERN_MACRO.read_text()


@pytest.mark.parametrize(
    "name",
    [
        "assert_tagged_scrutin_binds_to_an_acte.sql",
        "assert_tagged_scrutin_binds_to_an_acte_of_its_date.sql",
    ],
)
def test_the_dbt_binding_assertions_use_the_router_pattern(name):
    sql = (DBT_TESTS / name).read_text()
    assert "{{ bindable_acte_pattern() }}" in sql
    assert "DEBATS-(SEANCE" not in sql
