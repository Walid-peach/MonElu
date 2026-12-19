"""No path calls a model without the AI ledger (ADR-054 §8, rule 39, #802).

`rag/ai_ledger.py` is the only module that may build a Groq or OpenAI client, so
every model call goes through a metered client that reserves before it sends.
This scans every Python file the API, the RAG chain and the scripts ship, and
fails on any other construction of a provider client or a model framework that
would hold its own.

`api/groq_health.py` builds a Groq client for `/health`'s catalog probe, which
lists models and runs none; it is the one other place allowed, and it may not
touch an inference endpoint.
"""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCANNED = ("api", "rag", "scripts")
LEDGER = Path("rag/ai_ledger.py")
CATALOG_PROBE = Path("api/groq_health.py")

CLIENT_CLASSES = {
    "groq": {"Groq", "AsyncGroq"},
    "openai": {"OpenAI", "AsyncOpenAI", "AzureOpenAI", "AsyncAzureOpenAI"},
}
FRAMEWORKS = ("langchain_groq", "langchain_openai", "litellm", "instructor")
INFERENCE_ATTRIBUTES = {"completions", "embeddings", "responses", "audio", "images"}


def _python_files() -> list[Path]:
    return sorted(
        path.relative_to(ROOT)
        for area in SCANNED
        for path in (ROOT / area).rglob("*.py")
        if "__pycache__" not in path.parts
    )


def client_constructions(tree: ast.AST) -> list[str]:
    """Every way a module could get a provider client: imports and attribute reads."""
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            root = node.module.split(".")[0]
            if root in FRAMEWORKS:
                found.append(f"import from {node.module}")
            for alias in node.names:
                if alias.name in CLIENT_CLASSES.get(root, ()):
                    found.append(f"from {node.module} import {alias.name}")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in FRAMEWORKS:
                    found.append(f"import {alias.name}")
        elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            if node.attr in CLIENT_CLASSES.get(node.value.id, ()):
                found.append(f"{node.value.id}.{node.attr}")
    return found


def inference_reads(tree: ast.AST) -> list[str]:
    return [
        node.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute) and node.attr in INFERENCE_ATTRIBUTES
    ]


def test_only_the_ledger_builds_a_model_client():
    offenders = {}
    for path in _python_files():
        if path in (LEDGER, CATALOG_PROBE):
            continue
        found = client_constructions(ast.parse((ROOT / path).read_text(), str(path)))
        if found:
            offenders[str(path)] = found
    assert offenders == {}, (
        "Build model clients with rag.ai_ledger.MeteredGroq or MeteredOpenAI, "
        f"so every call reserves in the AI ledger first (rule 39): {offenders}"
    )


def test_the_catalog_probe_runs_no_model():
    tree = ast.parse((ROOT / CATALOG_PROBE).read_text())
    assert inference_reads(tree) == []


def test_the_ledger_itself_builds_clients():
    found = client_constructions(ast.parse((ROOT / LEDGER).read_text()))
    assert "from groq import Groq" in found and "from openai import OpenAI" in found


def test_the_scan_catches_every_shape_of_construction():
    sources = [
        "from groq import Groq",
        "from openai import AsyncOpenAI",
        "import openai\nopenai.OpenAI()",
        "import groq\nclient = groq.Groq()",
        "from langchain_groq import ChatGroq",
        "import litellm",
    ]
    for source in sources:
        assert client_constructions(ast.parse(source)), source


def test_exception_classes_stay_importable():
    assert client_constructions(ast.parse("import groq\nexcept_ = groq.APITimeoutError")) == []
    assert client_constructions(ast.parse("from openai import RateLimitError")) == []
