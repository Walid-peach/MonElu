"""The staged RAG build copies the vector of unchanged text from the live index (ADR-037).

`copy_unchanged` must match text exactly, keep each chunk's new metadata, and
reuse nothing from a table that does not name the current embedding model,
since a vector from another model would silently break retrieval.
"""

from __future__ import annotations

import os

import numpy as np
import psycopg2
import psycopg2.extensions
import psycopg2.extras
import pytest
from pgvector.psycopg2 import register_vector

from rag.constants import EMBEDDING_MODEL
from rag.pipeline.embedder import content_hash, copy_unchanged, tag_embedding_model

pytestmark = pytest.mark.integration

LIVE = "rag_reuse_live"
STAGING = "rag_reuse_staging"


def _vector(seed: int) -> np.ndarray:
    return np.random.default_rng(seed).standard_normal(1536).astype(np.float32)


@pytest.fixture
def cur(db_conn):
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    register_vector(conn)
    cursor = conn.cursor(cursor_factory=psycopg2.extensions.cursor)
    for table in (LIVE, STAGING):
        cursor.execute(f"DROP TABLE IF EXISTS {table}")
        cursor.execute(
            f"CREATE TABLE {table} (id BIGSERIAL PRIMARY KEY, content TEXT NOT NULL, "
            "metadata JSONB, embedding vector(1536))"
        )
    cursor.execute(
        f"INSERT INTO {LIVE} (content, metadata, embedding) VALUES (%s, %s, %s), (%s, %s, %s)",
        (
            "Vote du 01/07/2026 : adopté.",
            psycopg2.extras.Json({"chunk_type": "vote", "vote_id": "V1"}),
            _vector(1),
            "Députée Ada Martin, présence 80 %.",
            psycopg2.extras.Json({"chunk_type": "deputy"}),
            _vector(2),
        ),
    )
    yield cursor
    conn.rollback()
    conn.close()


CHUNKS = [
    {"content": "Députée Ada Martin, présence 81 %.", "metadata": {"chunk_type": "deputy"}},
    {"content": "Vote du 01/07/2026 : adopté.", "metadata": {"chunk_type": "vote", "n": 2}},
    {"content": "Vote du 01/07/2026 : adopté.", "metadata": {"chunk_type": "law_summary"}},
]


def test_unchanged_text_reuses_its_vector_with_the_new_metadata(cur):
    tag_embedding_model(cur, LIVE)
    assert copy_unchanged(cur, CHUNKS, STAGING, source=LIVE) == {1, 2}

    cur.execute(f"SELECT content, metadata, embedding FROM {STAGING} ORDER BY id")
    rows = cur.fetchall()
    assert [r[1] for r in rows] == [CHUNKS[1]["metadata"], CHUNKS[2]["metadata"]]
    assert all(r[0] == "Vote du 01/07/2026 : adopté." for r in rows)
    assert all(np.array_equal(r[2], _vector(1)) for r in rows)


def test_an_untagged_source_is_never_reused(cur):
    assert copy_unchanged(cur, CHUNKS, STAGING, source=LIVE) == set()
    cur.execute(f"SELECT COUNT(*) FROM {STAGING}")
    assert cur.fetchone()[0] == 0


def test_a_source_embedded_by_another_model_is_never_reused(cur):
    cur.execute(f"COMMENT ON TABLE {LIVE} IS 'text-embedding-ada-002'")
    assert EMBEDDING_MODEL != "text-embedding-ada-002"
    assert copy_unchanged(cur, CHUNKS, STAGING, source=LIVE) == set()


def test_a_missing_source_reuses_nothing(cur):
    assert copy_unchanged(cur, CHUNKS, STAGING, source="no_such_table") == set()


def test_python_and_postgres_hash_the_same_text_alike(cur):
    text = "Assemblée nationale : l’ensemble du projet de loi"
    cur.execute("SELECT encode(sha256(convert_to(%s, 'UTF8')), 'hex')", (text,))
    assert cur.fetchone()[0] == content_hash(text)
