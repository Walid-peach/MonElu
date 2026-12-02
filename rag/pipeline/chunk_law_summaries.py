"""
Generates one chunk per major law showing how each party voted.
Targets the top 20 votes by total voter turnout.
Only builds the chunks; index_manager stores them (ADR-037).
"""

import os

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


def get_top_votes(n: int = 20) -> list[dict]:
    """Get top N votes by total voter turnout."""
    with psycopg2.connect(DATABASE_URL) as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT
                    vote_id, vote_title, result,
                    voted_at, votes_for, votes_against,
                    abstentions, total_voters
                FROM votes
                -- total_voters is nullable, and DESC puts NULLs first (#675)
                ORDER BY total_voters DESC NULLS LAST
                LIMIT %s
                """,
                (n,),
            )
            return [dict(r) for r in cur.fetchall()]


def get_party_breakdown(cur, vote_id: str) -> list[dict]:
    """Get party-level vote breakdown for a given vote."""
    cur.execute(
        """
        SELECT
            d.party,
            COUNT(*) FILTER (WHERE vp.position = 'pour') AS pour,
            COUNT(*) FILTER (WHERE vp.position = 'contre') AS contre,
            COUNT(*) FILTER (WHERE vp.position = 'abstention') AS abstention,
            COUNT(*) AS total
        FROM vote_positions vp
        JOIN deputies d ON vp.deputy_id = d.deputy_id
        WHERE vp.vote_id = %s
          AND d.party IS NOT NULL
          AND vp.position IN ('pour', 'contre', 'abstention')
        GROUP BY d.party
        ORDER BY total DESC
        """,
        (vote_id,),
    )
    return [dict(r) for r in cur.fetchall()]


def build_law_chunk(vote: dict, breakdown: list[dict]) -> str:
    """Format vote + party breakdown as French prose."""
    voted_at = vote["voted_at"]
    date = voted_at.strftime("%d/%m/%Y") if hasattr(voted_at, "strftime") else str(voted_at)[:10]

    lines = [
        f"Vote du {date} : {vote['vote_title']}",
        (
            f"Résultat : {vote['result']} "
            f"({vote['votes_for']} pour, "
            f"{vote['votes_against']} contre, "
            f"{vote['abstentions']} abstentions "
            f"sur {vote['total_voters']} votants)."
        ),
        "",
        "Positions par groupe parlementaire :",
    ]
    for p in breakdown:
        lines.append(
            f"- {p['party']} : {p['pour']} pour, {p['contre']} contre, "
            f"{p['abstention']} abstentions"
        )
    return "\n".join(lines)


def law_summary_chunks(n: int = 20) -> list[dict]:
    """One chunk per top-N vote by turnout with party data, on one connection."""
    chunks = []
    with psycopg2.connect(DATABASE_URL) as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            for vote in get_top_votes(n):
                breakdown = get_party_breakdown(cur, vote["vote_id"])
                if not breakdown:
                    continue
                chunks.append(
                    {
                        "content": build_law_chunk(vote, breakdown),
                        "metadata": {
                            "chunk_type": "law_summary",
                            "vote_id": vote["vote_id"],
                            "vote_title": vote["vote_title"][:100],
                            "result": vote["result"],
                            "voted_at": str(vote["voted_at"])[:10],
                        },
                    }
                )
    return chunks
