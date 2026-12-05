"""The agent instructions have one copy, stay short, and name only things that exist.

Every rule a check can enforce lives in that check, so `AGENTS.md` keeps only the
judgment no test can make. It once grew to 99 KB in `CLAUDE.md` with a stale 21 KB
fork in `AGENTS.md` and two drifting copies of every skill; these tests stop that.
"""

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / ".claude" / "skills"
AGENTS_MD_BUDGET_BYTES = 1024
NOT_PATHS = {"Walid-peach/MonElu", "codex/"}

SLASH_ONLY = {
    "delete-comment",
    "diagnose",
    "ios-device",
    "phase-report",
    "plan-epic",
    "po-agent",
    "solve-issue",
    "top-issues",
}


def agent_docs() -> list[Path]:
    docs = [ROOT / "AGENTS.md", *sorted((ROOT / ".claude" / "agents").glob("*.md"))]
    return docs + sorted(SKILLS.glob("*/**/*.md"))


def frontmatter(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{path} has no frontmatter"
    return text.split("---", 2)[1]


def ignored(path: str) -> bool:
    return subprocess.run(["git", "check-ignore", "-q", path], cwd=ROOT).returncode == 0


def test_claude_md_only_imports_agents_md():
    assert (ROOT / "CLAUDE.md").read_text(encoding="utf-8") == "@AGENTS.md\n", (
        "Write repository instructions in AGENTS.md; CLAUDE.md only imports it"
    )


def test_agents_md_stays_within_budget():
    size = len((ROOT / "AGENTS.md").read_bytes())
    assert size <= AGENTS_MD_BUDGET_BYTES, (
        f"AGENTS.md is {size} bytes, over {AGENTS_MD_BUDGET_BYTES}. A rule a check can "
        "enforce belongs in that check (a test, a lint, a type); keep only judgment here."
    )


def test_codex_skills_are_the_claude_skills():
    link = ROOT / ".agents" / "skills"
    assert link.is_symlink() and link.resolve() == SKILLS.resolve(), (
        ".agents/skills must stay a link to .claude/skills so there is one copy of each skill"
    )


@pytest.mark.parametrize("doc", agent_docs(), ids=lambda p: str(p.relative_to(ROOT)))
def test_named_paths_exist(doc: Path):
    text = doc.read_text(encoding="utf-8")
    named = set(re.findall(r"`([A-Za-z0-9_.\-]+/[A-Za-z0-9_.\-/]*)`", text))
    missing = sorted(
        path
        for path in named - NOT_PATHS
        if not (ROOT / path).exists() and not (doc.parent / path).exists() and not ignored(path)
    )
    assert not missing, f"{doc.relative_to(ROOT)} names paths that do not exist: {missing}"


def test_skill_names_match_their_folders():
    for skill in sorted(SKILLS.glob("*/SKILL.md")):
        meta = frontmatter(skill)
        assert re.search(rf"^name: {re.escape(skill.parent.name)}$", meta, re.M), skill
        described = re.search(r"^description:\s*(?:[>|]-?\s*\n\s+)?(\S.{39,})$", meta, re.M)
        assert described, f"{skill} needs a description"


def test_slash_only_skills_stay_out_of_the_model_context():
    flagged = {
        skill.parent.name
        for skill in SKILLS.glob("*/SKILL.md")
        if re.search(r"^disable-model-invocation: true$", frontmatter(skill), re.M)
    }
    assert flagged == SLASH_ONLY, (
        "A skill the user starts by typing /name carries disable-model-invocation: true, "
        "so its description does not sit in every session's context"
    )


def test_skills_named_in_agents_md_exist():
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    named = set(re.findall(r"`/([a-z][a-z0-9-]+)`", text))
    missing = sorted(name for name in named if not (SKILLS / name / "SKILL.md").exists())
    assert not missing, f"AGENTS.md names skills that do not exist: {missing}"
