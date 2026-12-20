"""Every column an upsert overwrites must move `changed_at` when it changes (GH #353, ADR-039).

`run_ingestion_prod.py` builds the frontend cache purge from `changed_at`. A column
added to `DO UPDATE SET` but left out of the `changed_at = CASE ... IS DISTINCT FROM`
comparison is written to the database and never reaches a cached page: the site
serves the old value until the one-day ISR fallback, and nothing reports it.

A column may stay out of the comparison only with a reason in `NOT_COMPARED`.
"""

import ast
import re
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"

RUN_STAMPS = {"ingested_at", "last_listed_at", "last_seen_at", "last_seen_run_id", "changed_at"}

NOT_COMPARED = {
    ("votes", "scrutin_kind"): "a pure function of vote_title, which is compared",
    ("vote_amendments", "amendment_uid"): "provenance of the text, which is compared",
    ("vote_amendments", "is_sub_amendment"): "provenance of the text, which is compared",
    ("vote_articles", "text_uid"): "provenance of the text, which is compared",
    ("vote_articles", "article_label"): "provenance of the text, which is compared",
    ("vote_bills", "text_uid"): "provenance of the text, which is compared",
}

UPSERT = re.compile(r"INSERT INTO\s+(\w+)\b.*?DO UPDATE SET(.*)", re.S)


def upserts_in(source: str) -> list[tuple[str, str]]:
    """The (table, DO UPDATE SET body) of each string literal that is a changed_at upsert."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            match = UPSERT.search(node.value)
            if match and "changed_at" in match.group(2):
                found.append((match.group(1), match.group(2)))
    return found


def upserts():
    for path in sorted(SCRIPTS.glob("*.py")):
        for table, body in upserts_in(path.read_text(encoding="utf-8")):
            yield pytest.param(path.name, table, body, id=f"{path.name}:{table}")


def overwritten(body: str) -> set[str]:
    """Every column the SET clause writes from EXCLUDED, bare or inside an expression."""
    body = re.sub(r"--[^\n]*", "", body)
    return {
        column
        for column, value in re.findall(r"^\s*(\w+)\s*=\s*(.+)$", body, re.M)
        if "EXCLUDED." in value
    }


def compared(table: str, body: str) -> set[str]:
    """The stored columns on the left of each `IS DISTINCT FROM`, the side read from the table."""
    body = re.sub(r"--[^\n]*", "", body)
    case = re.search(r"changed_at\s*=\s*CASE(.*?)\bEND\b", body, re.S)
    assert case, "changed_at must be set through a CASE WHEN ... IS DISTINCT FROM ... END"
    left = re.findall(r"(\([^()]*\)|\b\w+\.\w+)\s+IS DISTINCT FROM\b", case.group(1))
    assert left, "changed_at must be set through a CASE WHEN ... IS DISTINCT FROM ... END"
    return set(re.findall(rf"\b{table}\.(\w+)", " ".join(left))) - {"changed_at"}


@pytest.mark.parametrize(("script", "table", "body"), list(upserts()))
def test_every_overwritten_column_is_compared(script: str, table: str, body: str):
    missing = sorted(
        column
        for column in overwritten(body) - compared(table, body) - RUN_STAMPS
        if (table, column) not in NOT_COMPARED
    )
    assert not missing, (
        f"{script}: {table}.{', '.join(missing)} is overwritten by the upsert but missing "
        "from the changed_at comparison, so a change to it never purges the cached pages. "
        "Add it to the IS DISTINCT FROM tuple on both sides, or to NOT_COMPARED with a reason."
    )


def test_not_compared_entries_are_still_real():
    seen = {
        (table, column)
        for _, table, body in (p.values for p in upserts())
        for column in overwritten(body) - compared(table, body)
    }
    stale = sorted(set(NOT_COMPARED) - seen)
    assert not stale, f"remove these NOT_COMPARED entries, the column is compared now: {stale}"


def test_the_parser_finds_every_writer():
    tables = {table for _, table, _ in (p.values for p in upserts())}
    assert {"votes", "deputies", "vote_positions", "agenda_items", "dossiers"} <= tables


def test_the_parser_reads_one_literal_at_a_time():
    source = (
        'A = """INSERT INTO deputies (x) VALUES (1) ON CONFLICT DO NOTHING"""\n'
        'B = """INSERT INTO deputy_mandates (y) VALUES (1) ON CONFLICT (y) DO UPDATE SET\n'
        "    y = EXCLUDED.y,\n"
        "    changed_at = CASE WHEN deputy_mandates.y IS DISTINCT FROM EXCLUDED.y\n"
        '    THEN NOW() END"""\n'
    )
    assert [table for table, _ in upserts_in(source)] == ["deputy_mandates"]


def test_an_expression_wrapped_overwrite_counts():
    body = """
    party = COALESCE(EXCLUDED.party, deputies.party), -- keeps the old party on NULL
    photo_url = EXCLUDED.photo_url,
    changed_at = CASE WHEN (deputies.photo_url)
                      IS DISTINCT FROM (
                          EXCLUDED.photo_url, COALESCE(EXCLUDED.party, deputies.party)
                      )
                      THEN NOW() ELSE deputies.changed_at END
    """
    assert overwritten(body) - compared("deputies", body) - RUN_STAMPS == {"party"}
