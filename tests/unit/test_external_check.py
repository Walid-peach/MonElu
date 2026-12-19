"""The external checker turns each breach red on its own (ADR-054 layer 10, #795)."""

from __future__ import annotations

import json
import pathlib

import pytest

from scripts import external_check
from scripts.external_check import Response, main, run_checks

yaml = pytest.importorskip("yaml")

API = "https://api.example.test"
SITE = "https://www.example.test"


def _freshness(**statuses) -> bytes:
    signals = {
        name: {"status": statuses.get(name, "ok"), "source": "s", "at": "t", "threshold": "x"}
        for name in external_check.SIGNALS
    }
    overall = "ok" if all(s["status"] in ("ok", "recess") for s in signals.values()) else "stale"
    return json.dumps({"status": overall, "signals": signals}).encode()


def _fetcher(pages: dict[str, Response]):
    calls: list[str] = []

    def fetch(url: str) -> Response:
        calls.append(url)
        return pages.get(url, Response(None, b"", "connection refused"))

    fetch.calls = calls
    return fetch


def _healthy(**overrides) -> dict[str, Response]:
    pages = {
        f"{API}/health": Response(200, b"{}"),
        SITE: Response(200, b"<html>"),
        f"{API}/health/freshness": Response(200, _freshness()),
    }
    pages.update(overrides)
    return pages


def _red(checks) -> set[str]:
    return {c.name for c in checks if not c.ok}


def _no_sleep(_seconds):
    return None


def test_all_green():
    assert _red(run_checks(_fetcher(_healthy()), API, SITE, _no_sleep)) == set()


def test_a_degraded_api_is_still_up():
    pages = _healthy(**{f"{API}/health": Response(207, b"{}")})
    assert _red(run_checks(_fetcher(pages), API, SITE, _no_sleep)) == set()


def test_a_stopped_api_turns_availability_and_every_signal_red():
    fetch = _fetcher({SITE: Response(200, b"")})
    red = _red(run_checks(fetch, API, SITE, _no_sleep))
    assert red == {
        "API availability",
        "Freshness: pipeline_run",
        "Freshness: publication",
        "Freshness: latest_vote",
    }
    assert fetch.calls.count(f"{API}/health") == external_check.ATTEMPTS


def test_a_down_website_is_red_on_its_own():
    pages = _healthy(**{SITE: Response(502, b"")})
    assert _red(run_checks(_fetcher(pages), API, SITE, _no_sleep)) == {"Website availability"}


def test_a_missing_website_address_is_red():
    assert _red(run_checks(_fetcher(_healthy()), API, "", _no_sleep)) == {"Website availability"}


@pytest.mark.parametrize("signal", external_check.SIGNALS)
def test_each_stale_signal_is_red_on_its_own(signal):
    pages = _healthy(**{f"{API}/health/freshness": Response(503, _freshness(**{signal: "stale"}))})
    assert _red(run_checks(_fetcher(pages), API, SITE, _no_sleep)) == {f"Freshness: {signal}"}


def test_a_recess_vote_signal_is_green():
    body = _freshness(latest_vote="recess")
    pages = _healthy(**{f"{API}/health/freshness": Response(200, body)})
    assert _red(run_checks(_fetcher(pages), API, SITE, _no_sleep)) == set()


def test_one_dropped_request_is_retried_before_it_counts():
    answers = iter([Response(None, b"", "reset"), Response(200, b"{}")])
    pages = _healthy()

    def fetch(url: str) -> Response:
        return next(answers) if url == f"{API}/health" else pages[url]

    assert _red(run_checks(fetch, API, SITE, _no_sleep)) == set()


def test_main_exits_1_and_writes_the_report(tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    report = tmp_path / "report.md"
    pages = _healthy(**{f"{API}/health/freshness": Response(503, _freshness(publication="stale"))})
    code = main(
        ["--api", API, "--website", SITE, "--report", str(report)], _fetcher(pages), _no_sleep
    )
    assert code == 1
    text = report.read_text()
    assert "1 red" in text
    assert "| Freshness: publication | **red** |" in text


def test_main_exits_0_when_green(tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    assert main(["--api", API + "/", "--website", SITE], _fetcher(_healthy()), _no_sleep) == 0


def test_the_workflow_only_reads_public_addresses():
    root = pathlib.Path(__file__).resolve().parents[2]
    workflow = (root / ".github" / "workflows" / "external_checker.yml").read_text()
    parsed = yaml.safe_load(workflow)
    assert parsed["permissions"] == {"contents": "read", "actions": "read"}
    assert "DATABASE_URL" not in workflow
    assert "-X" not in workflow and "POST" not in workflow
