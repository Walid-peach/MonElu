"""
api/agenda_visibility.py

The one definition of which agenda items are visible (ADR-030 §2 as amended by
#684).

An item is visible when both conditions hold:
- it was seen by the latest completed agenda run, or by a run after it: its
  `last_seen_run_id` is at least the highest run id whose `ingest_agenda` step
  succeeded in `ingestion_run_steps` with a `rows_seen` above zero;
- neither its réunion nor its own state is cancelled.

An item the feed dropped keeps the id of the last run that saw it, so it
disappears as soon as a later agenda step succeeds. An item seen by a run still
in progress, or by one whose step failed after its upsert committed, is already
shown: it came from the feed, and nothing it replaces has been withdrawn yet.
Before any agenda run has completed, every item a run saw is shown.
`rows_seen` is counted when the step ends and never changes, so a later run
restamping every item a run saw cannot move the cutoff back.
A completed run that wrote no item moves nothing, as under the timestamp rule
before it: `check_agenda_yield` in `scripts/ingest_agenda.py` is what fails a
run whose feed stopped parsing.
Visibility no longer depends on `ingest_agenda.py` writing a run in one
transaction: every batch of a run carries the same run id.

Imported by every reader that has to agree with `GET /agenda`:
`api/routers/agenda.py` (and through its query `api/routers/feed.py`),
`scripts/generate_agenda_summaries.py` (summarizing a hidden item is spend with
nothing to show) and `visible_agenda_count()` in `scripts/run_ingestion_prod.py`
(the cache scope's withdrawn-item check).
"""

AGENDA_STEP = "ingest_agenda"

CANCELLED_STATES = ("Annulé", "Supprimé")

if any("'" in state or "%" in state for state in CANCELLED_STATES):
    raise ValueError("CANCELLED_STATES must not contain ' or %")
_CANCELLED_SQL = ", ".join(f"'{state}'" for state in CANCELLED_STATES)


def visible_agenda_predicate(alias: str = "agenda_items") -> str:
    """The SQL condition an `agenda_items` row must meet to be shown.

    `alias` is how the calling query names the table. The condition binds no
    parameters, so it can go into any query's WHERE clause as it is.
    """
    if not alias.isidentifier():
        raise ValueError(f"not an SQL table alias: {alias!r}")
    return (
        f"{alias}.last_seen_run_id >= COALESCE((SELECT MAX(s.run_id) FROM ingestion_run_steps s"
        f" WHERE s.step = '{AGENDA_STEP}' AND s.status = 'succeeded' AND s.rows_seen > 0), 0)"
        f" AND {alias}.reunion_etat NOT IN ({_CANCELLED_SQL})"
        f" AND ({alias}.point_etat IS NULL OR {alias}.point_etat NOT IN ({_CANCELLED_SQL}))"
    )
