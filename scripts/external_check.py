"""External checker (ADR-054 layer 10, #795).

Watches, from outside Railway and Supabase, three addresses: the API's
`/health`, the website's home page and the API's freshness address
`/health/freshness`, whose three signals are reported one by one. Exits 1 when
any check is red, and writes a Markdown table to `--report` and to the GitHub
step summary when one is set.

Only the standard library and read-only GET requests are used, so the
scheduled workflow (`.github/workflows/external_checker.yml`) needs no install
and no credential. Each address is tried `ATTEMPTS` times before it counts as
down, so one dropped request does not page anyone.

    python scripts/external_check.py --api https://monelu-production.up.railway.app \\
        --website https://example.org --report report.md
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass

ATTEMPTS = 3
RETRY_DELAY_SECONDS = 10
TIMEOUT_SECONDS = 20
USER_AGENT = "monelu-external-checker"
API_UP_STATUSES = frozenset({200, 207})
GREEN_SIGNALS = frozenset({"ok", "recess"})
SIGNALS = ("pipeline_run", "publication", "latest_vote")


@dataclass(frozen=True)
class Response:
    status: int | None
    body: bytes
    error: str | None = None


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    detail: str


Fetch = Callable[[str], Response]


def http_get(url: str) -> Response:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as reply:
            return Response(reply.status, reply.read())
    except urllib.error.HTTPError as exc:
        return Response(exc.code, exc.read())
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return Response(None, b"", str(getattr(exc, "reason", exc)))


def fetch_with_retries(
    fetch: Fetch, url: str, accept: Callable[[Response], bool], sleep=time.sleep
) -> Response:
    response = fetch(url)
    for _ in range(ATTEMPTS - 1):
        if accept(response):
            break
        sleep(RETRY_DELAY_SECONDS)
        response = fetch(url)
    return response


def _describe(response: Response) -> str:
    if response.status is not None:
        return f"HTTP {response.status}"
    return response.error or "no answer"


def check_api(fetch: Fetch, api: str, sleep=time.sleep) -> Check:
    response = fetch_with_retries(
        fetch, f"{api}/health", lambda r: r.status in API_UP_STATUSES, sleep
    )
    return Check("API availability", response.status in API_UP_STATUSES, _describe(response))


def check_website(fetch: Fetch, website: str, sleep=time.sleep) -> Check:
    response = fetch_with_retries(fetch, website, lambda r: r.status == 200, sleep)
    return Check("Website availability", response.status == 200, _describe(response))


def _signals(response: Response) -> dict | None:
    try:
        signals = json.loads(response.body).get("signals")
    except (ValueError, AttributeError):
        return None
    return signals if isinstance(signals, dict) else None


def check_freshness(fetch: Fetch, api: str, sleep=time.sleep) -> list[Check]:
    response = fetch_with_retries(
        fetch, f"{api}/health/freshness", lambda r: _signals(r) is not None, sleep
    )
    signals = _signals(response)
    if signals is None:
        reason = f"freshness address unreadable ({_describe(response)})"
        return [Check(f"Freshness: {name}", False, reason) for name in SIGNALS]
    checks = []
    for name in SIGNALS:
        signal = signals.get(name) or {}
        status = signal.get("status", "absent")
        detail = (
            f"{status}: {signal.get('source', '?')} at {signal.get('at')}, "
            f"needs {signal.get('threshold', '?')}"
        )
        checks.append(Check(f"Freshness: {name}", status in GREEN_SIGNALS, detail))
    return checks


def run_checks(fetch: Fetch, api: str, website: str, sleep=time.sleep) -> list[Check]:
    api = api.rstrip("/")
    checks = [check_api(fetch, api, sleep)]
    if website:
        checks.append(check_website(fetch, website, sleep))
    else:
        checks.append(Check("Website availability", False, "no website address configured"))
    checks.extend(check_freshness(fetch, api, sleep))
    return checks


def render(checks: list[Check]) -> str:
    red = [c for c in checks if not c.ok]
    head = "## External checker: all green" if not red else f"## External checker: {len(red)} red"
    lines = [head, "", "| Check | State | Detail |", "|---|---|---|"]
    for check in checks:
        state = "green" if check.ok else "**red**"
        lines.append(f"| {check.name} | {state} | {check.detail.replace('|', '/')} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None, fetch: Fetch = http_get, sleep=time.sleep) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--api", required=True, help="API base address, without a trailing slash")
    parser.add_argument("--website", default="", help="website home page address")
    parser.add_argument("--report", help="write the Markdown report to this file")
    args = parser.parse_args(argv)

    checks = run_checks(fetch, args.api, args.website, sleep)
    report = render(checks)
    print(report)
    for path in (args.report, os.environ.get("GITHUB_STEP_SUMMARY")):
        if path:
            with open(path, "a", encoding="utf-8") as out:
                out.write(report)
    return 0 if all(c.ok for c in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
