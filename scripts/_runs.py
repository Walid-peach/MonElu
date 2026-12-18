"""The ingestion run ledger (#684, ADR-030 amendment, ADR-054 §7).

Every pipeline run is one `ingestion_runs` row, opened before its first step and
closed after its last, and every step it ran is one `ingestion_run_steps` row,
named after the step's script (`ingest_agenda`, `update_party`...). A feed run on
its own opens and closes a run of its own, so every row a feed writes carries the
id of a run that exists.

Every write commits at once: the orchestrator's connection stays open for the
whole pipeline, and a ledger row that waited for the end would be lost with a
crashed run.

Every run that opens a ledger row holds the ingestion advisory lock while it is
open, the pipeline and a feed run on its own alike, so runs never overlap and
row run ids only ever grow. A feed given the `--run-id` of a pipeline run is
covered by its parent's lock. A run still marked `running` when the next one
takes the lock died without closing; `abandon_unfinished_runs` marks it
`failed`.

A feed step that stamps `last_seen_run_id` also records `rows_seen`, how many
rows carried its run id when the step ended. It is counted under the lock, so
no later run has restamped any of them yet, and it never changes afterwards:
readers pick "the latest completed run that saw rows" from it, not from rows a
later run may have restamped since.
"""

from __future__ import annotations

import json
import os
import time
from collections.abc import Callable
from dataclasses import dataclass

from psycopg2 import sql

RUN_STATUSES = ("running", "succeeded", "partial", "failed")
STEP_STATUSES = ("succeeded", "failed")

INGESTION_LOCK_KEY = 7_391_204

SEEN_TABLES = {
    "ingest_agenda": "agenda_items",
    "ingest_dossiers": "dossiers",
}


class IngestionLockBusy(RuntimeError):
    """Another ingestion run holds the lock."""


def try_acquire_ingestion_lock(conn) -> bool:
    """Take the session-level ingestion lock on `conn` if it is free."""
    with conn.cursor() as cur:
        cur.execute("SELECT pg_try_advisory_lock(%s)", (INGESTION_LOCK_KEY,))
        acquired = cur.fetchone()[0]
    conn.commit()
    return acquired


def release_ingestion_lock(conn) -> None:
    with conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_unlock(%s)", (INGESTION_LOCK_KEY,))
    conn.commit()


def step_name(script: str) -> str:
    """The ledger name of the step a script runs: its file name without `.py`."""
    return os.path.splitext(os.path.basename(script))[0]


def open_run(conn, since: str | None = None) -> int:
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO ingestion_runs (since) VALUES (%s) RETURNING run_id",
            (since,),
        )
        run_id = cur.fetchone()[0]
    conn.commit()
    return run_id


def abandon_unfinished_runs(conn) -> int:
    """Mark every run still `running` as `failed`. Returns how many there were.

    Only for a caller that holds the ingestion lock: then no other pipeline run
    can be in progress, so a `running` row is one whose process died.
    """
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE ingestion_runs SET status = 'failed', finished_at = clock_timestamp() "
            "WHERE status = 'running'"
        )
        abandoned = cur.rowcount
    conn.commit()
    return abandoned


def record_step(
    conn,
    run_id: int,
    step: str,
    *,
    succeeded: bool,
    critical: bool,
    duration_s: float | None,
) -> None:
    """Write a step's outcome, with `rows_seen` for a step in `SEEN_TABLES`."""
    table = SEEN_TABLES.get(step)
    rows_seen = (
        sql.SQL("(SELECT COUNT(*) FROM {} WHERE last_seen_run_id = %(run_id)s)").format(
            sql.Identifier(table)
        )
        if table
        else sql.SQL("NULL")
    )
    with conn.cursor() as cur:
        cur.execute(
            sql.SQL(
                "INSERT INTO ingestion_run_steps "
                "(run_id, step, status, critical, duration_s, rows_seen) "
                "VALUES (%(run_id)s, %(step)s, %(status)s, %(critical)s, %(duration_s)s, {}) "
                "ON CONFLICT (run_id, step) DO UPDATE SET "
                "status = EXCLUDED.status, critical = EXCLUDED.critical, "
                "duration_s = EXCLUDED.duration_s, rows_seen = EXCLUDED.rows_seen, "
                "finished_at = clock_timestamp()"
            ).format(rows_seen),
            {
                "run_id": run_id,
                "step": step,
                "status": "succeeded" if succeeded else "failed",
                "critical": critical,
                "duration_s": None if duration_s is None else round(duration_s, 1),
            },
        )
    conn.commit()


def close_run(
    conn,
    run_id: int,
    status: str,
    *,
    cache_scope: dict | None = None,
    cache_scope_summary: str | None = None,
) -> None:
    """Close a run still `running`. A run already closed keeps its status."""
    if status not in RUN_STATUSES or status == "running":
        raise ValueError(f"not a closing run status: {status!r}")
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE ingestion_runs SET status = %s, finished_at = clock_timestamp(), "
            "cache_scope = %s, cache_scope_summary = %s WHERE run_id = %s AND status = 'running'",
            (
                status,
                None if cache_scope is None else json.dumps(cache_scope),
                cache_scope_summary,
                run_id,
            ),
        )
    conn.commit()


@dataclass(frozen=True)
class Run:
    """An open run and the connection its ledger rows are written on."""

    conn: object
    run_id: int

    def record(self, script: str, *, succeeded: bool, critical: bool, duration_s: float) -> None:
        record_step(
            self.conn,
            self.run_id,
            step_name(script),
            succeeded=succeeded,
            critical=critical,
            duration_s=duration_s,
        )


def run_alone(conn, script: str, since: str | None, work: Callable[[int], None]) -> int:
    """Run one feed outside the pipeline, as a run of its own. Returns its run id.

    The run takes the ingestion lock before it opens, as the pipeline does, and
    raises `IngestionLockBusy` without opening when another run holds it.
    `work` receives the run id and writes the feed. The step and the run close
    `failed` when it raises or exits, and the exception goes on.
    """
    if not try_acquire_ingestion_lock(conn):
        raise IngestionLockBusy("another ingestion run holds the lock; try again when it ends")
    try:
        abandon_unfinished_runs(conn)
        run_id = open_run(conn, since)
        step = step_name(script)
        started = time.perf_counter()
        try:
            work(run_id)
        except BaseException:
            conn.rollback()
            record_step(
                conn,
                run_id,
                step,
                succeeded=False,
                critical=True,
                duration_s=time.perf_counter() - started,
            )
            close_run(conn, run_id, "failed")
            raise
        record_step(
            conn,
            run_id,
            step,
            succeeded=True,
            critical=True,
            duration_s=time.perf_counter() - started,
        )
        close_run(conn, run_id, "succeeded")
        return run_id
    finally:
        release_ingestion_lock(conn)


LAST_RUNS_SQL = """
SELECT r.run_id, r.started_at, r.finished_at, r.status, r.cache_scope_summary,
       COALESCE(
           json_agg(json_build_object('step', s.step, 'status', s.status,
                                      'critical', s.critical, 'duration_s', s.duration_s,
                                      'rows_seen', s.rows_seen)
                    ORDER BY s.finished_at) FILTER (WHERE s.step IS NOT NULL),
           '[]'
       ) AS steps
FROM (SELECT * FROM ingestion_runs ORDER BY run_id DESC LIMIT %s) r
LEFT JOIN ingestion_run_steps s ON s.run_id = r.run_id
GROUP BY r.run_id, r.started_at, r.finished_at, r.status, r.cache_scope_summary
ORDER BY r.run_id DESC
"""
