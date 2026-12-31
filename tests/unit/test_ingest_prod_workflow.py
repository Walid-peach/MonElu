"""
Guards the ingest_prod.yml operational-tail contract (MON-250).

GitHub Actions skips every subsequent step once one fails, so a blocking
data-quality assertion in the middle of the daily job silently removes the
operational steps after it - cache revalidation, the MON-171 quiz gate and the
MON-225 database-size probe - for the whole day. During a recess it did so
every day, because `dbt source freshness` trips on the same stale data on each
run.

The fix is structural rather than behavioral, so these tests assert the
structure: every step between `dbt run` and the gate must be non-blocking, and
the gate must turn their recorded outcomes back into a red job.
"""

import pathlib

import pytest

yaml = pytest.importorskip("yaml")

WORKFLOW = pathlib.Path(__file__).resolve().parents[2] / ".github" / "workflows" / "ingest_prod.yml"

# Steps whose failure must fail the job, but only via the gate — never by
# aborting the steps that follow them.
#
# `revalidate` joined this list in GH #352: it was warning-only under MON-250,
# which fit when a missed purge cost the hour or so until the next ISR window.
# Every interval is now a one-day fallback and /api/revalidate is the only
# mechanism that publishes ingested data to the site, so a missed purge is a
# day of stale pages.
GATED_STEP_IDS = (
    "dbt_snapshot",
    "dbt_test",
    "dbt_freshness",
    "quiz_votes",
    "revalidate",
    "rag_index",
)


@pytest.fixture(scope="module")
def steps() -> list[dict]:
    return yaml.safe_load(WORKFLOW.read_text())["jobs"]["ingest"]["steps"]


def _index_of(steps: list[dict], name_prefix: str) -> int:
    for i, step in enumerate(steps):
        if step.get("name", "").startswith(name_prefix):
            return i
    raise AssertionError(f"no step named {name_prefix!r} in {WORKFLOW.name}")


def test_every_step_in_the_operational_tail_is_non_blocking(steps):
    """The core invariant: nothing between `dbt run` and the gate may abort the
    steps after it. A new blocking step added there re-introduces MON-250."""
    start = _index_of(steps, "Run dbt transformations")
    gate = _index_of(steps, "Data-quality gate")
    tail = steps[start + 1 : gate]
    assert tail, "operational tail is empty — the step order changed"
    blocking = [s["name"] for s in tail if s.get("continue-on-error") is not True]
    assert not blocking, (
        f"these steps run between `dbt run` and the data-quality gate without "
        f"continue-on-error, so a failure there skips everything after them: {blocking}"
    )


def test_operational_tail_runs_even_after_an_earlier_failure(steps):
    start = _index_of(steps, "Run dbt transformations")
    gate = _index_of(steps, "Data-quality gate")
    for step in steps[start + 1 : gate + 1]:
        assert "cancelled()" in str(step.get("if", "")), (
            f"{step['name']!r} would be skipped by the implicit success() once an "
            f"earlier step fails — it needs an explicit !cancelled() condition"
        )


@pytest.mark.parametrize("name", ["Install dbt", "Write dbt profiles.yml", "Install dbt packages"])
def test_dbt_is_installed_even_when_the_ingestion_failed(steps, name):
    """Without dbt the checks exit 127, and the gate reports that as stale data."""
    exact = next(s for s in steps if s.get("name") == name)
    assert "!cancelled()" in str(exact.get("if", ""))


def test_dbt_run_is_skipped_when_the_ingestion_failed(steps):
    """Without a condition of its own, a step runs only if every earlier one succeeded."""
    assert "if" not in steps[_index_of(steps, "Run dbt transformations")]


def test_the_gate_does_not_claim_the_ingestion_completed(steps):
    """The gate also runs after a failed ingestion."""
    assert "completed" not in steps[_index_of(steps, "Data-quality gate")]["run"]


def test_gate_fails_the_job_on_every_gated_step(steps):
    gate = steps[_index_of(steps, "Data-quality gate")]
    assert gate.get("continue-on-error") is not True, "the gate itself must be able to fail the job"
    for step_id in GATED_STEP_IDS:
        assert f"steps.{step_id}.outcome" in gate["run"], (
            f"the gate does not check steps.{step_id}.outcome, so that step's "
            f"failure would leave the job green"
        )


def test_every_gated_id_exists_and_is_non_blocking(steps):
    by_id = {s["id"]: s for s in steps if "id" in s}
    for step_id in GATED_STEP_IDS:
        assert step_id in by_id, f"the gate references steps.{step_id} but no step has that id"
        assert by_id[step_id].get("continue-on-error") is True


def test_revalidation_failure_fails_the_job(steps):
    """A failed purge is now a day of stale pages, not a cosmetic delay, so it
    joins the assertions that exit 1 (GH #352) — while still being
    continue-on-error, so it cannot skip the operational steps after it."""
    revalidate = steps[_index_of(steps, "Revalidate frontend cache")]
    assert revalidate.get("id") == "revalidate"
    assert revalidate.get("continue-on-error") is True
    gate_run = steps[_index_of(steps, "Data-quality gate")]["run"]
    # Inside the block that appends to `failed`, which is what exits 1.
    _, marker, fail_section = gate_run.partition("failed=()")
    assert marker, "the gate no longer builds a `failed` array — update this test"
    assert "steps.revalidate.outcome" in fail_section


def test_revalidation_retries_before_the_gate_calls_it_a_failure(steps):
    """The gate makes this fatal, so a single transient blip must not redden
    the daily run on its own."""
    revalidate = steps[_index_of(steps, "Revalidate frontend cache")]
    assert "--retry" in revalidate["run"]


def test_database_size_probe_is_not_gated(steps):
    """A transient /health hiccup is a monitoring gap, not an ingestion
    failure — it must not send a false 'ingestion failed' alert."""
    gate = steps[_index_of(steps, "Data-quality gate")]
    assert "steps.db_size.outcome" not in gate["run"]


def test_gate_precedes_the_failure_notifications(steps):
    gate = _index_of(steps, "Data-quality gate")
    assert gate < _index_of(steps, "Notify failure")
    assert gate < _index_of(steps, "Email failure alert")


@pytest.mark.parametrize("name", ["Notify failure", "Email failure alert"])
def test_a_cancelled_run_is_reported_like_a_failed_one(steps, name):
    """GitHub cancels a job that hits its time limit, and `failure()` is false then."""
    condition = steps[_index_of(steps, name)]["if"]
    assert "failure() || cancelled()" in condition
    assert "!cancelled()" not in condition


def test_long_steps_time_out_before_the_job_does(steps):
    """A step past its limit fails and the tail still runs; a job past its limit is cancelled."""
    job = yaml.safe_load(WORKFLOW.read_text())["jobs"]["ingest"]
    long_steps = [steps[_index_of(steps, n)] for n in ("Run ingestion", "Rebuild RAG index")]
    room_for_the_rest = 5
    assert (
        sum(s["timeout-minutes"] for s in long_steps) + room_for_the_rest
        <= (job["timeout-minutes"])
    )


def test_dbt_test_and_source_freshness_are_separate_steps(steps):
    """Split so the run summary says which assertion tripped (MON-250)."""
    test_step = steps[_index_of(steps, "dbt test")]
    freshness_step = steps[_index_of(steps, "dbt source freshness")]
    assert "dbt source freshness" not in test_step["run"]
    assert "dbt test" not in freshness_step["run"]


def test_soft_failure_report_survives_a_red_gate(steps):
    """A data-quality failure must not swallow the soft-failure report the
    2026-07 organeRef incident showed is needed."""
    for name in ("Notify soft failures", "Email soft-failure alert"):
        assert "cancelled()" in str(steps[_index_of(steps, name)]["if"])


# ---------------------------------------------------------------------------
# Scoped cache invalidation (GH #353)
# ---------------------------------------------------------------------------


def test_revalidate_posts_the_published_cache_scope(steps: list[dict]) -> None:
    """The purge must carry the run's change manifest, not an empty request.

    Without `--data "$CACHE_SCOPE"` the endpoint falls back to the full purge,
    which is safe but is exactly the cost GH #353 removes - and nothing else in
    the pipeline would report the regression.
    """
    step = steps[_index_of(steps, "Revalidate frontend cache")]
    assert step["env"]["CACHE_SCOPE"] == "${{ steps.ingest.outputs.cache_scope }}"
    assert '--data "$CACHE_SCOPE"' in step["run"]


def test_revalidate_reports_the_scope_in_the_job_summary(steps: list[dict]) -> None:
    """A purge nobody can see the shape of is a purge nobody can debug."""
    step = steps[_index_of(steps, "Revalidate frontend cache")]
    assert "GITHUB_STEP_SUMMARY" in step["run"]
    assert "Cache invalidation" in step["run"]


def test_revalidate_never_substitutes_an_empty_targeted_scope(steps: list[dict]) -> None:
    """An unpublished scope must send nothing, which the endpoint reads as "purge all".

    Sending `{}` or `{"families":[]}` on a crashed run would purge *nothing* and
    leave the site a day stale with a green workflow.
    """
    run = steps[_index_of(steps, "Revalidate frontend cache")]["run"]
    assert '--data "{}"' not in run
    assert '"families":[]' not in run


def test_a_failed_rag_rebuild_cannot_skip_dbt_run(steps):
    """A RAG rebuild failure keeps the previous index live (MON-233); it must not
    also skip `dbt run` and leave the marts a day behind the raw tables."""
    rag = _index_of(steps, "Rebuild RAG index")
    dbt_run = _index_of(steps, "Run dbt transformations")
    assert rag < dbt_run, "the RAG rebuild moved after `dbt run`; revisit this guard"
    assert steps[rag].get("id") == "rag_index"
    assert steps[rag].get("continue-on-error") is True, (
        "the RAG rebuild runs before `dbt run`; without continue-on-error one bad "
        "chunk skips the mart rebuild for the day"
    )
