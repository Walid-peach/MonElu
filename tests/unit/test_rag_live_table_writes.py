"""Only `index_manager` and `embedder` may write the RAG index (ADR-037, #763).

`make rag-notable` and `make rag-laws` embedded straight into the live
document_chunks, outside the staged build and its swap. These tests read the
source of every other module under rag/pipeline/ and fail when one names the
table as a write target or reaches for one of the functions that write it.
Reading the table (`SELECT ... FROM document_chunks`) stays allowed.
"""

import ast
import inspect
import re
from pathlib import Path

import pytest

from rag.pipeline import embedder, index_manager

PIPELINE = Path(index_manager.__file__).parent
WRITERS = {"index_manager.py", "embedder.py"}
BUILDERS = sorted(p for p in PIPELINE.rglob("*.py") if p.name not in WRITERS)

TABLE = r'(?:"?public"?\.)?"?document_chunks(?:_\w+)?"?(?!\w)'
BARE_TABLE = re.compile(rf"\s*{TABLE}\s*")
WRITE_SQL = re.compile(
    r"\b(?:INSERT\s+INTO|UPDATE|DELETE\s+FROM|MERGE\s+INTO|COPY|TRUNCATE(?:\s+TABLE)?"
    r"|(?:ALTER|DROP|CREATE)\s+TABLE|COMMENT\s+ON\s+TABLE)\s+"
    rf"(?:IF\s+(?:NOT\s+)?EXISTS\s+)?(?:ONLY\s+)?{TABLE}",
    re.IGNORECASE,
)
WRITER_NAMES = {"embed_and_store", "copy_unchanged", "tag_embedding_model", "LIVE_TABLE"}


def _docstrings(tree: ast.AST) -> set[int]:
    owners = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    return {
        id(node.body[0].value)
        for node in ast.walk(tree)
        if isinstance(node, owners) and node.body and isinstance(node.body[0], ast.Expr)
    }


def live_table_writes(source: str) -> list[str]:
    """Every way `source` names the index as a write target, one entry per finding.

    A bare table name counts: handing it to a writer or to `sql.Identifier` is
    how the removed wrappers hid their target from a search for INSERT.
    """
    tree = ast.parse(source)
    docstrings = _docstrings(tree)
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if id(node) in docstrings:
                continue
            if BARE_TABLE.fullmatch(node.value) or WRITE_SQL.search(node.value):
                found.append(f"line {node.lineno}: {node.value.strip()}")
        elif isinstance(node, ast.alias) and node.name.split(".")[-1] in WRITER_NAMES:
            found.append(f"line {node.lineno}: import of {node.name}")
        elif isinstance(node, ast.Attribute) and node.attr in WRITER_NAMES:
            found.append(f"line {node.lineno}: {node.attr}")
    return found


def test_the_scan_covers_the_chunk_builders():
    assert {"chunker.py", "chunk_notable_deputies.py", "chunk_law_summaries.py"} <= {
        p.name for p in BUILDERS
    }
    assert all((PIPELINE / name).is_file() for name in WRITERS)


@pytest.mark.parametrize("path", BUILDERS, ids=lambda p: p.name)
def test_chunk_builders_do_not_write_the_index(path):
    assert live_table_writes(path.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize(
    "source",
    [
        'def build(n=20, table: str = "document_chunks"): ...',
        'sql.Identifier("document_chunks")',
        'cur.execute("INSERT INTO document_chunks (content) VALUES (%s)")',
        'cur.execute("insert into\\n public.document_chunks values (1)")',
        'cur.execute(f"INSERT INTO document_chunks ({columns}) VALUES %s")',
        'cur.execute("UPDATE document_chunks SET content = %s")',
        'cur.execute("DELETE FROM document_chunks")',
        'cur.execute("TRUNCATE document_chunks RESTART IDENTITY")',
        'cur.execute("DROP TABLE IF EXISTS document_chunks")',
        'cur.execute("INSERT INTO document_chunks_staging VALUES (1)")',
        "from rag.pipeline.embedder import embed_and_store",
        "from rag.pipeline.embedder import embed_and_store as store",
        "from rag.pipeline import embedder\nembedder.embed_and_store([])",
        "from rag.pipeline.embedder import LIVE_TABLE",
    ],
)
def test_the_scan_catches_a_write(source):
    assert live_table_writes(source)


@pytest.mark.parametrize(
    "source",
    [
        'cur.execute("SELECT content FROM document_chunks")',
        '"""Builds the chunks; never INSERT INTO document_chunks."""',
        'def f():\n    """document_chunks"""',
        'cur.execute("SELECT * FROM votes")',
    ],
)
def test_the_scan_allows_reads_and_docstrings(source):
    assert live_table_writes(source) == []


def test_embed_and_store_has_no_default_table():
    """A caller that names no table must fail rather than write the live index."""
    assert inspect.signature(embedder.embed_and_store).parameters["table"].default is (
        inspect.Parameter.empty
    )
