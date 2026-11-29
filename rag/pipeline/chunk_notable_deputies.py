"""
Generates detailed chunks for the top 100 deputies by vote count.
Run standalone, it only adds the deputies document_chunks lacks.
Run standalone: python -m rag.pipeline.chunk_notable_deputies
"""

import os

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv
from psycopg2 import sql

from rag.pipeline.chunker import deputy_identity
from rag.pipeline.embedder import embed_and_store

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# Deputies guaranteed to be indexed regardless of vote-count rank.
# Needed for high-profile figures whose vote counts in the production
# date window (2025-07-01 onward) don't place them in the automatic top-N.
ALWAYS_INCLUDE: dict[str, str] = {
    "PA722190": "Gabriel Attal",
    "PA720614": "Marine Le Pen",
}


def get_top_deputies(n: int = 100) -> list[dict]:
    """Get top N deputies by vote count."""
    with psycopg2.connect(DATABASE_URL) as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT
                    d.deputy_id,
                    d.full_name,
                    d.party,
                    d.department,
                    d.mandate_end,
                    COUNT(vp.vote_id) as total_votes,
                    COUNT(vp.vote_id) FILTER (
                        WHERE vp.position = 'pour'
                    ) as pour,
                    COUNT(vp.vote_id) FILTER (
                        WHERE vp.position = 'contre'
                    ) as contre,
                    COUNT(vp.vote_id) FILTER (
                        WHERE vp.position = 'abstention'
                    ) as abstention,
                    -- canonical presence: all recorded positions (incl.
                    -- nonVotant) over votes during the mandate window —
                    -- see docs/decisions.md
                    ROUND(LEAST(
                        COUNT(vp.vote_id)::numeric / NULLIF((
                            SELECT COUNT(*) FROM votes v
                            WHERE (d.mandate_start IS NULL OR v.voted_at >= d.mandate_start)
                              AND v.voted_at <= COALESCE(d.mandate_end, 'infinity')
                        ), 0),
                        1
                    ) * 100, 1) as presence_pct
                FROM deputies d
                JOIN vote_positions vp ON d.deputy_id = vp.deputy_id
                WHERE d.party IS NOT NULL
                GROUP BY d.deputy_id
                ORDER BY total_votes DESC
                LIMIT %s
            """,
                (n,),
            )
            return [dict(r) for r in cur.fetchall()]


def get_key_votes(cur, deputy_id: str) -> list[dict]:
    """Get up to 20 most recent votes + any PLFSS/PLF/censure votes."""
    cur.execute(
        """
        (
          SELECT v.vote_title, v.voted_at, v.result, vp.position
          FROM vote_positions vp
          JOIN votes v ON vp.vote_id = v.vote_id
          WHERE vp.deputy_id = %s
          ORDER BY v.voted_at DESC LIMIT 10
        )
        UNION
        (
          SELECT v.vote_title, v.voted_at, v.result, vp.position
          FROM vote_positions vp
          JOIN votes v ON vp.vote_id = v.vote_id
          WHERE vp.deputy_id = %s
          AND (
            v.vote_title ILIKE '%%PLFSS%%'
            OR v.vote_title ILIKE '%%loi de finances%%'
            OR v.vote_title ILIKE '%%financement%%'
            OR v.vote_title ILIKE '%%censure%%'
            OR v.vote_title ILIKE '%%motion de rejet%%'
          )
          ORDER BY v.voted_at DESC LIMIT 10
        )
        UNION
        (
          SELECT v.vote_title, v.voted_at, v.result, vp.position
          FROM vote_positions vp
          JOIN votes v ON vp.vote_id = v.vote_id
          WHERE vp.deputy_id = %s
          AND v.vote_title ILIKE '%%sécurité sociale%%'
          ORDER BY v.voted_at DESC LIMIT 3
        )
        ORDER BY voted_at DESC
        LIMIT 25
    """,
        (deputy_id, deputy_id, deputy_id),
    )
    return [dict(r) for r in cur.fetchall()]


def build_chunk(deputy: dict, votes: list[dict]) -> str:
    """Format deputy + votes as French prose chunk."""
    dept = deputy.get("department") or "département non renseigné"
    party = deputy.get("party") or "groupe non renseigné"
    presence = deputy.get("presence_pct") or 0

    lines = [
        deputy_identity(deputy["full_name"], dept, party, deputy.get("mandate_end")),
        f"Sur {deputy['total_votes']} votes enregistrés : "
        f"{deputy['pour']} pour, {deputy['contre']} contre, "
        f"{deputy['abstention']} abstentions.",
        f"Taux de présence : {presence}%.",
        "",
        "Votes récents et votes clés :",
    ]

    for v in votes:
        date = (
            v["voted_at"].strftime("%d/%m/%Y")
            if hasattr(v["voted_at"], "strftime")
            else str(v["voted_at"])[:10]
        )
        title = v["vote_title"][:80]
        pos_map = {
            "pour": "POUR",
            "contre": "CONTRE",
            "abstention": "ABSTENTION",
            "nonVotant": "NON VOTANT",
        }
        pos = pos_map.get(v["position"], v["position"].upper())
        lines.append(f"- {date} : {title}… → {pos} (vote {v['result']})")

    return "\n".join(lines)


def get_already_indexed_ids(table: str = "document_chunks") -> set:
    """Fetch all deputy_ids that already have a notable_deputy chunk — single query."""
    with psycopg2.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute(
                sql.SQL(
                    """
                    SELECT DISTINCT metadata->>'deputy_id'
                    FROM {}
                    WHERE metadata->>'chunk_type' = 'notable_deputy'
                    """
                ).format(sql.Identifier(table))
            )
            return {row[0] for row in cur.fetchall()}


def notable_deputy_chunks(n: int = 100, skip: set | None = None) -> list[dict]:
    """The notable-deputy chunks of the top N deputies plus `ALWAYS_INCLUDE`, on one connection.

    Deputies in `skip` (by `deputy_id`) get no chunk.
    """
    skip = skip or set()
    deputies = get_top_deputies(n)
    existing_ids = {d["deputy_id"] for d in deputies}
    chunks = []
    with psycopg2.connect(DATABASE_URL) as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            for deputy_id, _full_name in ALWAYS_INCLUDE.items():
                if deputy_id not in existing_ids:
                    cur.execute(
                        """
                        SELECT d.deputy_id, d.full_name, d.party, d.department,
                               d.mandate_end,
                               COUNT(vp.vote_id) as total_votes,
                               COUNT(vp.vote_id) FILTER (WHERE vp.position='pour') as pour,
                               COUNT(vp.vote_id) FILTER (WHERE vp.position='contre') as contre,
                               COUNT(vp.vote_id) FILTER (
                                   WHERE vp.position='abstention'
                               ) as abstention,
                               -- canonical presence — see docs/decisions.md
                               ROUND(LEAST(
                                   COUNT(vp.vote_id)::numeric / NULLIF((
                                       SELECT COUNT(*) FROM votes v
                                       WHERE (d.mandate_start IS NULL
                                              OR v.voted_at >= d.mandate_start)
                                         AND v.voted_at <= COALESCE(d.mandate_end, 'infinity')
                                   ), 0),
                                   1
                               ) * 100, 1) as presence_pct
                        FROM deputies d
                        LEFT JOIN vote_positions vp ON d.deputy_id = vp.deputy_id
                        WHERE d.deputy_id = %s
                        GROUP BY d.deputy_id
                        """,
                        (deputy_id,),
                    )
                    row = cur.fetchone()
                    if row:
                        deputies.insert(0, dict(row))

            for dep in deputies:
                deputy_id = dep["deputy_id"]
                if deputy_id in skip:
                    continue
                chunks.append(
                    {
                        "content": build_chunk(dep, get_key_votes(cur, deputy_id)),
                        "metadata": {
                            "chunk_type": "notable_deputy",
                            "deputy_id": deputy_id,
                            "full_name": dep["full_name"],
                            "party": dep.get("party"),
                            "department": dep.get("department"),
                            "mandate_end": (
                                str(dep["mandate_end"]) if dep.get("mandate_end") else None
                            ),
                        },
                    }
                )
    return chunks


def build_notable_deputy_index(n: int = 100, table: str = "document_chunks") -> dict:
    """Embed into `table` the notable-deputy chunks it does not hold yet."""
    chunks = notable_deputy_chunks(n, skip=get_already_indexed_ids(table))
    counts = embed_and_store(chunks, table=table)
    if chunks:
        try:
            from rag.chain.retriever import get_notable_deputy_ids

            get_notable_deputy_ids.cache_clear()
        except Exception:
            pass
    return counts


if __name__ == "__main__":
    counts = build_notable_deputy_index(100)
    print(f"\nDone. Reused: {counts['reused']} | Embedded: {counts['embedded']}")
