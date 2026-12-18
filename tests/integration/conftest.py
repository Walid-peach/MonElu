"""
Shared fixtures for integration tests.

Requires a live Postgres 15 + pgvector instance reachable via DATABASE_URL.
In CI this is provided by the `services: postgres` block in ci.yml.
Locally: `make start && make migrate` then run tests.
"""

from __future__ import annotations

import os
from urllib.parse import urlparse

import psycopg2
import psycopg2.extras
import pytest

from scripts import migrate

# Hosts this fixture is allowed to write fixture/test data to. Anything else
# (Supabase, or any other unrecognized remote host) is refused outright —
# this suite truncates whole tables and upserts synthetic "Vote de test"
# rows, which must never land in a shared or production database.
_SAFE_DB_HOSTS = {"localhost", "127.0.0.1", "::1", "postgres", "db"}


def _assert_safe_test_database(db_url: str) -> None:
    host = (urlparse(db_url).hostname or "").lower()
    if host not in _SAFE_DB_HOSTS:
        pytest.fail(
            f"Refusing to run integration tests against DATABASE_URL host "
            f"'{host}'. This fixture truncates tables and inserts synthetic "
            f"data — only {sorted(_SAFE_DB_HOSTS)} are allowed. If this is "
            f"really a disposable local/CI database, add its host to "
            f"_SAFE_DB_HOSTS in tests/integration/conftest.py."
        )


# The schema is built by scripts/migrate.py's own apply function (#673), not by a
# list kept here: a hand-picked list once applied 11 of 18 files, so five tables
# never existed in this tier and a new migration was left out unless its author
# remembered the list. Every PR now runs the whole ledger-driven chain, in order,
# on a bare Postgres - the same code the Railway start hook runs.


def _migrate(db_url: str) -> None:
    files = migrate.migration_files()
    migrate.check_migration_files(files)
    conn = psycopg2.connect(db_url, cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        migrate.apply_migrations(conn, files)
    finally:
        conn.close()


# Minimal mart stub DDL — mirrors the columns read by api/routers/deputies.py
# and api/routers/votes.py without running dbt.
_MART_DDL = """
CREATE SCHEMA IF NOT EXISTS analytics_marts;

CREATE TABLE IF NOT EXISTS analytics_marts.mart_deputy_scorecard (
    deputy_id                    TEXT PRIMARY KEY,
    full_name                    TEXT,
    total_votes_cast             INTEGER,
    total_nonvotant              INTEGER,
    presence_rate                NUMERIC,
    total_pour                   INTEGER,
    total_contre                 INTEGER,
    total_abstention             INTEGER,
    votes_for_pct                NUMERIC,
    abstention_pct               NUMERIC,
    eligible_solennels           INTEGER DEFAULT 0,
    total_solennels_cast         INTEGER DEFAULT 0,
    solennel_participation_rate  NUMERIC DEFAULT 0,
    eligible_voting_days         INTEGER DEFAULT 0,
    total_voting_days_present    INTEGER DEFAULT 0,
    voting_days_rate             NUMERIC DEFAULT 0
);

CREATE TABLE IF NOT EXISTS analytics_marts.mart_vote_summary (
    vote_id       TEXT PRIMARY KEY,
    voted_at      TIMESTAMPTZ,
    vote_title    TEXT,
    vote_type     TEXT,
    result        TEXT,
    votes_for     INTEGER,
    votes_against INTEGER,
    abstentions   INTEGER,
    total_voters  INTEGER,
    summary_plain TEXT,
    theme         TEXT,
    dossier_id    TEXT
);
-- Added for GET /votes/{vote_id}'s dossier block (#369); the real mart carries it.
ALTER TABLE analytics_marts.mart_vote_summary ADD COLUMN IF NOT EXISTS dossier_id TEXT;
-- Added for GET /votes/{vote_id}'s typical turnout (#627); the real mart carries it.
ALTER TABLE analytics_marts.mart_vote_summary
    ADD COLUMN IF NOT EXISTS deputies_with_position INTEGER DEFAULT 0;

CREATE TABLE IF NOT EXISTS analytics_marts.mart_party_alignment (
    deputy_id             TEXT PRIMARY KEY,
    full_name             TEXT,
    party                 TEXT,
    department            TEXT,
    total_votes           INTEGER,
    aligned_votes         INTEGER,
    dissident_votes       INTEGER,
    party_alignment_rate  NUMERIC,
    dissident_rate        NUMERIC,
    updated_at            TIMESTAMPTZ
);

CREATE SCHEMA IF NOT EXISTS analytics_intermediate;

CREATE TABLE IF NOT EXISTS analytics_intermediate.int_party_vote_majority (
    party             TEXT,
    vote_id           TEXT,
    majority_position TEXT,
    PRIMARY KEY (party, vote_id)
);
"""

# Fixture data ---------------------------------------------------------------

DEPUTY_A = {
    "deputy_id": "PA001",
    "full_name": "Alice Martin",
    "first_name": "Alice",
    "last_name": "Martin",
    "party": "Rassemblement National",
    "party_short": "RN",
    "circonscription": "1ère circonscription du Var",
    "department": "Var",
    "mandate_start": "2024-07-07",
    "mandate_end": None,
    "photo_url": None,
}

DEPUTY_B = {
    "deputy_id": "PA002",
    "full_name": "Bernard Dupont",
    "first_name": "Bernard",
    "last_name": "Dupont",
    "party": "La France Insoumise",
    "party_short": "LFI",
    "circonscription": "2ème circonscription du Nord",
    "department": "Nord",
    "mandate_start": "2024-07-07",
    "mandate_end": None,
    "photo_url": None,
}

DEPUTY_C = {
    "deputy_id": "PA003",
    "full_name": "Claire Dubois",
    "first_name": "Claire",
    "last_name": "Dubois",
    "party": "Renaissance",
    "party_short": "RE",
    "circonscription": "3ème circonscription de Paris",
    "department": "Paris",
    "mandate_start": "2024-07-07",
    "mandate_end": None,
    "photo_url": None,
}

# Same party as PA001 — splits the first 5 votes 'pour'/'contre' so the party
# majority ties and resolves to 'contre' (tie-break is alphabetical), making
# PA001 a dissident on those 5 votes. Gives alignment/dissident-votes tests a
# deterministic non-trivial scenario.
DEPUTY_D = {
    "deputy_id": "PA004",
    "full_name": "Denis Lefebvre",
    "first_name": "Denis",
    "last_name": "Lefebvre",
    "party": "Rassemblement National",
    "party_short": "RN",
    "circonscription": "4ème circonscription du Var",
    "department": "Var",
    "mandate_start": "2024-07-07",
    "mandate_end": None,
    "photo_url": None,
}

# Seeding-only stub — updates only the two columns needed for fixture setup.
# The real upsert SQL (updating all fields) is imported from scripts/ingest_deputies.py
# and tested directly in tests/integration/test_upsert.py.
_DEPUTY_UPSERT = """
INSERT INTO deputies (
    deputy_id, full_name, first_name, last_name,
    party, party_short, circonscription, department,
    mandate_start, mandate_end, photo_url, ingested_at
) VALUES (
    %(deputy_id)s, %(full_name)s, %(first_name)s, %(last_name)s,
    %(party)s, %(party_short)s, %(circonscription)s, %(department)s,
    %(mandate_start)s, %(mandate_end)s, %(photo_url)s, NOW()
)
ON CONFLICT (deputy_id) DO UPDATE SET
    full_name = EXCLUDED.full_name,
    party     = EXCLUDED.party
"""


# What one ingest_deputies.py run does to the roster (#682): every listed deputy
# gets the same `last_listed_at`, which makes them the `sitting_deputies` set.
# The seeding above inserts row by row under autocommit, so each row would get
# its own NOW() and only the last would read as sitting. A test that runs the
# real deputies upsert on a fixture row re-stamps the roster this way after.
STAMP_ROSTER_SQL = "UPDATE deputies SET last_listed_at = NOW() WHERE mandate_end IS NULL"

AGENDA_STEP = "ingest_agenda"
DOSSIERS_STEP = "ingest_dossiers"


def ingestion_run(cur, *succeeded_steps: str, rows_seen: int = 1) -> int:
    """Write a finished ingestion run whose named steps succeeded. Returns its id.

    Rows a test stamps with this id are what that run saw. Each step is written
    as having seen `rows_seen` rows, so with the default the run counts as one
    that saw items; the latest such `ingest_agenda` run decides what GET /agenda
    shows. A test that writes the rows first and counts them for real uses
    `scripts._runs.record_step` instead.
    """
    cur.execute(
        "INSERT INTO ingestion_runs (status, finished_at) "
        "VALUES ('succeeded', clock_timestamp()) RETURNING run_id"
    )
    row = cur.fetchone()
    run_id = row["run_id"] if isinstance(row, dict) else row[0]
    for step in succeeded_steps:
        cur.execute(
            "INSERT INTO ingestion_run_steps (run_id, step, status, critical, rows_seen) "
            "VALUES (%s, %s, 'succeeded', FALSE, %s)",
            (run_id, step, rows_seen),
        )
    return run_id


def _make_vote(i: int, result: str = "adopté") -> dict:
    from datetime import datetime, timezone

    ts = datetime(2026, 1, i + 1, 12, 0, 0, tzinfo=timezone.utc)
    return {
        "vote_id": f"VTANR5L17V{i:04d}",
        "voted_at": ts,
        "vote_title": f"Vote de test numéro {i}",
        "vote_type": "SPO",
        "result": result,
        "votes_for": 300 if result == "adopté" else 100,
        "votes_against": 100 if result == "adopté" else 300,
        "abstentions": 50,
        "total_voters": 450,
        "suffrages_requis": 201,
        "dossier_id": None,
        # Every column the real ingest_votes upsert binds, including the one
        # migration 012 added (ADR-035 §4) - test_upsert.py runs that exact SQL.
        "scrutin_kind": "autre",
    }


_VOTE_UPSERT = """
INSERT INTO votes (
    vote_id, voted_at, vote_title, vote_type, result,
    votes_for, votes_against, abstentions, total_voters,
    dossier_id, ingested_at
) VALUES (
    %(vote_id)s, %(voted_at)s, %(vote_title)s, %(vote_type)s, %(result)s,
    %(votes_for)s, %(votes_against)s, %(abstentions)s, %(total_voters)s,
    %(dossier_id)s, NOW()
)
ON CONFLICT (vote_id) DO UPDATE SET
    result      = EXCLUDED.result,
    ingested_at = NOW()
"""

_POSITION_UPSERT = """
INSERT INTO vote_positions (vote_id, deputy_id, position, ingested_at)
VALUES (%(vote_id)s, %(deputy_id)s, %(position)s, NOW())
ON CONFLICT (vote_id, deputy_id) DO UPDATE SET
    position    = EXCLUDED.position,
    ingested_at = NOW()
"""


@pytest.fixture(scope="session")
def db_conn():
    """Session-scoped raw psycopg2 connection to the test database."""
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        pytest.skip("DATABASE_URL not set — skipping integration tests")
    _assert_safe_test_database(db_url)

    _migrate(db_url)

    conn = psycopg2.connect(db_url, cursor_factory=psycopg2.extras.RealDictCursor)
    conn.autocommit = True

    # Create mart stubs (dbt not available in CI integration tier)
    with conn.cursor() as cur:
        cur.execute(_MART_DDL)

    # Seed base fixtures used by most tests
    with conn.cursor() as cur:
        for deputy in (DEPUTY_A, DEPUTY_B, DEPUTY_C, DEPUTY_D):
            cur.execute(_DEPUTY_UPSERT, deputy)
        cur.execute(STAMP_ROSTER_SQL)

        votes = [_make_vote(i, "adopté" if i % 3 != 0 else "rejeté") for i in range(1, 26)]
        for v in votes:
            cur.execute(_VOTE_UPSERT, v)

        # Seed positions: PA001 voted pour on every vote, PA002 voted contre.
        # PA004 (same party as PA001) votes contre on the first 5 votes and
        # pour on the rest — see DEPUTY_D comment for why.
        for v in votes:
            cur.execute(
                _POSITION_UPSERT,
                {"vote_id": v["vote_id"], "deputy_id": "PA001", "position": "pour"},
            )
            cur.execute(
                _POSITION_UPSERT,
                {"vote_id": v["vote_id"], "deputy_id": "PA002", "position": "contre"},
            )
        for i, v in enumerate(votes, start=1):
            cur.execute(
                _POSITION_UPSERT,
                {
                    "vote_id": v["vote_id"],
                    "deputy_id": "PA004",
                    "position": "contre" if i <= 5 else "pour",
                },
            )

        # Seed mart_vote_summary mirror for pagination / scorecard tests
        for v in votes:
            cur.execute(
                """
                INSERT INTO analytics_marts.mart_vote_summary
                    (vote_id, voted_at, vote_title, vote_type, result,
                     votes_for, votes_against, abstentions, total_voters)
                VALUES (%(vote_id)s, %(voted_at)s, %(vote_title)s, %(vote_type)s,
                        %(result)s, %(votes_for)s, %(votes_against)s,
                        %(abstentions)s, %(total_voters)s)
                ON CONFLICT (vote_id) DO UPDATE SET result = EXCLUDED.result
                """,
                v,
            )

        # Seed mart_deputy_scorecard for scorecard tests
        cur.execute(
            """
            INSERT INTO analytics_marts.mart_deputy_scorecard
                (deputy_id, full_name, total_votes_cast, total_nonvotant,
                 presence_rate, total_pour, total_contre, total_abstention,
                 votes_for_pct, abstention_pct)
            VALUES ('PA001', 'Alice Martin', 25, 0, 1.0, 25, 0, 0, 1.0, 0.0)
            ON CONFLICT (deputy_id) DO NOTHING
            """
        )

        # Seed int_party_vote_majority: RN ties 1-1 on the first 5 votes
        # (PA001 pour, PA004 contre) — resolves to 'contre' alphabetically,
        # making PA001 dissident there. RN is unanimous 'pour' on the rest.
        for i, v in enumerate(votes, start=1):
            majority = "contre" if i <= 5 else "pour"
            cur.execute(
                """
                INSERT INTO analytics_intermediate.int_party_vote_majority
                    (party, vote_id, majority_position)
                VALUES ('Rassemblement National', %(vote_id)s, %(majority)s)
                ON CONFLICT (party, vote_id)
                    DO UPDATE SET majority_position = EXCLUDED.majority_position
                """,
                {"vote_id": v["vote_id"], "majority": majority},
            )
            cur.execute(
                """
                INSERT INTO analytics_intermediate.int_party_vote_majority
                    (party, vote_id, majority_position)
                VALUES ('La France Insoumise', %(vote_id)s, 'contre')
                ON CONFLICT (party, vote_id)
                    DO UPDATE SET majority_position = EXCLUDED.majority_position
                """,
                {"vote_id": v["vote_id"]},
            )

        # Seed mart_party_alignment for alignment/dissident-votes tests:
        # PA001 is dissident on the first 5 votes (pour vs. tie-broken majority
        # contre), aligned on the remaining 20.
        cur.execute(
            """
            INSERT INTO analytics_marts.mart_party_alignment
                (deputy_id, full_name, party, department, total_votes,
                 aligned_votes, dissident_votes, party_alignment_rate,
                 dissident_rate, updated_at)
            VALUES ('PA001', 'Alice Martin', 'Rassemblement National', 'Var',
                    25, 20, 5, 0.8, 0.2, NOW())
            ON CONFLICT (deputy_id) DO NOTHING
            """
        )

    yield conn

    # Teardown — truncate all data so the schema can be reused by other test runs.
    # Postgres TRUNCATE checks for FK-referencing tables even when they're empty,
    # so CASCADE is required on votes and deputies (referenced by vote_positions).
    with conn.cursor() as cur:
        cur.execute("TRUNCATE analytics_marts.mart_vote_summary CASCADE")
        cur.execute("TRUNCATE analytics_marts.mart_deputy_scorecard CASCADE")
        cur.execute("TRUNCATE analytics_marts.mart_party_alignment CASCADE")
        cur.execute("TRUNCATE analytics_intermediate.int_party_vote_majority CASCADE")
        cur.execute("TRUNCATE agenda_items CASCADE")
        cur.execute("TRUNCATE vote_positions CASCADE")
        cur.execute("TRUNCATE votes CASCADE")
        cur.execute("TRUNCATE deputies CASCADE")

    conn.close()
