"""
Every client takes the API origin from configuration (ADR-054 §16, rule 37, #791).

The website reads it from `frontend/src/config/api.ts` (`NEXT_PUBLIC_API_URL`,
with one default), the iPhone app from `ios/Configs/*.xcconfig`; nothing else
in either client names an API host, so moving the API is one configuration
change. A Release build of the app also refuses an empty or Railway origin
(rule 26), which `ios/Project.swift`'s build phase enforces.
"""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

API_HOST = re.compile(r"[a-z0-9.-]*\.railway\.app|\bapi\.monelu\.[a-z]+", re.IGNORECASE)

CONFIG_FILES = {
    "frontend/src/config/api.ts",
    "ios/Configs/Debug.xcconfig",
    "ios/Configs/Release.xcconfig",
    "ios/Configs/App.xcconfig",
}

GENERATED_SUFFIXES = ("openapi.json",)


def _tracked(*roots: str) -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "--", *roots], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout
    return [line for line in out.splitlines() if line]


def test_no_api_host_outside_configuration():
    offenders = []
    for name in _tracked("frontend/src", "ios"):
        if name in CONFIG_FILES or name.endswith(GENERATED_SUFFIXES):
            continue
        path = ROOT / name
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if API_HOST.search(line):
                offenders.append(f"{name}:{number}: {line.strip()}")
    assert not offenders, "API host outside configuration:\n" + "\n".join(offenders)


def test_the_website_origin_is_one_setting():
    config = (ROOT / "frontend/src/config/api.ts").read_text(encoding="utf-8")
    assert "process.env.NEXT_PUBLIC_API_URL" in config
    assert len(API_HOST.findall(config)) == 1


def test_only_the_debug_configuration_names_railway():
    configs = ROOT / "ios/Configs"
    assert API_HOST.search((configs / "Debug.xcconfig").read_text(encoding="utf-8"))
    for name in ("App.xcconfig", "Release.xcconfig"):
        assert not API_HOST.search((configs / name).read_text(encoding="utf-8")), name


def test_release_builds_require_a_public_origin():
    release = (ROOT / "ios/Configs/Release.xcconfig").read_text(encoding="utf-8")
    assert re.search(r"^MONELU_REQUIRE_PUBLIC_ORIGIN = YES$", release, re.MULTILINE)
    project = (ROOT / "ios/Project.swift").read_text(encoding="utf-8")
    assert 'xcconfig: "Configs/Release.xcconfig"' in project
    assert "script: checkAPIOrigin" in project
