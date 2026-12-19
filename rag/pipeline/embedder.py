"""
rag/pipeline/embedder.py

Embeds text chunks via OpenAI text-embedding-3-small and stores them in a
chunk table (pgvector on Supabase / local Postgres).

A chunk whose content is already in the live index, embedded by the same
model, gets that vector copied inside the database instead of a new embedding
call and upload (ADR-037's "build incrementally into the staging table"). The
model is recorded on the table itself (`COMMENT ON TABLE`), and the comment
moves with the table when the staging table is renamed into place.
"""

import hashlib
import os
import time

import numpy as np
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv
from openai import RateLimitError
from pgvector.psycopg2 import register_vector
from psycopg2 import sql

from rag.ai_ledger import MeteredOpenAI
from rag.constants import EMBEDDING_MODEL
from rag.db_utils import connect_with_retry

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
COST_PER_1M_TOKENS = 0.020
LIVE_TABLE = "document_chunks"


def content_hash(content: str) -> str:
    """The SHA-256 of a chunk's text, computed the way Postgres computes it below."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _embed_batch(client: MeteredOpenAI, texts: list[str], max_retries: int = 3):
    """Returns (embeddings, tokens_used). Retries on 429 with exponential backoff."""
    for attempt in range(max_retries):
        try:
            response = client.embeddings.create(input=texts, model=EMBEDDING_MODEL)
            embeddings = [item.embedding for item in response.data]
            tokens_used = response.usage.total_tokens
            return embeddings, tokens_used
        except RateLimitError:
            if attempt < max_retries - 1:
                wait = 2**attempt
                print(f"  Rate limit — retrying in {wait}s...")
                time.sleep(wait)
            else:
                raise


def tag_embedding_model(cur, table: str) -> None:
    """Record on `table` the model every vector in it comes from."""
    cur.execute(
        sql.SQL("COMMENT ON TABLE {} IS {}").format(
            sql.Identifier(table), sql.Literal(EMBEDDING_MODEL)
        )
    )


def _table_model(cur, table: str) -> str | None:
    cur.execute(
        "SELECT obj_description(to_regclass(%s), 'pg_class') AS model",
        (table,),
    )
    row = cur.fetchone()
    return row[0] if row else None


def copy_unchanged(cur, chunks: list[dict], table: str, source: str = LIVE_TABLE) -> set[int]:
    """Copy into `table` the vector of every chunk whose text `source` already holds.

    Only a source tagged with the current `EMBEDDING_MODEL` is read, so a model
    change re-embeds everything. Returns the positions in `chunks` that were
    stored; each keeps its own new metadata, only the text and vector are reused.
    """
    if not chunks or source == table or _table_model(cur, source) != EMBEDDING_MODEL:
        return set()
    cur.execute(
        "CREATE TEMP TABLE incoming_chunks "
        "(position INT PRIMARY KEY, content_hash TEXT NOT NULL, metadata JSONB) "
        "ON COMMIT DROP"
    )
    psycopg2.extras.execute_values(
        cur,
        "INSERT INTO incoming_chunks (position, content_hash, metadata) VALUES %s",
        [
            (position, content_hash(chunk["content"]), psycopg2.extras.Json(chunk["metadata"]))
            for position, chunk in enumerate(chunks)
        ],
        page_size=1000,
    )
    cur.execute(
        sql.SQL(
            """
            WITH source AS (
                SELECT DISTINCT ON (hash) hash, content, embedding
                FROM (
                    SELECT encode(sha256(convert_to(content, 'UTF8')), 'hex') AS hash,
                           content, embedding
                    FROM {source}
                    WHERE embedding IS NOT NULL
                ) hashed
                ORDER BY hash
            ),
            copied AS (
                INSERT INTO {table} (content, metadata, embedding)
                SELECT s.content, i.metadata, s.embedding
                FROM incoming_chunks i
                JOIN source s ON s.hash = i.content_hash
                ORDER BY i.position
                RETURNING 1
            )
            SELECT i.position
            FROM incoming_chunks i
            JOIN source s ON s.hash = i.content_hash
            """
        ).format(source=sql.Identifier(source), table=sql.Identifier(table))
    )
    return {row[0] for row in cur.fetchall()}


def embed_and_store(chunks: list[dict], batch_size: int = 100, table: str = LIVE_TABLE) -> dict:
    """Store every chunk in `table`, embedding only the text the live index lacks.

    Returns counts of the chunks `reused` from the live index and `embedded`
    anew, and the `tokens` the embedding calls used.
    """
    client = MeteredOpenAI("index", retries=0)
    insert_query = sql.SQL("INSERT INTO {} (content, metadata, embedding) VALUES %s").format(
        sql.Identifier(table)
    )

    conn = connect_with_retry(DATABASE_URL)
    try:
        register_vector(conn)
        with conn.cursor(cursor_factory=psycopg2.extensions.cursor) as cur:
            reused = copy_unchanged(cur, chunks, table)
        conn.commit()
        print(f"Reused {len(reused)} unchanged chunks from {LIVE_TABLE}.")

        pending = [chunk for position, chunk in enumerate(chunks) if position not in reused]
        total_batches = (len(pending) + batch_size - 1) // batch_size
        grand_total_tokens = 0
        for batch_idx in range(total_batches):
            batch = pending[batch_idx * batch_size : (batch_idx + 1) * batch_size]
            embeddings, tokens_used = _embed_batch(client, [c["content"] for c in batch])
            records = [
                (
                    chunk["content"],
                    psycopg2.extras.Json(chunk["metadata"]),
                    np.array(embedding, dtype=np.float32),
                )
                for chunk, embedding in zip(batch, embeddings, strict=True)
            ]
            with conn.cursor(cursor_factory=psycopg2.extensions.cursor) as cur:
                psycopg2.extras.execute_values(cur, insert_query, records, page_size=batch_size)
            conn.commit()
            grand_total_tokens += tokens_used
            cost_so_far = grand_total_tokens * COST_PER_1M_TOKENS / 1_000_000
            print(
                f"Batch {batch_idx + 1}/{total_batches} — {len(batch)} chunks embedded "
                f"(${cost_so_far:.4f})"
            )
    finally:
        conn.close()

    total_cost = grand_total_tokens * COST_PER_1M_TOKENS / 1_000_000
    print(f"\nDone. {len(chunks)} chunks stored, {len(pending)} embedded.")
    print(f"Total tokens : {grand_total_tokens:,}")
    print(f"Estimated cost : ${total_cost:.4f}")
    return {"reused": len(reused), "embedded": len(pending), "tokens": grand_total_tokens}
