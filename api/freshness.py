"""
api/freshness.py
The freshness address, `GET /health/freshness` (ADR-054 layer 10, #795).

The external checker (`scripts/external_check.py`) reads it to tell three
silences apart, each with its own threshold:

* `pipeline_run` - the last finished ingestion run. The daily job runs on
  weekdays at 06:00 UTC (`.github/workflows/ingest_prod.yml`), so the threshold
  is the schedule itself: once a scheduled run is `RUN_GRACE` overdue, a run
  must have finished since that slot. GitHub starts the job up to 20 h late, so
  the grace covers that and still ends before the next slot: a dead cron is red
  within a day, and a
  weekend is never mistaken for one.
* `publication` - the last approved publication. Until the B3 cutover (#796,
  #813) every successful run writes the published tables in place, so this
  reads `deputies.ingested_at` (rule 24); from the first row of `releases` it
  reads `releases.published_at` (ADR-054 §7), with no code change at cutover.
* `latest_vote` - the latest parliamentary vote. It stalls whenever the
  Assemblée does not sit, so it is suspended through the summer break between
  ordinary sessions (`RECESS_START` to `RECESS_END`, Paris dates) and reads
  `recess` there instead of `stale`.

`pipeline_run` reads the last `succeeded` or `partial` row of `ingestion_runs`
(#684) whose `PIPELINE_STEP` step succeeded: a partial run failed only
non-critical steps and still published. Only the daily pipeline
(`scripts/run_ingestion_prod.py`) runs that step, so a feed refreshed on its own
(`scripts/_runs.py` `run_alone`, agenda or dossiers) never stands in for a
missed pipeline. Once migration 025 exists the ledger is the only source: with
no pipeline row the signal is `missing`, never a legacy stamp a feed run may
have refreshed. Before migration 025 it reads `deputies.ingested_at`, which
every successful run stamps. Each signal names the source it read.

The body holds timestamps and thresholds only, no personal data, and the route
is never cached (`api/cache_headers.py`), so no copy outlives a threshold.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")

INGEST_HOUR_UTC = 6
INGEST_WEEKDAYS = frozenset(range(5))
INGEST_CRON = f"0 {INGEST_HOUR_UTC} * * 1-5"
RUN_GRACE = dt.timedelta(hours=21)
PUBLICATION_MAX_AGE = dt.timedelta(days=7)
VOTE_MAX_AGE = dt.timedelta(days=30)
RECESS_START = (7, 15)
RECESS_END = (10, 15)

OK = "ok"
STALE = "stale"
MISSING = "missing"
RECESS = "recess"
GREEN = frozenset({OK, RECESS})

RUN_SUCCEEDED_STATUSES = ("succeeded", "partial")
PIPELINE_STEP = "ingest_votes"

PIPELINE_RUN_SQL = """
SELECT MAX(r.finished_at)
FROM ingestion_runs r
JOIN ingestion_run_steps s ON s.run_id = r.run_id
WHERE r.status = ANY(%s) AND s.step = %s AND s.status = 'succeeded'
"""


@dataclass(frozen=True)
class Moments:
    """What the database says happened last, and where each value came from."""

    run_at: dt.datetime | None
    run_source: str
    publication_at: dt.datetime | None
    publication_source: str
    vote_at: dt.datetime | None


def last_scheduled_run(moment: dt.datetime) -> dt.datetime:
    """The latest weekday 06:00 UTC slot at or before `moment`."""
    utc = moment.astimezone(dt.UTC)
    slot = utc.replace(hour=INGEST_HOUR_UTC, minute=0, second=0, microsecond=0)
    if slot > utc:
        slot -= dt.timedelta(days=1)
    while slot.weekday() not in INGEST_WEEKDAYS:
        slot -= dt.timedelta(days=1)
    return slot


def in_recess(now: dt.datetime) -> bool:
    day = now.astimezone(PARIS)
    return RECESS_START <= (day.month, day.day) < RECESS_END


def _signal(source: str, at: dt.datetime | None, required_since: dt.datetime, threshold: str):
    if at is None:
        status = MISSING
    elif at >= required_since:
        status = OK
    else:
        status = STALE
    return {
        "status": status,
        "source": source,
        "at": at.isoformat() if at else None,
        "required_since": required_since.isoformat(),
        "threshold": threshold,
    }


def evaluate(moments: Moments, now: dt.datetime) -> dict:
    """The three signals and the overall verdict, for `now`."""
    run = _signal(
        moments.run_source,
        moments.run_at,
        last_scheduled_run(now - RUN_GRACE),
        f"a run finished since the last weekday {INGEST_HOUR_UTC:02d}:00 UTC slot, "
        f"once that slot is {int(RUN_GRACE.total_seconds() // 3600)} h overdue",
    )
    publication = _signal(
        moments.publication_source,
        moments.publication_at,
        now - PUBLICATION_MAX_AGE,
        f"published within {PUBLICATION_MAX_AGE.days} days",
    )
    vote = _signal(
        "votes.voted_at",
        moments.vote_at,
        now - VOTE_MAX_AGE,
        f"a vote within {VOTE_MAX_AGE.days} days, suspended from "
        f"{RECESS_START[1]:02d}/{RECESS_START[0]:02d} to {RECESS_END[1]:02d}/{RECESS_END[0]:02d}",
    )
    if vote["status"] == STALE and in_recess(now):
        vote["status"] = RECESS
    signals = {"pipeline_run": run, "publication": publication, "latest_vote": vote}
    healthy = all(s["status"] in GREEN for s in signals.values())
    return {
        "status": OK if healthy else STALE,
        "checked_at": now.isoformat(),
        "signals": signals,
    }


def _scalar(cur, sql: str, params: tuple = ()):
    cur.execute(sql, params)
    row = cur.fetchone()
    return next(iter(row.values())) if row else None


def read_moments(conn) -> Moments:
    """Read the three moments; raises if the database is unreachable."""
    with conn.cursor() as cur:
        has_runs = _scalar(cur, "SELECT to_regclass('public.ingestion_runs') IS NOT NULL")
        has_releases = _scalar(cur, "SELECT to_regclass('public.releases') IS NOT NULL")
        stamped = _scalar(cur, "SELECT MAX(ingested_at) FROM deputies")

        run_at, run_source = stamped, "deputies.ingested_at"
        if has_runs:
            run_at = _scalar(cur, PIPELINE_RUN_SQL, (list(RUN_SUCCEEDED_STATUSES), PIPELINE_STEP))
            run_source = "ingestion_runs.finished_at"

        publication_at, publication_source = None, "deputies.ingested_at"
        if has_releases:
            publication_at = _scalar(cur, "SELECT MAX(published_at) FROM releases")
            publication_source = "releases.published_at"
        if publication_at is None:
            publication_at, publication_source = stamped, "deputies.ingested_at"

        vote_at = _scalar(cur, "SELECT MAX(voted_at) FROM votes")
    return Moments(run_at, run_source, publication_at, publication_source, vote_at)
