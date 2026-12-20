"""A package must carry the same version specifier in every requirements file it appears in.

The API, ingestion and RAG images install different files; a floor that differs
between them means two production processes run two versions of one library.
"""

import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REQUIREMENT = re.compile(r"^([A-Za-z0-9_.\-]+(?:\[[^\]]+\])?)\s*(.*)$")


def specifiers() -> dict[str, dict[str, str]]:
    found: dict[str, dict[str, str]] = defaultdict(dict)
    for path in sorted(ROOT.glob("requirements*.txt")):
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line or line.startswith("-"):
                continue
            match = REQUIREMENT.match(line)
            assert match, f"{path.name}: cannot read requirement {line!r}"
            found[match.group(1).lower()][path.name] = match.group(2).replace(" ", "")
    return found


def test_a_package_has_one_specifier_across_files():
    drift = {name: files for name, files in specifiers().items() if len(set(files.values())) > 1}
    assert not drift, f"align these specifiers across requirements files: {drift}"


def test_the_parser_sees_the_shared_packages():
    assert len(specifiers()["groq"]) >= 2
