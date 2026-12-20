"""The embedding-model tag written on the staging table survives the swap (ADR-037).

`copy_unchanged` reuses vectors only from a live index tagged with the current
`EMBEDDING_MODEL`. The tag is written by `_create_staging_table` and must still
be on `document_chunks` after `_swap_in_staging_table` renames the staging
table into place, or every build would re-embed the whole corpus.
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
from rag.pipeline import index_manager
from rag.pipeline.embedder import copy_unchanged

pytestmark = pytest.mark.integration

CHUNKS = [
    {"content": "Vote du 01/07/2026 : adopté.", "metadata": {"chunk_type": "vote"}},
    {"content": "Députée Ada Martin, présence 80 %.", "metadata": {"chunk_type": "deputy"}},
]


def _vector(seed: int) -> np.ndarray:
    return np.random.default_rng(seed).standard_normal(1536).astype(np.float32)


@pytest.fixture
def conn(db_conn):
    connection = psycopg2.connect(os.environ["DATABASE_URL"])
    register_vector(connection)
    yield connection
    connection.rollback()
    index_manager._drop_staging_table()
    with connection.cursor() as cur:
        cur.execute("TRUNCATE document_chunks RESTART IDENTITY")
    connection.commit()
    connection.close()


def _model_tag(cur, table: str) -> str | None:
    cur.execute("SELECT obj_description(to_regclass(%s), 'pg_class')", (table,))
    return cur.fetchone()[0]


def test_a_built_index_keeps_its_model_tag_and_is_reused_in_full(conn):
    index_manager._create_staging_table()
    with conn.cursor(cursor_factory=psycopg2.extensions.cursor) as cur:
        assert _model_tag(cur, index_manager._STAGING_TABLE) == EMBEDDING_MODEL
        psycopg2.extras.execute_values(
            cur,
            f"INSERT INTO {index_manager._STAGING_TABLE} (content, metadata, embedding) VALUES %s",
            [
                (c["content"], psycopg2.extras.Json(c["metadata"]), _vector(i))
                for i, c in enumerate(CHUNKS)
            ],
        )
    conn.commit()

    index_manager._swap_in_staging_table()

    with conn.cursor(cursor_factory=psycopg2.extensions.cursor) as cur:
        assert _model_tag(cur, "document_chunks") == EMBEDDING_MODEL
    conn.commit()

    index_manager._create_staging_table()
    with conn.cursor(cursor_factory=psycopg2.extensions.cursor) as cur:
        assert copy_unchanged(cur, CHUNKS, index_manager._STAGING_TABLE) == {0, 1}
        cur.execute(
            f"SELECT content, embedding FROM {index_manager._STAGING_TABLE} ORDER BY content"
        )
        rows = cur.fetchall()
    assert [r[0] for r in rows] == sorted(c["content"] for c in CHUNKS)
    expected = {c["content"]: _vector(i) for i, c in enumerate(CHUNKS)}
    assert all(np.array_equal(r[1], expected[r[0]]) for r in rows)
