"""B3 publication: a validated candidate becomes the published data (ADR-054 §7, rule 38, #809).

A candidate is a schema holding a complete copy of every published table, built
and validated by the run (#810). `publish` compares each candidate table with
its published twin on the primary key and, in one transaction:

- deletes every published row the candidate no longer holds, recording its key
  and its last content in `release_deletions`;
- updates every row whose compared columns differ;
- inserts every row the candidate adds;
- stamps what it wrote with the release id (`last_release_id`) and the
  publication time (the table's stamped columns, `changed_at` for base tables);
- inserts the `releases` row, with how many rows each table gained, changed and
  lost.

A candidate that changes nothing writes nothing, and no release row: `releases`
holds published releases only. Release membership is the rows a release wrote,
named by `last_release_id` and `release_deletions`, never inferred from
`changed_at`.

Compared columns are every column but the key, the stamped columns,
`last_release_id` and `RUN_STAMPS`, the columns a run rewrites on every row it
sees. Run stamps are copied with a row that changed for another reason but never
make a row change on their own, so no published reader may filter on one: `is_listed`
says whether the feed still lists a row (ADR-054's 2026-12-22 amendment, #808).

Deletions run children first, so a row a cascade would remove is always deleted,
and recorded, on its own table first. A candidate child whose published parent
is gone fails the transaction on its foreign key, and nothing is published.

Publication never deletes a row that a table it does not own still references,
such as a bookmarked vote or a followed deputy in `app_private` (migration 013).
Those foreign keys cascade, so the delete would silently erase reader data that
no release records and no later release restores. Before deleting, publication
locks the rows it removes, so no new reference to them can be taken, and counts
the references every foreign key from outside the published tables holds on
them. Any reference, or a referencing table whose row security hides rows from
the publisher, raises `RemovedRowReferenced` and nothing is published: what a
removed civic row means for reader data is decided by a person, not by a cascade.
Reader rows never enter `release_deletions`.

Publication runs under the ingestion lock (`scripts/_runs.py`), on the
connection that holds it, so no ingestion run writes while it publishes.
Readers keep seeing the previous release until the transaction commits; an
interrupted publication leaves no trace.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from psycopg2 import sql

try:
    from scripts._runs import INGESTION_LOCK_KEY
except ImportError:
    from _runs import INGESTION_LOCK_KEY

CANDIDATE_SCHEMA = "candidate"
PUBLISHED_SCHEMA = "public"
RELEASE_COLUMN = "last_release_id"
RUN_STAMPS = frozenset({"ingested_at", "last_listed_at", "last_seen_at", "last_seen_run_id"})


class CandidateMismatch(RuntimeError):
    """A candidate table cannot be published over its published twin."""


class IngestionLockNotHeld(RuntimeError):
    """Publication was asked for on a connection without the ingestion lock."""


class RemovedRowReferenced(RuntimeError):
    """A row the candidate removes is referenced from a table publication does not own."""


@dataclass(frozen=True)
class PublishedTable:
    """A table publication owns, and the columns it sets to the publication time."""

    name: str
    stamped: tuple[str, ...] = ()


PUBLISHED_TABLES: tuple[PublishedTable, ...] = (
    PublishedTable("deputies", ("changed_at",)),
    PublishedTable("deputy_mandates"),
    PublishedTable("votes", ("changed_at",)),
    PublishedTable("vote_positions", ("changed_at",)),
    PublishedTable("vote_amendments", ("changed_at",)),
    PublishedTable("vote_articles", ("changed_at",)),
    PublishedTable("vote_bills", ("changed_at",)),
    PublishedTable("dossiers", ("changed_at",)),
    PublishedTable("dossier_actes", ("changed_at",)),
    PublishedTable("agenda_items", ("changed_at",)),
)


@dataclass(frozen=True)
class TableCounts:
    inserted: int = 0
    updated: int = 0
    deleted: int = 0

    @property
    def written(self) -> int:
        return self.inserted + self.updated + self.deleted


@dataclass(frozen=True)
class Release:
    release_id: int
    run_id: int
    published_at: object
    counts: dict[str, TableCounts] = field(default_factory=dict)


@dataclass(frozen=True)
class _Plan:
    table: PublishedTable
    key: tuple[str, ...]
    copied: tuple[str, ...]
    compared: tuple[str, ...]


def _columns(cur, schema: str, table: str) -> dict[str, str]:
    cur.execute(
        "SELECT a.attname, format_type(a.atttypid, a.atttypmod) "
        "FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid "
        "JOIN pg_namespace n ON n.oid = c.relnamespace "
        "WHERE n.nspname = %s AND c.relname = %s AND c.relkind = 'r' "
        "AND a.attnum > 0 AND NOT a.attisdropped ORDER BY a.attnum",
        (schema, table),
    )
    return {name: type_name for name, type_name in _rows(cur)}


def _primary_key(cur, schema: str, table: str) -> tuple[str, ...]:
    cur.execute(
        "SELECT a.attname FROM pg_index i "
        "JOIN pg_class c ON c.oid = i.indrelid "
        "JOIN pg_namespace n ON n.oid = c.relnamespace "
        "JOIN LATERAL unnest(i.indkey) WITH ORDINALITY AS k(attnum, ord) ON TRUE "
        "JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum = k.attnum "
        "WHERE n.nspname = %s AND c.relname = %s AND i.indisprimary ORDER BY k.ord",
        (schema, table),
    )
    return tuple(row[0] for row in _rows(cur))


def _rows(cur) -> list[tuple]:
    return [tuple(row.values()) if isinstance(row, dict) else tuple(row) for row in cur.fetchall()]


def holds_ingestion_lock(cur) -> bool:
    """Whether this session holds `pg_advisory_lock(INGESTION_LOCK_KEY)`."""
    cur.execute(
        "SELECT EXISTS (SELECT 1 FROM pg_locks WHERE locktype = 'advisory' "
        "AND pid = pg_backend_pid() AND granted AND objsubid = 1 "
        "AND classid = %s AND objid = %s)",
        (INGESTION_LOCK_KEY >> 32, INGESTION_LOCK_KEY & 0xFFFFFFFF),
    )
    return bool(_rows(cur)[0][0])


def _plan(cur, table: PublishedTable, candidate: str, published: str) -> _Plan:
    published_columns = _columns(cur, published, table.name)
    if not published_columns:
        raise CandidateMismatch(f"{published}.{table.name} does not exist")
    candidate_columns = _columns(cur, candidate, table.name)
    if candidate_columns != published_columns:
        raise CandidateMismatch(
            f"{candidate}.{table.name} does not have the columns of {published}.{table.name}"
        )
    key = _primary_key(cur, published, table.name)
    if not key:
        raise CandidateMismatch(f"{published}.{table.name} has no primary key")
    if _primary_key(cur, candidate, table.name) != key:
        raise CandidateMismatch(
            f"{candidate}.{table.name} does not have the primary key of {published}.{table.name}"
        )
    managed = {RELEASE_COLUMN, *table.stamped}
    missing = managed - published_columns.keys()
    if missing:
        raise CandidateMismatch(f"{published}.{table.name} lacks {sorted(missing)}")
    copied = tuple(name for name in published_columns if name not in managed)
    compared = tuple(name for name in copied if name not in key and name not in RUN_STAMPS)
    return _Plan(table, key, copied, compared)


def _keys_match(key: tuple[str, ...], left: str, right: str) -> sql.Composable:
    return sql.SQL(" AND ").join(
        sql.SQL("{}.{} = {}.{}").format(
            sql.Identifier(left), sql.Identifier(col), sql.Identifier(right), sql.Identifier(col)
        )
        for col in key
    )


def _outside_references(cur, published: str, plan: _Plan, owned: set[tuple[str, str]]) -> list:
    cur.execute(
        "SELECT rn.nspname::text, rc.relname::text, row_security_active(f.conrelid), "
        "ARRAY(SELECT a.attname::text FROM unnest(f.conkey) WITH ORDINALITY k(n, o) "
        "JOIN pg_attribute a ON a.attrelid = f.conrelid AND a.attnum = k.n ORDER BY k.o), "
        "ARRAY(SELECT a.attname::text FROM unnest(f.confkey) WITH ORDINALITY k(n, o) "
        "JOIN pg_attribute a ON a.attrelid = f.confrelid AND a.attnum = k.n ORDER BY k.o) "
        "FROM pg_constraint f "
        "JOIN pg_class rc ON rc.oid = f.conrelid "
        "JOIN pg_namespace rn ON rn.oid = rc.relnamespace "
        "JOIN pg_class pc ON pc.oid = f.confrelid "
        "JOIN pg_namespace pn ON pn.oid = pc.relnamespace "
        "WHERE f.contype = 'f' AND pn.nspname = %s AND pc.relname = %s "
        "ORDER BY 1, 2, f.conname",
        (published, plan.table.name),
    )
    return [row for row in _rows(cur) if (row[0], row[1]) not in owned]


def _refuse_referenced_removals(
    cur, plan: _Plan, candidate: str, published: str, owned: set[tuple[str, str]]
) -> None:
    pub = sql.Identifier(published, plan.table.name)
    removed = sql.SQL("NOT EXISTS (SELECT 1 FROM {cand} c WHERE {match})").format(
        cand=sql.Identifier(candidate, plan.table.name), match=_keys_match(plan.key, "c", "p")
    )
    cur.execute(
        sql.SQL("SELECT 1 FROM {pub} p WHERE {removed} FOR UPDATE").format(pub=pub, removed=removed)
    )
    if not cur.rowcount:
        return
    for schema, table, hidden, columns, referenced in _outside_references(
        cur, published, plan, owned
    ):
        if hidden:
            raise RemovedRowReferenced(
                f"{schema}.{table} references {published}.{plan.table.name} under row "
                "security the publisher is subject to, so its references cannot be counted"
            )
        match = sql.SQL(" AND ").join(
            sql.SQL("r.{} = p.{}").format(sql.Identifier(col), sql.Identifier(ref))
            for col, ref in zip(columns, referenced, strict=True)
        )
        cur.execute(
            sql.SQL(
                "SELECT count(*) FROM {ref} r WHERE EXISTS "
                "(SELECT 1 FROM {pub} p WHERE {match} AND {removed})"
            ).format(ref=sql.Identifier(schema, table), pub=pub, match=match, removed=removed)
        )
        references = _rows(cur)[0][0]
        if references:
            raise RemovedRowReferenced(
                f"{references} rows of {schema}.{table} reference {published}.{plan.table.name} "
                "rows the candidate removes; publication would erase them"
            )


def _delete_removed(cur, plan: _Plan, candidate: str, published: str, release_id: int) -> int:
    row_key = sql.SQL(", ").join(
        sql.SQL("{}, removed.{}").format(sql.Literal(col), sql.Identifier(col)) for col in plan.key
    )
    cur.execute(
        sql.SQL(
            "WITH removed AS ("
            "DELETE FROM {pub} p WHERE NOT EXISTS (SELECT 1 FROM {cand} c WHERE {match}) "
            "RETURNING p.*) "
            "INSERT INTO release_deletions (release_id, table_name, row_key, row_data) "
            "SELECT %(release_id)s, %(table)s, jsonb_build_object({row_key}), to_jsonb(removed) "
            "FROM removed"
        ).format(
            pub=sql.Identifier(published, plan.table.name),
            cand=sql.Identifier(candidate, plan.table.name),
            match=_keys_match(plan.key, "c", "p"),
            row_key=row_key,
        ),
        {"release_id": release_id, "table": plan.table.name},
    )
    return cur.rowcount


def _stamps(plan: _Plan) -> list[tuple[sql.Composable, sql.Composable]]:
    stamps = [(sql.Identifier(col), sql.Placeholder("published_at")) for col in plan.table.stamped]
    stamps.append((sql.Identifier(RELEASE_COLUMN), sql.Placeholder("release_id")))
    return stamps


def _update_changed(cur, plan: _Plan, candidate: str, published: str, params: dict) -> int:
    if not plan.compared:
        return 0
    updated = [col for col in plan.copied if col not in plan.key]
    assignments = [
        sql.SQL("{} = c.{}").format(sql.Identifier(col), sql.Identifier(col)) for col in updated
    ]
    assignments += [sql.SQL("{} = {}").format(col, value) for col, value in _stamps(plan)]

    def row(alias: str) -> sql.Composable:
        return sql.SQL("ROW({})").format(
            sql.SQL(", ").join(
                sql.SQL("{}.{}").format(sql.Identifier(alias), sql.Identifier(col))
                for col in plan.compared
            )
        )

    cur.execute(
        sql.SQL(
            "UPDATE {pub} p SET {assignments} FROM {cand} c "
            "WHERE {match} AND {published_row} IS DISTINCT FROM {candidate_row}"
        ).format(
            pub=sql.Identifier(published, plan.table.name),
            cand=sql.Identifier(candidate, plan.table.name),
            assignments=sql.SQL(", ").join(assignments),
            match=_keys_match(plan.key, "p", "c"),
            published_row=row("p"),
            candidate_row=row("c"),
        ),
        params,
    )
    return cur.rowcount


def _insert_added(cur, plan: _Plan, candidate: str, published: str, params: dict) -> int:
    stamps = _stamps(plan)
    targets = [sql.Identifier(col) for col in plan.copied] + [col for col, _ in stamps]
    values = [sql.SQL("c.{}").format(sql.Identifier(col)) for col in plan.copied]
    values += [value for _, value in stamps]
    cur.execute(
        sql.SQL(
            "INSERT INTO {pub} ({targets}) SELECT {values} FROM {cand} c "
            "WHERE NOT EXISTS (SELECT 1 FROM {pub} p WHERE {match})"
        ).format(
            pub=sql.Identifier(published, plan.table.name),
            cand=sql.Identifier(candidate, plan.table.name),
            targets=sql.SQL(", ").join(targets),
            values=sql.SQL(", ").join(values),
            match=_keys_match(plan.key, "p", "c"),
        ),
        params,
    )
    return cur.rowcount


def publish(
    conn,
    run_id: int,
    *,
    candidate: str = CANDIDATE_SCHEMA,
    published: str = PUBLISHED_SCHEMA,
    tables: tuple[PublishedTable, ...] = PUBLISHED_TABLES,
) -> Release | None:
    """Publish `candidate` over `published` as the release of `run_id`.

    Returns the release, or None when the candidate changed nothing. Raises
    `IngestionLockNotHeld` unless `conn` holds the ingestion lock,
    `CandidateMismatch` before writing anything when a table cannot be
    compared, and `RemovedRowReferenced`, publishing nothing, when a row the
    candidate removes is referenced from a table publication does not own.
    `conn` must not be in autocommit: everything is one transaction.
    """
    if conn.autocommit:
        raise ValueError("publish needs a transactional connection, not autocommit")
    try:
        with conn.cursor() as cur:
            if not holds_ingestion_lock(cur):
                raise IngestionLockNotHeld("publication runs under the ingestion lock")
            plans = [_plan(cur, table, candidate, published) for table in tables]
            cur.execute(
                "INSERT INTO releases (run_id) VALUES (%s) RETURNING release_id, published_at",
                (run_id,),
            )
            release_id, published_at = _rows(cur)[0]
            params = {"release_id": release_id, "published_at": published_at}
            owned = {(published, plan.table.name) for plan in plans}
            for plan in reversed(plans):
                _refuse_referenced_removals(cur, plan, candidate, published, owned)
            deleted = {
                plan.table.name: _delete_removed(cur, plan, candidate, published, release_id)
                for plan in reversed(plans)
            }
            counts = {}
            for plan in plans:
                table_counts = TableCounts(
                    updated=_update_changed(cur, plan, candidate, published, params),
                    inserted=_insert_added(cur, plan, candidate, published, params),
                    deleted=deleted[plan.table.name],
                )
                if table_counts.written:
                    counts[plan.table.name] = table_counts
            if not counts:
                conn.rollback()
                return None
            cur.execute(
                "UPDATE releases SET row_counts = %s WHERE release_id = %s",
                (
                    json.dumps(
                        {
                            name: {
                                "inserted": c.inserted,
                                "updated": c.updated,
                                "deleted": c.deleted,
                            }
                            for name, c in counts.items()
                        }
                    ),
                    release_id,
                ),
            )
        conn.commit()
    except BaseException:
        if not conn.closed:
            conn.rollback()
        raise
    return Release(release_id, run_id, published_at, counts)
