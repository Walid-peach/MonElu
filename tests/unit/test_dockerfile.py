"""
Pins the API image (ADR-052): Railway builds `Dockerfile`, and three things
have to stay true for a deploy to start and for small changes to rebuild fast.

Railway runs a Dockerfile service's `startCommand` in exec form, without a
shell, so the command must be wrapped in `/bin/sh -c` or `$PORT` and `&&` reach
uvicorn literally. The wrapped command and the image's `CMD` must be the same
command, so `docker run` locally starts what production starts.

`.dockerignore` is an allowlist: the build context holds only what the image
copies, so a change to `frontend/`, `tests/` or a doc never invalidates a
layer. Every `COPY` source must be allowed by it, or the build fails.

The dependency layer must come before any source `COPY`, so a source change
reuses the installed packages.
"""

import json
import pathlib
import re
import shlex

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOCKERFILE = (ROOT / "Dockerfile").read_text()
RAILWAY = json.loads((ROOT / "railway.json").read_text())


def _instructions():
    return [line.strip() for line in DOCKERFILE.splitlines() if line.strip()]


def _copy_sources():
    sources = []
    for line in _instructions():
        if line.startswith("COPY "):
            parts = line.split()[1:]
            sources.extend(p for p in parts[:-1] if not p.startswith("--"))
    return sources


def _cmd():
    line = next(line for line in _instructions() if line.startswith("CMD "))
    return json.loads(line[len("CMD ") :])


def test_railway_builds_the_dockerfile():
    assert RAILWAY["build"]["builder"] == "DOCKERFILE"
    assert RAILWAY["build"]["dockerfilePath"] == "Dockerfile"


def test_start_command_runs_through_a_shell_and_matches_cmd():
    start = shlex.split(RAILWAY["deploy"]["startCommand"])
    assert start[:2] == ["/bin/sh", "-c"]
    assert start == _cmd()
    script = start[2]
    assert script.startswith("python scripts/migrate.py && exec uvicorn api.main:app ")
    assert "--port $PORT" in script


def test_uvicorn_trusts_no_forwarded_header():
    """The client address comes from api/client_address.py only (#776, ADR-054 §2)."""
    script = _cmd()[2]
    assert "--no-proxy-headers" in script
    assert "--forwarded-allow-ips" not in script
    assert "--proxy-headers" not in script.replace("--no-proxy-headers", "")


def test_base_image_is_pinned_by_digest():
    base = next(line for line in _instructions() if line.startswith("FROM "))
    assert re.fullmatch(r"FROM python:3\.11\.\d+-slim-\w+@sha256:[0-9a-f]{64}", base)


def test_dependencies_install_before_any_source_copy():
    lines = _instructions()
    install = next(i for i, line in enumerate(lines) if "pip install" in line)
    copies = [i for i, line in enumerate(lines) if line.startswith("COPY ")]
    assert lines[copies[0]] == "COPY requirements.txt ./"
    assert all(i > install for i in copies[1:])


def test_every_copy_source_is_in_the_build_context():
    allowed = [
        line[1:].rstrip("/")
        for line in (ROOT / ".dockerignore").read_text().splitlines()
        if line.startswith("!")
    ]
    assert (ROOT / ".dockerignore").read_text().splitlines()[0] == "*"
    for source in _copy_sources():
        path = source.rstrip("/")
        assert (ROOT / path).exists(), path
        assert any(path == a or path.startswith(a + "/") for a in allowed), path


def test_runtime_data_files_are_copied():
    copied = [s.rstrip("/") for s in _copy_sources()]
    for needed in ("api", "rag", "scripts/migrate.py", "data/migrations", "data/geo"):
        assert needed in copied, needed
