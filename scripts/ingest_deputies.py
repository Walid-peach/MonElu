"""
ingest_deputies.py
Fetches all current deputies from the Assemblée Nationale Open Data portal
(static ZIP export) and upserts them into the deputies table, then reads the
all-mandates export to close the mandate of every deputy who has left since
(#621) and to add the legislature's departed deputies it has never seen (#745).

Usage:
    python scripts/ingest_deputies.py
"""

from __future__ import annotations

import argparse
import io
import json
import logging
import os
import sys
import zipfile
from datetime import date

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.departments_data import department_name  # noqa: E402
from api.groups_data import CANONICAL_SHORT_LABELS  # noqa: E402

try:
    from scripts._http import SKIP_RATE_THRESHOLD, connect_with_retry, download_with_retry
    from scripts.ingest_organes import build_deputy_party_map, build_gp_map
except ImportError:  # running as a plain file: python scripts/ingest_deputies.py
    from _http import SKIP_RATE_THRESHOLD, connect_with_retry, download_with_retry
    from ingest_organes import build_deputy_party_map, build_gp_map

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

AN_API_BASE_URL = os.getenv("AN_API_BASE_URL", "https://data.assemblee-nationale.fr")
DATABASE_URL = os.getenv("DATABASE_URL")

# Static export — one ZIP, one JSON file per deputy
DEPUTIES_ZIP_PATH = (
    "/static/openData/repository/17/amo/deputes_actifs_mandats_actifs_organes"
    "/AMO10_deputes_actifs_mandats_actifs_organes.json.zip"
)

# Every deputy, senator and minister of the legislature with all of their
# mandates, ended ones included. AMO10 lists sitting deputies only, so a deputy
# who leaves simply drops out of it; this is the export that says when (#621).
ALL_MANDATES_ZIP_PATH = (
    "/static/openData/repository/17/amo/deputes_senateurs_ministres_legislature"
    "/AMO20_dep_sen_min_tous_mandats_et_organes.json.zip"
)

LEGISLATURE = "17"

# ---------------------------------------------------------------------------
# Data fetch
# ---------------------------------------------------------------------------


def _acteurs_of(zf: zipfile.ZipFile) -> list[dict]:
    """The acteur dicts of an AMO ZIP export (one JSON file per acteur)."""
    actor_files = [n for n in zf.namelist() if n.startswith("json/acteur/") and n.endswith(".json")]
    log.info("ZIP contains %d actor files.", len(actor_files))
    acteurs = []
    for name in actor_files:
        with zf.open(name) as f:
            data = json.load(f)
        acteurs.append(data.get("acteur") or data)
    return acteurs


def _read_acteurs(raw: bytes) -> list[dict]:
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        return _acteurs_of(zf)


def fetch_all_deputies(zip_path: str | None = None) -> list[dict]:
    """Load the ZIP export (local path or download) and return raw acteur dicts."""
    if zip_path:
        log.info("Reading deputies ZIP from %s…", zip_path)
        with open(zip_path, "rb") as fh:
            raw = fh.read()
    else:
        url = f"{AN_API_BASE_URL}{DEPUTIES_ZIP_PATH}"
        log.info("Downloading deputies ZIP from %s…", url)
        raw = download_with_retry(url)

    all_items = _read_acteurs(raw)
    log.info("Total deputies fetched: %d", len(all_items))
    return all_items


# ---------------------------------------------------------------------------
# Transformation
# ---------------------------------------------------------------------------


def parse_deputy(item: dict) -> dict | None:
    """
    Normalise a raw AN API actor object into the deputies table shape.
    Returns None if the item cannot be parsed.
    """
    try:
        uid = item.get("uid", {}).get("#text") or item.get("uid") or ""
        if not uid:
            return None

        ec = item.get("etatCivil", {})
        ident = ec.get("ident", {})
        first_name = ident.get("prenom", "")
        last_name = ident.get("nom", "")
        full_name = f"{first_name} {last_name}".strip()

        mandate = item.get("mandats", {}).get("mandat")
        if isinstance(mandate, list):
            # Take the first active AN mandate
            mandat = next(
                (m for m in mandate if m.get("typeOrgane") == "ASSEMBLEE"),
                mandate[0] if mandate else {},
            )
        elif isinstance(mandate, dict):
            mandat = mandate
        else:
            mandat = {}

        mandat_start_raw = mandat.get("dateDebut")
        mandat_end_raw = mandat.get("dateFin")
        mandate_start = mandat_start_raw[:10] if mandat_start_raw else None
        mandate_end = mandat_end_raw[:10] if mandat_end_raw else None

        # Circonscription / department — expand the raw AN code ("75", "2A")
        # to its full name at insert time (MON-219): department used to reach
        # the DB as a raw code and rely on the separate, non-critical
        # update_party.py step to expand it, so a soft-failed update_party
        # run left every deputy showing raw codes until the next successful
        # run. The AN zero-pads some codes ("099" for deputies elected
        # abroad), which a plain DEPT_NAMES lookup missed (#517). Codes absent
        # from DEPT_NAMES fall back to the raw code, and update_party.py's
        # check_deputy_labels fails the run on one.
        place = mandat.get("election", {}).get("lieu", {})
        circonscription = place.get("numCirco")
        department_code = str(place.get("numDepartement")) if place.get("numDepartement") else None
        department = department_name(department_code) if department_code else None

        # Party (groupe politique) — not available inline in AMO10; both
        # left NULL here and filled by update_party.py, which resolves them
        # from the same canonical label so party_short never regresses to
        # a raw organeRef (see MON-119).
        party = None
        party_short = None

        numeric_id = uid.lstrip("PA")
        photo_url = (
            f"https://www.assemblee-nationale.fr/dyn/static/tribun/17/photos/carre/{numeric_id}.jpg"
        )

        return {
            "deputy_id": uid,
            "full_name": full_name,
            "first_name": first_name,
            "last_name": last_name,
            "party": party,
            "party_short": party_short,
            "circonscription": str(circonscription) if circonscription else None,
            "department": department,
            "mandate_start": mandate_start,
            "mandate_end": mandate_end,
            "photo_url": photo_url,
        }
    except Exception as exc:
        log.warning("Could not parse deputy item (uid=%s): %s", item.get("uid"), exc)
        return None


def acteur_uid(item: dict) -> str:
    return (
        item.get("uid", {}).get("#text") if isinstance(item.get("uid"), dict) else item.get("uid")
    )


def legislature_seats(acteur: dict) -> list[dict]:
    """The acteur's mandates in the Assemblée during legislature 17."""
    mandats = (acteur.get("mandats") or {}).get("mandat") or []
    if isinstance(mandats, dict):
        mandats = [mandats]
    return [
        m
        for m in mandats
        if m.get("typeOrgane") == "ASSEMBLEE" and str(m.get("legislature")) == LEGISLATURE
    ]


def an_mandate_end(acteur: dict) -> str | None:
    """When the acteur's legislature-17 seat in the Assemblée ended, or None.

    None while any of those mandates is still running, and when there is none
    at all. A deputy can hold several: one ended by a ministerial appointment
    and a second when they came back, both starting on election day (#621), so
    the answer is the latest end date, never the mandate that started last.
    """
    seats = legislature_seats(acteur)
    if not seats or any(not m.get("dateFin") for m in seats):
        return None
    return max(m["dateFin"][:10] for m in seats)


def _iso_date(value) -> date | None:
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def parse_stint(acteur: dict, seat: dict) -> dict | None:
    """One legislature-17 seat, dated from when the deputy took it up.

    A deputy who comes back from the government gets a new mandate whose
    `dateDebut` is still election day; `mandature.datePriseFonction` is the day
    they sat again. Presence counts only the scrutins held during a stint
    (#747), so the stint starts there, and on `dateDebut` when it is missing or
    falls after the end. None for a seat with no uid, an unreadable date, or an
    end before its start, which `deputy_mandates` would reject.
    """
    took_up = (seat.get("mandature") or {}).get("datePriseFonction") or seat.get("dateDebut")
    if not seat.get("uid") or not took_up:
        return None
    started = _iso_date(took_up)
    ended = _iso_date(seat["dateFin"]) if seat.get("dateFin") else None
    if started is None or (seat.get("dateFin") and ended is None):
        return None
    if ended and started > ended:
        started = _iso_date(seat["dateDebut"]) if seat.get("dateDebut") else ended
    if started is None or (ended and started > ended):
        return None
    return {
        "mandate_uid": seat["uid"],
        "deputy_id": acteur_uid(acteur),
        "started_on": started.isoformat(),
        "ended_on": ended.isoformat() if ended else None,
    }


def parse_stints(acteur: dict) -> list[dict]:
    """The acteur's legislature-17 seats that `parse_stint` can date."""
    return [s for seat in legislature_seats(acteur) if (s := parse_stint(acteur, seat))]


def parse_departed_deputy(acteur: dict, party_map: dict[str, str]) -> dict | None:
    """The deputies row of an acteur whose every legislature-17 seat has ended.

    None for anyone still sitting, or who never sat in legislature 17. The row
    describes the seat that ended last, as the row of a deputy who left after
    the database first saw them does, and carries the group they sat in last.
    A label outside the canonical twelve is left NULL, as update_party.py does.
    """
    end = an_mandate_end(acteur)
    if end is None:
        return None
    last = max(legislature_seats(acteur), key=lambda m: m["dateFin"][:10])
    record = parse_deputy({**acteur, "mandats": {"mandat": last}})
    if record is None:
        return None
    party = party_map.get(record["deputy_id"])
    if party in CANONICAL_SHORT_LABELS:
        record["party"] = party
        record["party_short"] = CANONICAL_SHORT_LABELS[party]
    record["mandate_end"] = end
    return record


# ---------------------------------------------------------------------------
# Database upsert
# ---------------------------------------------------------------------------

UPSERT_SQL = """
INSERT INTO deputies (
    deputy_id, full_name, first_name, last_name,
    party, party_short, circonscription, department,
    mandate_start, mandate_end, photo_url, ingested_at, changed_at, last_listed_at
) VALUES (
    %(deputy_id)s, %(full_name)s, %(first_name)s, %(last_name)s,
    %(party)s, %(party_short)s, %(circonscription)s, %(department)s,
    %(mandate_start)s, %(mandate_end)s, %(photo_url)s, NOW(), NOW(), NOW()
)
ON CONFLICT (deputy_id) DO UPDATE SET
    full_name       = EXCLUDED.full_name,
    first_name      = EXCLUDED.first_name,
    last_name       = EXCLUDED.last_name,
    -- AMO10 has no inline party; this script always inserts NULL and
    -- update_party.py fills it afterwards. COALESCE keeps the previous
    -- label instead of wiping it, so a run where update_party fails (or
    -- a deputy leaves between the two steps) can't NULL out the party.
    party           = COALESCE(EXCLUDED.party, deputies.party),
    party_short     = COALESCE(EXCLUDED.party_short, deputies.party_short),
    circonscription = EXCLUDED.circonscription,
    department      = EXCLUDED.department,
    mandate_start   = EXCLUDED.mandate_start,
    mandate_end     = EXCLUDED.mandate_end,
    photo_url       = EXCLUDED.photo_url,
    ingested_at     = NOW(),
    -- Every deputy this run read from AMO10 (#682, migration 019). The whole
    -- batch is one transaction, so they all get the same NOW(), and
    -- MAX(last_listed_at) is the latest run: `deputy_seat_status` calls a
    -- deputy sitting only when listed by it. Not a content change, so it stays
    -- out of the `changed_at` comparison below.
    last_listed_at  = NOW(),
    -- This row in particular must keep writing `ingested_at` on every run:
    -- all 577 deputies are re-upserted whether the AN changed anything or not,
    -- which is exactly why sources.yml makes this the "cron silently died"
    -- detector at error_after 7 days. `changed_at` carries the change signal
    -- instead (GH #353, migration 011) - see ingest_votes.py for the full note.
    -- The party columns are compared against the same COALESCE expressions the
    -- SET clause writes, not against raw EXCLUDED: AMO10 always supplies NULL
    -- there, so a raw comparison would mark every deputy changed on every run.
    changed_at      = CASE WHEN (
                          deputies.full_name, deputies.first_name, deputies.last_name,
                          deputies.party, deputies.party_short, deputies.circonscription,
                          deputies.department, deputies.mandate_start, deputies.mandate_end,
                          deputies.photo_url
                        ) IS DISTINCT FROM (
                          EXCLUDED.full_name, EXCLUDED.first_name, EXCLUDED.last_name,
                          COALESCE(EXCLUDED.party, deputies.party),
                          COALESCE(EXCLUDED.party_short, deputies.party_short),
                          EXCLUDED.circonscription, EXCLUDED.department,
                          EXCLUDED.mandate_start, EXCLUDED.mandate_end, EXCLUDED.photo_url
                        ) THEN NOW() ELSE deputies.changed_at END;
"""


# Rows still marked as sitting that the active export no longer lists.
SELECT_DEPARTED_SQL = """
SELECT deputy_id FROM deputies
WHERE mandate_end IS NULL AND NOT (deputy_id = ANY(%(active_ids)s))
"""

# A write like any other: `ingested_at` and `changed_at` both move, so the
# cache scope purges the deputy's pages (GH #353, ADR-039).
CLOSE_MANDATE_SQL = """
UPDATE deputies
SET mandate_end = %(mandate_end)s, ingested_at = NOW(), changed_at = NOW()
WHERE deputy_id = %(deputy_id)s AND mandate_end IS NULL
"""

SELECT_KNOWN_SQL = "SELECT deputy_id FROM deputies"

INSERT_DEPARTED_SQL = """
INSERT INTO deputies (
    deputy_id, full_name, first_name, last_name,
    party, party_short, circonscription, department,
    mandate_start, mandate_end, photo_url, ingested_at, changed_at
) VALUES (
    %(deputy_id)s, %(full_name)s, %(first_name)s, %(last_name)s,
    %(party)s, %(party_short)s, %(circonscription)s, %(department)s,
    %(mandate_start)s, %(mandate_end)s, %(photo_url)s, NOW(), NOW()
)
ON CONFLICT (deputy_id) DO NOTHING
"""

UPSERT_STINT_SQL = """
INSERT INTO deputy_mandates (mandate_uid, deputy_id, started_on, ended_on, ingested_at)
VALUES (%(mandate_uid)s, %(deputy_id)s, %(started_on)s, %(ended_on)s, NOW())
ON CONFLICT (mandate_uid) DO UPDATE SET
    deputy_id   = EXCLUDED.deputy_id,
    started_on  = EXCLUDED.started_on,
    ended_on    = EXCLUDED.ended_on,
    ingested_at = NOW()
"""


def record_departed_deputies(active_ids: list[str], fetch_all_mandates=None) -> dict:
    """Bring every deputy who has left the Assemblée up to date from AMO20.

    AMO10 lists sitting deputies only, so a deputy who leaves drops out of it
    and the upsert never touches their row again. Two things follow from it:
    - a row the database already holds stays "sitting" forever, two to a seat,
      so it gets the end date AMO20 records (#621);
    - a deputy who left before the database first saw them has no row at all,
      so every position they cast is dropped as an unknown deputy and a fresh
      ingestion fails (#745); they are inserted from AMO20, already departed,
      with no `last_listed_at`;
    - every legislature-17 seat goes to `deputy_mandates`, one row per stint,
      which presence is computed over (#747): `deputies` keeps one window only.
    A row AMO20 does not show as departed is left alone and reported:
    `mandate_end` stays the legal date and is never guessed. Such a deputy is
    `unconfirmed` in the `deputy_seat_status` view (#682), so the site already
    stops counting them as sitting, and the dbt test
    `assert_no_unconfirmed_deputy` fails the daily run's data-quality gate.

    Never raises: this runs inside a critical step, and a failure here must
    not block votes ingestion (it is caught by the same dbt test, and by
    ingest_positions.py's unknown-deputy guard, instead).
    Returns {"ends": {deputy_id: end date or None}, "inserted": [deputy_id]}.
    """
    conn = None
    try:
        zf = (fetch_all_mandates or fetch_all_mandates_export)()
        acteurs = _acteurs_of(zf)
        by_id = {acteur_uid(a): a for a in acteurs}
        party_map = build_deputy_party_map(zf, build_gp_map(zf))
        conn = connect_with_retry(DATABASE_URL)
        with conn:
            with conn.cursor() as cur:
                cur.execute(SELECT_DEPARTED_SQL, {"active_ids": active_ids})
                departed = [r[0] for r in cur.fetchall()]
                ends = {d: an_mandate_end(by_id[d]) if d in by_id else None for d in departed}
                closed = [{"deputy_id": d, "mandate_end": e} for d, e in ends.items() if e]
                psycopg2.extras.execute_batch(cur, CLOSE_MANDATE_SQL, closed)

                cur.execute(SELECT_KNOWN_SQL)
                known = {r[0] for r in cur.fetchall()} | set(active_ids)
                missing = [
                    record
                    for uid, acteur in by_id.items()
                    if uid not in known
                    and (record := parse_departed_deputy(acteur, party_map)) is not None
                ]
                psycopg2.extras.execute_batch(cur, INSERT_DEPARTED_SQL, missing)
        seats = sum(len(legislature_seats(acteur)) for acteur in acteurs)
        stints = [stint for acteur in acteurs for stint in parse_stints(acteur)]
        recorded = write_stints(conn, stints, seats)
        if departed:
            log.info("%d deputies left since the last run: %s", len(departed), departed)
        log.info("Closed %d mandates.", len(closed))
        log.info("Added %d departed deputies the database had never seen.", len(missing))
        log.info("Recorded %d of %d legislature-17 seats.", recorded, seats)
        unresolved = sorted(d for d, e in ends.items() if not e)
        if unresolved:
            log.error(
                "No end date in AMO20 for deputies missing from the active export, "
                "now unconfirmed (not counted as sitting): %s",
                unresolved,
            )
        return {"ends": ends, "inserted": [r["deputy_id"] for r in missing]}
    except Exception as exc:
        log.error("Could not record departed deputies (%s): %s", type(exc).__name__, exc)
        return {"ends": {}, "inserted": []}
    finally:
        if conn is not None:
            conn.close()


def write_stints(conn, stints: list[dict], seats: int) -> int:
    """Upsert the seats presence is computed over, in a transaction of their own.

    Separate from the end dates and the departed deputies, so a seat the
    database rejects never rolls back the #621 and #745 fixes. When more than
    `SKIP_RATE_THRESHOLD` of the export's seats cannot be dated, nothing is
    written: the export's shape has changed, and the stale table is reported
    by `assert_sitting_deputy_has_an_open_seat` instead. Returns the number of
    seats written; never raises.
    """
    skipped = seats - len(stints)
    if seats and skipped / seats > SKIP_RATE_THRESHOLD:
        log.error(
            "High seat parse failure rate: %d/%d legislature-17 seats skipped (%.0f%%); "
            "no seat written. Check the AMO20 format for unexpected changes.",
            skipped,
            seats,
            skipped / seats * 100,
        )
        return 0
    if skipped:
        log.warning("Skipped %d legislature-17 seats with no usable dates.", skipped)
    try:
        with conn:
            with conn.cursor() as cur:
                psycopg2.extras.execute_batch(cur, UPSERT_STINT_SQL, stints, page_size=200)
    except psycopg2.Error as exc:
        log.error("Could not record legislature-17 seats (%s): %s", type(exc).__name__, exc)
        return 0
    return len(stints)


def fetch_all_mandates_export() -> zipfile.ZipFile:
    url = f"{AN_API_BASE_URL}{ALL_MANDATES_ZIP_PATH}"
    log.info("Downloading all-mandates ZIP from %s…", url)
    return zipfile.ZipFile(io.BytesIO(download_with_retry(url)))


def _upsert_records(records: list[dict]) -> None:
    conn = connect_with_retry(DATABASE_URL)
    try:
        with conn:
            with conn.cursor() as cur:
                psycopg2.extras.execute_batch(cur, UPSERT_SQL, records, page_size=200)
        log.info("Upsert complete — %d deputies written.", len(records))
    finally:
        conn.close()


def upsert_deputies(raw_items: list[dict]) -> int:
    """Parse raw acteur dicts and upsert into deputies table. Returns count written."""
    records = [r for item in raw_items if (r := parse_deputy(item)) is not None]
    skipped = len(raw_items) - len(records)
    skip_rate = skipped / len(raw_items) if raw_items else 0.0
    log.info("Parsed %d valid records (skipped %d unparseable).", len(records), skipped)
    if skip_rate > SKIP_RATE_THRESHOLD:
        log.error(
            "High parse failure rate: %d/%d records skipped (%.0f%%). "
            "Check the AN data format for unexpected changes.",
            skipped,
            len(raw_items),
            skip_rate * 100,
        )
        # Abort without upserting: writing the surviving records would still
        # stamp them with a fresh ingested_at, masking the failure from dbt
        # source freshness checks (MON-220).
        sys.exit(1)
    _upsert_records(records)
    record_departed_deputies([r["deputy_id"] for r in records])
    return len(records)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest AN deputies into MonÉlu DB")
    parser.add_argument(
        "--zip-path",
        default=None,
        help="Path to an already-downloaded AMO10 deputies ZIP (skips the download).",
    )
    args = parser.parse_args()

    if not DATABASE_URL:
        raise EnvironmentError("DATABASE_URL is not set. Copy .env.example to .env and fill it in.")

    log.info("=== Starting deputy ingestion ===")
    raw_items = fetch_all_deputies(zip_path=args.zip_path)
    upsert_deputies(raw_items)
    log.info("=== Deputy ingestion finished ===")


if __name__ == "__main__":
    main()
