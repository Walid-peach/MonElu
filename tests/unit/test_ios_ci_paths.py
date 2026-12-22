"""
Guards the split between the web checks and the iOS checks (ADR-041 §3, #449).

`ci.yml` skips PRs confined to `ios/`, and `ios.yml` runs only on PRs that can
affect the app. A filter that drifts fails silently in one of two ways: web
jobs burn minutes on every Swift change, or - worse - a change to the OpenAPI
snapshot the app's client is generated from stops building the app. Both
filters are pinned here, alongside the deploy filters in
test_ios_deploy_isolation.py.
"""

import fnmatch
import pathlib

import pytest

yaml = pytest.importorskip("yaml")

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"

IOS_PATHS = ["ios/**", "data/reference/**", ".github/workflows/ios.yml"]


def _triggers(name: str) -> dict:
    workflow = yaml.safe_load((WORKFLOWS / name).read_text())
    # PyYAML reads the bare `on:` key as the boolean True (YAML 1.1).
    return workflow.get("on", workflow.get(True))


SNAPSHOT = "ios/Packages/MonEluAPI/Sources/MonEluAPI/openapi.json"


def _matches(path: str, patterns: list[str]) -> bool:
    """GitHub's `paths` semantics: patterns apply in order, a `!` pattern
    excludes, and the last pattern that matches decides. fnmatch's `*` spans
    directories like GitHub's `**`, which is close enough for these prefixes."""
    included = False
    for pattern in patterns:
        if pattern.startswith("!"):
            if fnmatch.fnmatch(path, pattern[1:]):
                included = False
        elif fnmatch.fnmatch(path, pattern):
            included = True
    return included


def test_ci_skips_prs_confined_to_ios_except_the_openapi_snapshot():
    pull_request = _triggers("ci.yml")["pull_request"]
    assert pull_request["branches"] == ["master"]
    assert pull_request["paths"] == ["**", "!ios/**", SNAPSHOT]
    assert "paths-ignore" not in pull_request, (
        "`paths` and `paths-ignore` cannot be combined on one event"
    )


def test_ios_workflow_runs_on_prs_that_can_affect_the_app():
    triggers = _triggers("ios.yml")
    assert triggers["pull_request"]["branches"] == ["master"]
    assert triggers["pull_request"]["paths"] == IOS_PATHS
    assert triggers["push"]["paths"] == IOS_PATHS
    assert "workflow_dispatch" in triggers


def test_the_snapshot_drift_test_stands_in_for_api_paths():
    """ADR-055: ios.yml leaves `api/**` out because ci.yml fails any API PR
    whose spec drifts from the snapshot, forcing a change under ios/. If that
    test leaves ci.yml's run, `api/**` has to come back into ios.yml."""
    drift = (ROOT / "tests" / "unit" / "test_openapi_snapshot.py").read_text()
    assert "def test_committed_snapshot_matches_the_app" in drift
    assert 'main(["--check"])' in drift
    jobs = yaml.safe_load((WORKFLOWS / "ci.yml").read_text())["jobs"]
    runs = [step.get("run", "") for job in jobs.values() for step in job.get("steps", [])]
    assert any(run.startswith("pytest tests/ ") and "not integration" in run for run in runs)


@pytest.mark.parametrize(
    ("changed", "runs_ci", "runs_ios"),
    [
        (["ios/MonElu/Sources/RootTabView.swift"], False, True),
        (["frontend/src/app/page.tsx"], True, False),
        (["api/routers/votes.py"], True, False),
        (["api/routers/votes.py", SNAPSHOT], True, True),
        (["data/reference/groups.json"], True, True),
        (["ios/Project.swift", "frontend/src/lib/api.ts"], True, True),
        # The snapshot's drift test lives in ci.yml, so a hand edit runs it.
        ([SNAPSHOT], True, True),
    ],
)
def test_a_pr_runs_the_right_workflows(changed, runs_ci, runs_ios):
    ci_paths = _triggers("ci.yml")["pull_request"]["paths"]
    ios_paths = _triggers("ios.yml")["pull_request"]["paths"]
    # A workflow runs when any changed file is in scope.
    assert any(_matches(path, ci_paths) for path in changed) is runs_ci
    assert any(_matches(path, ios_paths) for path in changed) is runs_ios


def test_ios_workflow_pins_the_snapshot_toolchain():
    """Reference images render identically only on the Xcode, device and
    runtime they were recorded with (ios/CLAUDE.md, Design)."""
    workflow = yaml.safe_load((WORKFLOWS / "ios.yml").read_text())
    assert workflow["env"]["XCODE_APP"] == "/Applications/Xcode_27.0.app"
    assert workflow["env"]["SIMULATOR_DEVICE"] == "iPhone 18 Pro"
    assert workflow["env"]["SIMULATOR_RUNTIME"].endswith("iOS-27-0")


def _jobs() -> dict:
    return yaml.safe_load((WORKFLOWS / "ios.yml").read_text())["jobs"]


def test_tests_and_smoke_run_as_parallel_jobs():
    """#469: the smoke flows do not wait for the unit and snapshot tests."""
    jobs = _jobs()
    assert set(jobs) == {"client", "test", "smoke"}
    assert any(step.get("run", "").startswith("make ios-test") for step in jobs["test"]["steps"])
    assert "needs" not in jobs["smoke"]


def test_test_shards_cover_the_app_and_every_package_once():
    """The tests run in parallel shards (#469); a package added under
    ios/Packages/ must land in one, or its tests would silently never run."""
    test = _jobs()["test"]
    assert test["strategy"]["fail-fast"] is False
    shards = test["strategy"]["matrix"]["include"]
    targets = [target for shard in shards for target in shard["targets"].split()]
    packages = {p.parent.name for p in (ROOT / "ios" / "Packages").glob("*/Package.swift")}
    assert sorted(targets) == sorted({"app"} | packages)
    runs = [step.get("run", "") for step in test["steps"]]
    assert 'make ios-test PKG="${{ matrix.targets }}"' in runs


def test_no_job_restores_a_build_cache():
    """ADR-055, #756: on the xcode-27 image a 2 GB build cache took 5 to 45
    minutes to restore, more than the build it saved, and its key never
    changed, so it was never refreshed. Every job builds from scratch."""
    for job in _jobs().values():
        for step in job["steps"]:
            assert not step.get("uses", "").startswith("actions/cache"), step


def test_jobs_keep_their_timeouts():
    """A hung Simulator fails its job before it holds a macOS runner for
    long; the Linux client check is a few minutes. The long step times out
    first, so the job ends normally and its log and xcresult are uploaded;
    a job cut off at its own timeout keeps neither (run 50691497118)."""
    jobs = _jobs()
    assert jobs["test"]["timeout-minutes"] == 45
    assert jobs["smoke"]["timeout-minutes"] == 45
    assert jobs["client"]["timeout-minutes"] == 15
    for job, step in (("test", "Build and test"), ("smoke", "Smoke flows")):
        long_step = next(s for s in jobs[job]["steps"] if s.get("name") == step)
        assert long_step["timeout-minutes"] < jobs[job]["timeout-minutes"], (
            "a step that times out before its job still uploads its log and artifacts"
        )
        names = [s.get("name") for s in jobs[job]["steps"]]
        shutdown = jobs[job]["steps"][names.index("Shut down the Simulator")]
        assert shutdown["if"] == "always()"
        assert names.index(step) + 1 == names.index("Shut down the Simulator")


def test_only_the_xcode_jobs_are_advisory_and_only_on_prs():
    """ADR-055 decision 8: while actions/runner-images#15553 keeps a booted
    Simulator overloading the runner, a failed Xcode job does not fail a PR's
    run (one cut off at its job timeout still cancels it). The Linux
    client check always gates, and a push to master or a manual run fails on
    any job."""
    jobs = _jobs()
    for job in ("test", "smoke"):
        assert jobs[job]["continue-on-error"] == "${{ github.event_name == 'pull_request' }}"
    assert "continue-on-error" not in jobs["client"]


def test_the_committed_client_is_checked_on_linux():
    """ADR-055: the app compiles the committed client in Generated/ instead of
    running the generator's build plugin, whose toolchain was most of every
    cold build. A Linux job regenerates it and fails when it is stale."""
    client = _jobs()["client"]
    assert client["runs-on"] == "ubuntu-latest"
    assert "ios/scripts/generate-api.sh --check" in [s.get("run", "") for s in client["steps"]]
    manifest = (ROOT / "ios" / "Packages" / "MonEluAPI" / "Package.swift").read_text()
    assert "swift-openapi-generator" not in manifest
    assert ".plugin(" not in manifest
    tool = (ROOT / "ios" / "Tools" / "OpenAPIGenerator" / "Package.swift").read_text()
    assert 'swift-openapi-generator", exact: "1.13.1"' in tool


def test_nothing_boots_the_simulator_before_the_build():
    """ADR-055: on the xcode-27 image of 2026-12-16 a booted iOS Simulator
    keeps the runner overloaded and Swift compiles about ten times slower
    (actions/runner-images#15553). The workflow only creates the Simulator,
    and ios.sh builds every target before it boots it."""
    for job in ("test", "smoke"):
        runs = "\n".join(step.get("run", "") for step in _jobs()[job]["steps"])
        assert "simctl create" in runs
        assert "simctl boot" not in runs and "bootstatus" not in runs
    script = (ROOT / "ios" / "scripts" / "ios.sh").read_text()
    test_all = script[script.index("test_all() {") :]
    test_all = test_all[: test_all.index("\n}\n")]
    assert test_all.index("build-for-testing") < test_all.index('ensure_booted "$id"')
    assert test_all.index('ensure_booted "$id"') < test_all.index("test-without-building")
    install = script[script.index("install_app() {") :]
    assert install.index("build >&2") < install.index("ensure_booted")
    booted = script[script.index("ensure_booted() {") :]
    booted = booted[: booted.index("\n}\n")]
    assert booted.index("bootstatus") < booted.index('launchctl disable "system/$service"')


def test_smoke_is_light_only_on_pull_requests():
    """The snapshot tests cover dark mode on every PR; both appearances run
    after a merge to master."""
    appearances = _jobs()["smoke"]["env"]["IOS_APPEARANCES"]
    assert appearances == "${{ github.event_name == 'pull_request' && 'light' || 'light dark' }}"


def test_smoke_runs_the_flows_and_keeps_their_screenshots():
    """The smoke flows are ADR-041 §8's evidence for a reviewer who does not
    read Swift, so their screenshots are uploaded on every run (#450)."""
    steps = _jobs()["smoke"]["steps"]
    assert "make ios-smoke" in [step.get("run", "") for step in steps]
    upload = next(step for step in steps if step.get("name") == "Upload smoke screenshots")
    assert upload["if"] == "always()"
    assert upload["with"]["path"] == "ios/build/screenshots"
