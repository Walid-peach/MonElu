"""The LLM contract job reaches Groq through the AI spend ledger (#802), which
refuses every call without its database, so the job brings a throwaway one."""

import pathlib

import pytest

yaml = pytest.importorskip("yaml")

WORKFLOW = pathlib.Path(__file__).resolve().parents[2] / ".github/workflows/llm_contract.yml"


def _workflow() -> dict:
    return yaml.safe_load(WORKFLOW.read_text())


def test_the_job_migrates_a_throwaway_database_before_calling_the_model():
    job = _workflow()["jobs"]["contract"]
    assert "postgres" in job["services"]
    assert "@localhost:" in job["env"]["DATABASE_URL"]
    assert "secrets.DATABASE_URL" not in WORKFLOW.read_text()
    runs = [step.get("run", "") for step in job["steps"]]
    live = next(i for i, run in enumerate(runs) if run.startswith("pytest tests/live"))
    assert runs.index("python scripts/migrate.py") < live


def test_a_ledger_change_reruns_the_contract():
    workflow = _workflow()
    triggers = workflow.get("on", workflow.get(True))
    assert "rag/ai_ledger.py" in triggers["push"]["paths"]
