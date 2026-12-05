"""Every column an upsert overwrites must move `changed_at` when it changes (GH #353, ADR-039).

`run_ingestion_prod.py` builds the frontend cache purge from `changed_at`. A column
added to `DO UPDATE SET` but left out of the `changed_at = CASE ... IS DISTINCT FROM`
comparison is written to the database and never reaches a cached page: the site
serves the old value until the one-day ISR fallback, and nothing reports it.

A column may stay out of the comparison only with a reason in `NOT_COMPARED`.
"""

import re
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"

RUN_STAMPS = {"ingested_at", "last_listed_at", "last_seen_at", "changed_at"}

NOT_COMPARED = {
    ("votes", "scrutin_kind"): "a pure function of vote_title, which is compared",
    ("vote_amendments", "amendment_uid"): "provenance of the text, which is compared",
    ("vote_amendments", "is_sub_amendment"): "provenance of the text, which is compared",
    ("vote_articles", "text_uid"): "provenance of the text, which is compared",
    ("vote_articles", "article_label"): "provenance of the text, which is compared",
    ("vote_bills", "text_uid"): "provenance of the text, which is compared",
}

UPSERT = re.compile(r"INSERT INTO\s+(\w+)\b.*?DO UPDATE SET(.*?)\"\"\"", re.S)


def upserts():
    for path in sorted(SCRIPTS.glob("*.py")):
        source = path.read_text(encoding="utf-8")
        for match in UPSERT.finditer(source):
            table, body = match.group(1), match.group(2)
            if "changed_at" in body:
                yield pytest.param(path.name, table, body, id=f"{path.name}:{table}")


def overwritten(body: str) -> set[str]:
    return {column for column, _ in re.findall(r"^\s*(\w+)\s*=\s*EXCLUDED\.(\w+)", body, re.M)}


def compared(table: str, body: str) -> set[str]:
    case = re.search(r"changed_at\s*=\s*CASE(.*?)\bEND\b", body, re.S)
    assert case, "changed_at must be set through a CASE ... IS DISTINCT FROM ... END"
    return set(re.findall(rf"\b{table}\.(\w+)", case.group(1))) - {"changed_at"}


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
