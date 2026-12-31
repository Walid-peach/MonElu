"""
run_ingestion_prod.py
Runs all three ingestion steps in sequence: deputies → votes → positions.
Designed to be triggered as a one-off Railway job or run locally.

Usage:
    python scripts/run_ingestion_prod.py                      # default: rolling 12 months
    python scripts/run_ingestion_prod.py --since 2024-07-07   # full legislature 17
    python scripts/run_ingestion_prod.py --since 2026-01-01   # current year only
"""

import argparse
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import date, timedelta

import psycopg2
from dotenv import load_dotenv
from psycopg2 import sql

try:
    from scripts._cache_scope import CacheScope, changed_ids, publish_scope, read_changed_ids
    from scripts._http import download_with_retry
    from scripts._runs import (
        INGESTION_LOCK_KEY,
        Run,
        abandon_unfinished_runs,
        close_run,
        open_run,
        try_acquire_ingestion_lock,
    )
except ImportError:  # running as a plain file: python scripts/run_ingestion_prod.py
    from _cache_scope import CacheScope, changed_ids, publish_scope, read_changed_ids
    from _http import download_with_retry
    from _runs import (
        INGESTION_LOCK_KEY,
        Run,
        abandon_unfinished_runs,
        close_run,
        open_run,
        try_acquire_ingestion_lock,
    )

# The repository root, so `api` imports when this runs as a plain file, which is
# how ingest_prod.yml runs it.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from api.agenda_visibility import visible_agenda_predicate  # noqa: E402

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

# Resolve the project root (one level up from this script)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Arbitrary app-specific key — must be unique across all pg_advisory_lock callers in this DB.
_INGESTION_LOCK_KEY = INGESTION_LOCK_KEY

_ALLOWED_TABLES = {"deputies", "votes", "vote_positions", "document_chunks"}

AN_BASE_URL = os.getenv("AN_API_BASE_URL", "https://data.assemblee-nationale.fr")
SCRUTINS_ZIP_PATH = "/static/openData/repository/17/loi/scrutins/Scrutins.json.zip"
DEPUTIES_ZIP_PATH = (
    "/static/openData/repository/17/amo/deputes_actifs_mandats_actifs_organes"
    "/AMO10_deputes_actifs_mandats_actifs_organes.json.zip"
)

# Keeps this step and summarize_backfill.yml inside Groq's free daily quota while
# the amendment summaries are rewritten; the rest wait for the next run (#630).
DAILY_SUMMARY_LIMIT = 60

NON_CRITICAL_TIMEOUT_S = 600
NON_CRITICAL_BUDGET_S = 900


@dataclass
class TimeBudget:
    """The time the non-critical steps of one run still have between them."""

    left_s: float = NON_CRITICAL_BUDGET_S


def _download_zips(tmp_dir: str) -> tuple[str, str]:
    """Download each AN ZIP once; the steps read them via --zip-path."""
    scrutins_path = os.path.join(tmp_dir, "Scrutins.json.zip")
    deputies_path = os.path.join(tmp_dir, "AMO10_deputes.json.zip")

    log.info("Downloading scrutins ZIP once for votes + positions…")
    with open(scrutins_path, "wb") as fh:
        fh.write(download_with_retry(f"{AN_BASE_URL}{SCRUTINS_ZIP_PATH}"))

    log.info("Downloading deputies/organes ZIP once for deputies + party fix…")
    with open(deputies_path, "wb") as fh:
        fh.write(download_with_retry(f"{AN_BASE_URL}{DEPUTIES_ZIP_PATH}"))

    return scrutins_path, deputies_path


def _try_acquire_lock(conn) -> bool:
    return try_acquire_ingestion_lock(conn)


def row_count(conn, table: str) -> int:
    if table not in _ALLOWED_TABLES:
        raise ValueError(f"Unknown table: {table!r}")
    with conn.cursor() as cur:
        cur.execute(sql.SQL("SELECT COUNT(*) FROM {}").format(sql.Identifier(table)))
        return cur.fetchone()[0]


def _now(conn):
    """Server-side wall clock, so the change window is measured on the DB.

    ``clock_timestamp()`` rather than ``NOW()``: ``NOW()`` is the *transaction*
    start time, and this connection is held open for the whole pipeline, so it
    would return a moment from before the run and mark every row changed.
    """
    with conn.cursor() as cur:
        cur.execute("SELECT clock_timestamp()")
        return cur.fetchone()[0]


def visible_agenda_count(conn) -> int:
    """How many agenda items the API would currently show.

    Under ADR-030 an item disappears from the feed by *omission*: it is simply
    not upserted, so neither `changed_at` nor any state column moves and the
    row-level change detection cannot see it. Comparing this count either side
    of the agenda step catches the drop - which matters because the homepage
    bakes a 7-day agenda window into a page cached for a day.

    The condition is GET /agenda's own (api/agenda_visibility.py), cancelled
    states included. Before #684 this counted cancelled items too, so dropping
    an item the API already hid still purged the agenda pages.
    """
    with conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) FROM agenda_items WHERE {visible_agenda_predicate()}")
        return cur.fetchone()[0]


def run_step(
    label: str,
    script: str,
    extra_args: list[str] | None = None,
    critical: bool = True,
    run: Run | None = None,
    budget: TimeBudget | None = None,
) -> float | None:
    """Run a script file as a subprocess, streaming its output. Returns elapsed seconds.

    Non-critical steps (party/department enrichment, vote summaries) must not take
    down the whole pipeline: deputies/votes/positions have already committed by the
    time these run, and a crash here previously aborted main() before the `new_votes`
    GITHUB_OUTPUT was written, which silently skipped the downstream RAG rebuild and
    dbt run/test/snapshot workflow steps too (2026-07 incident: an unrelated organeRef
    parsing bug in the party step blocked mart refreshes for days even though votes
    and positions had ingested fine). A non-critical failure logs a `::error::`
    annotation, visible in the run summary, and returns None instead of raising.
    One that hangs is killed after NON_CRITICAL_TIMEOUT_S and counts as failed:
    on 2026-12-25 a stalled amendments download ran until the job was cancelled.
    `budget` is shared by all of them, so several slow steps cannot use up the
    job either; once it is spent the remaining steps fail without starting.

    With `run`, the outcome is also an `ingestion_run_steps` row, written before
    a critical failure raises (#684).
    """
    script_path = os.path.join(PROJECT_ROOT, "scripts", script)
    cmd = [sys.executable, script_path] + (extra_args or [])
    log.info("━━━ Starting: %s ━━━", label)
    t0 = time.perf_counter()
    env = {**os.environ, "PYTHONPATH": PROJECT_ROOT}
    timeout = None if critical else NON_CRITICAL_TIMEOUT_S
    if timeout is not None and budget is not None:
        timeout = min(timeout, budget.left_s)
    failure = None
    if timeout is not None and timeout <= 0:
        failure = f"no time left in the {NON_CRITICAL_BUDGET_S}s shared by non-critical steps"
    else:
        try:
            result = subprocess.run(cmd, cwd=PROJECT_ROOT, env=env, timeout=timeout)
            if result.returncode != 0:
                failure = f"exit code {result.returncode}"
        except subprocess.TimeoutExpired:
            failure = f"a timeout after {timeout:.0f}s"
    elapsed = time.perf_counter() - t0
    if budget is not None:
        budget.left_s -= elapsed
    if run is not None:
        run.record(script, succeeded=failure is None, critical=critical, duration_s=elapsed)
    if failure is not None:
        message = f"{label} failed with {failure}"
        if critical:
            raise RuntimeError(message)
        print(f"::error::{message} (non-critical - pipeline continues)")
        log.error("━━━ Failed (non-critical): %s ━━━", label)
        return None
    log.info("━━━ Done: %s (%.1fs) ━━━", label, elapsed)
    return elapsed


def _close_failed_run(conn, run_id: int) -> None:
    """Close the run as failed, without hiding the error that ended it.

    When the ledger write fails too, the row stays `running` and the next run
    marks it failed when it takes the lock.
    """
    try:
        conn.rollback()
        close_run(conn, run_id, "failed")
    except Exception:
        log.exception("Could not close run %s as failed.", run_id)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run full MonÉlu ingestion pipeline")
    parser.add_argument(
        "--since",
        default=(date.today() - timedelta(days=365)).isoformat(),
        help="Only ingest votes on or after this date (YYYY-MM-DD). Default: rolling 12 months.",
    )
    args = parser.parse_args()

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise EnvironmentError("DATABASE_URL is not set.")

    log.info("Ingestion window: since %s", args.since)

    # Hold this connection open for the full pipeline — advisory lock is session-scoped
    # and auto-releases when the connection closes.
    lock_conn = psycopg2.connect(database_url)
    if not _try_acquire_lock(lock_conn):
        log.warning("Another ingestion job is already running — exiting to avoid conflicts.")
        lock_conn.close()
        sys.exit(0)

    log.info("Advisory lock acquired (key=%d).", _INGESTION_LOCK_KEY)
    abandoned = abandon_unfinished_runs(lock_conn)
    if abandoned:
        log.warning("Marked %d unfinished earlier run(s) as failed.", abandoned)
    run = Run(lock_conn, open_run(lock_conn, args.since))
    log.info("Ingestion run %s opened.", run.run_id)
    total_start = time.perf_counter()
    # Read before any step writes, so `ingested_at >= run_started_at` is exactly
    # "this run changed it" (GH #353). The upserts all carry an IS DISTINCT FROM
    # guard, so an AN record republished unchanged is not in the window.
    run_started_at = _now(lock_conn)
    scope = CacheScope()
    budget = TimeBudget()

    soft_failures: list[str] = []
    # Holds the summary generators' changed-id files. Not the `tmp_dir` below:
    # that one closes after the ZIP-driven steps, and the generators run later.
    ids_dir = tempfile.mkdtemp(prefix="monelu-ingest-")

    def _fmt(elapsed: float | None) -> str:
        return f"{elapsed:5.1f}s" if elapsed is not None else " skip "

    try:
        votes_before = row_count(lock_conn, "votes")
        agenda_visible_before = visible_agenda_count(lock_conn)

        with tempfile.TemporaryDirectory() as tmp_dir:
            scrutins_zip, deputies_zip = _download_zips(tmp_dir)

            t_deputies = run_step(
                "Deputies", "ingest_deputies.py", ["--zip-path", deputies_zip], run=run
            )
            t_votes = run_step(
                "Votes",
                "ingest_votes.py",
                ["--since", args.since, "--zip-path", scrutins_zip],
                run=run,
            )
            t_positions = run_step(
                "Positions",
                "ingest_positions.py",
                ["--since", args.since, "--zip-path", scrutins_zip],
                run=run,
            )
            t_party = run_step(
                "Fix party + department names",
                "update_party.py",
                ["--zip-path", deputies_zip],
                critical=False,
                run=run,
                budget=budget,
            )
            if t_party is None:
                soft_failures.append("Fix party + department names")

            # Non-critical: the agenda export is a separate feed (MON-210,
            # ADR-030) from the scrutins/deputies ZIPs above, so a failure here
            # must not block core votes/deputies/positions ingestion.
            #
            # Deliberately still non-critical now that the step can exit 1 on a
            # feed reshape (MON-249): a hard exit is not silent here — run_step
            # emits an ::error:: annotation, the step name lands in the
            # soft_failures GITHUB_OUTPUT, and ingest_prod.yml turns that into a
            # step-summary warning plus a notification email. Promoting agenda to
            # critical would let an upstream agenda-only change block the votes
            # and positions ingestion that ADR-030 explicitly separated it from.
            t_agenda = run_step(
                "Agenda",
                "ingest_agenda.py",
                ["--since", args.since, "--run-id", str(run.run_id)],
                critical=False,
                run=run,
                budget=budget,
            )
            if t_agenda is None:
                soft_failures.append("Agenda")

            # Non-critical for the same reason as the agenda step above: the
            # dossiers export is a third, independent feed (MON-243, ADR-035),
            # and a failure there must not block deputies/votes/positions.
            #
            # Runs after Votes, not before: the step ends by recomputing
            # `dossiers.has_scrutins` from `votes.dossier_id`, so a scrutin
            # ingested this morning gives its bill a page the same run.
            # It takes no --since: the acte parcours is the full legislature by
            # construction (ADR-035 §1 - it is complete precisely where
            # `votes.dossier_id` is not), and the export is 10 MB.
            t_dossiers = run_step(
                "Dossiers",
                "ingest_dossiers.py",
                ["--run-id", str(run.run_id)],
                critical=False,
                run=run,
                budget=budget,
            )
            if t_dossiers is None:
                soft_failures.append("Dossiers")

            # Non-critical for the same reason, and after Votes because it
            # matches scrutin titles to the official amendments (#630, ADR-043).
            # It only downloads the export when a vote in the window has no text.
            t_amendments = run_step(
                "Amendments",
                "ingest_amendments.py",
                ["--since", args.since],
                critical=False,
                run=run,
                budget=budget,
            )
            if t_amendments is None:
                soft_failures.append("Amendments")

            # Same reasoning for article text (#642, ADR-044).
            t_articles = run_step(
                "Articles",
                "ingest_articles.py",
                ["--since", args.since],
                critical=False,
                run=run,
                budget=budget,
            )
            if t_articles is None:
                soft_failures.append("Articles")

            # Same reasoning for whole-text votes (#645, ADR-046).
            t_bills = run_step(
                "Bills",
                "ingest_bills.py",
                ["--since", args.since],
                critical=False,
                run=run,
                budget=budget,
            )
            if t_bills is None:
                soft_failures.append("Bills")

        n_deputies = row_count(lock_conn, "deputies")
        n_votes = row_count(lock_conn, "votes")
        n_positions = row_count(lock_conn, "vote_positions")

        new_votes = n_votes - votes_before
        log.info("New votes ingested this run: %d", new_votes)

        # What this run actually changed, for the targeted frontend purge
        # (GH #353). Taken here rather than at the end so a summary write, which
        # deliberately leaves `ingested_at` alone, cannot be mistaken for an
        # upstream record change: the `votes` family carries the `health` tag,
        # and the root layout reads `/health`, so claiming it purges every page
        # on the site.
        changed_votes = changed_ids(lock_conn, "votes", "vote_id", run_started_at)
        changed_deputies = changed_ids(lock_conn, "deputies", "deputy_id", run_started_at)
        changed_position_votes = changed_ids(lock_conn, "vote_positions", "vote_id", run_started_at)
        changed_agenda = changed_ids(lock_conn, "agenda_items", "point_uid", run_started_at)

        scope.add_votes(changed_votes)
        scope.add_deputies(changed_deputies)
        scope.add_position_votes(changed_position_votes)
        # An item withdrawn from the AN feed is never upserted, so no row-level
        # timestamp moves - only the visible count does (see visible_agenda_count).
        if changed_agenda or visible_agenda_count(lock_conn) != agenda_visible_before:
            scope.add_family("agenda")
        if changed_votes or changed_deputies or changed_position_votes:
            # `dbt run` rebuilds the marts unconditionally after this script, but
            # the marts only *change* when their sources did.
            scope.add_family("marts")

        log.info(
            "Changed this run — votes: %d, deputies: %d, scrutins with position "
            "changes: %d, agenda items: %d",
            len(changed_votes),
            len(changed_deputies),
            len(changed_position_votes),
            len(changed_agenda),
        )

        # Write new_votes as soon as it is known — a summaries failure below must
        # not lose this signal for downstream workflow steps.
        github_output = os.getenv("GITHUB_OUTPUT")
        if github_output:
            with open(github_output, "a") as f:
                f.write(f"new_votes={new_votes}\n")

        # Always run summaries: the `summary_plain IS NULL` query no-ops when there is
        # nothing to do, and this retries any failure from *this run's* --since window
        # without waiting for the next new vote. It is not the full retry backstop —
        # summarize_backfill.yml (07:00 UTC daily) is the one that sweeps every vote
        # with summary_plain IS NULL regardless of window, so a summary that fails here
        # still gets picked up there even if it falls outside `args.since`. Do not
        # remove summarize_backfill.yml as "redundant" with this step. Non-critical: a
        # Groq/OpenAI outage here must not block the dbt run/RAG rebuild that follows
        # this script.
        vote_summary_ids_path = os.path.join(ids_dir, "vote_summaries.txt")
        t_summaries = run_step(
            "Vote summaries",
            "generate_vote_summaries.py",
            [
                "--since",
                args.since,
                "--limit",
                str(DAILY_SUMMARY_LIMIT),
                "--changed-ids-out",
                vote_summary_ids_path,
            ],
            critical=False,
            run=run,
            budget=budget,
        )
        if t_summaries is None:
            soft_failures.append("Vote summaries")

        # Agenda one-liners (MON-211, ADR-030 §5). Same contract as vote
        # summaries above: the `summary_plain IS NULL` query no-ops when there
        # is nothing to do, so a re-run costs nothing, and a Groq outage here
        # must not block the dbt run / RAG rebuild that follow this script.
        # Runs after the agenda ingestion above, which is what both supplies
        # new items and clears the summaries of reworded ones.
        #
        # Unlike vote summaries there is no daily backfill workflow behind this
        # one: agenda items are only worth summarizing while they are still
        # upcoming, so a failure is retried by tomorrow's run or not at all.
        agenda_summary_ids_path = os.path.join(ids_dir, "agenda_summaries.txt")
        t_agenda_summaries = run_step(
            "Agenda summaries",
            "generate_agenda_summaries.py",
            ["--changed-ids-out", agenda_summary_ids_path],
            critical=False,
            run=run,
            budget=budget,
        )
        if t_agenda_summaries is None:
            soft_failures.append("Agenda summaries")

        # A generator that died mid-sweep may have committed summaries it never
        # got to report. It writes its file after every committed batch, so the
        # window is small - but a crash before the first write leaves no file at
        # all, and an empty read would silently claim "nothing was summarized".
        if t_summaries is None and not os.path.exists(vote_summary_ids_path):
            scope.force_full_purge("vote summaries failed before reporting what it wrote")
        scope.add_summaries(read_changed_ids(vote_summary_ids_path))

        if t_agenda_summaries is None and not os.path.exists(agenda_summary_ids_path):
            scope.force_full_purge("agenda summaries failed before reporting what it wrote")
        if read_changed_ids(agenda_summary_ids_path):
            scope.add_family("agenda")

        # soft_failures is only fully known once every non-critical step has run,
        # so it is written last, separately from new_votes above.
        if github_output:
            with open(github_output, "a") as f:
                f.write(f"soft_failures={','.join(soft_failures)}\n")

        # Published last: the revalidate step in ingest_prod.yml reads this and
        # POSTs it as the request body. An unset variable there means an empty
        # body, which the endpoint treats as the full, conservative purge - so
        # every way this can go wrong over-purges rather than under-purges.
        publish_scope(scope)
        log.info("Cache invalidation scope: %s", scope.describe())
        close_run(
            lock_conn,
            run.run_id,
            "partial" if soft_failures else "succeeded",
            cache_scope=scope.to_payload(),
            cache_scope_summary=scope.describe(),
        )

        total_elapsed = time.perf_counter() - total_start

        log.info("")
        log.info("╔══════════════════════════════════════╗")
        log.info("║         INGESTION COMPLETE           ║")
        log.info("╠══════════════════════════════════════╣")
        log.info("║  Deputies  : %6d   (%5.1fs)      ║", n_deputies, t_deputies)
        log.info("║  Votes     : %6d   (%5.1fs)      ║", n_votes, t_votes)
        log.info("║  Positions : %6d   (%5.1fs)      ║", n_positions, t_positions)
        log.info("║  Party fix :          (%s)      ║", _fmt(t_party))
        log.info("║  Agenda    :          (%s)      ║", _fmt(t_agenda))
        log.info("║  Dossiers  :          (%s)      ║", _fmt(t_dossiers))
        log.info("║  Amendments:          (%s)      ║", _fmt(t_amendments))
        log.info("║  Articles  :          (%s)      ║", _fmt(t_articles))
        log.info("║  Summaries :          (%s)      ║", _fmt(t_summaries))
        log.info("║  Agenda sum:          (%s)      ║", _fmt(t_agenda_summaries))
        log.info("╠══════════════════════════════════════╣")
        log.info("║  Total time: %.1fs                   ║", total_elapsed)
        log.info("╚══════════════════════════════════════╝")

        if soft_failures:
            print(
                f"::warning::Ingestion completed with non-critical failures: "
                f"{', '.join(soft_failures)}. Core data (deputies/votes/positions) is fine; "
                f"these steps should be re-run or fixed."
            )
    except BaseException as exc:
        reason = str(exc).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print(f"::error::Ingestion failed: {reason}", flush=True)
        log.error("Ingestion failed — see above for details.")
        _close_failed_run(lock_conn, run.run_id)
        raise
    finally:
        shutil.rmtree(ids_dir, ignore_errors=True)
        lock_conn.close()


if __name__ == "__main__":
    main()
