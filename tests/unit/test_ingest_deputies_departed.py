"""
Tests for the deputies who left the Assemblée (#621, #745).

AMO10 lists sitting deputies only, so a departed deputy just disappears from
it; `record_departed_deputies` gives a known one the end date AMO20 records,
and adds one the database has never seen.
"""

from unittest.mock import MagicMock, patch

from scripts import ingest_deputies
from scripts.ingest_deputies import an_mandate_end, record_departed_deputies
from tests.amo_zip import amo_zip


def _seat(start, end=None, legislature="17", organe="ASSEMBLEE"):
    return {
        "typeOrgane": organe,
        "legislature": legislature,
        "dateDebut": start,
        "dateFin": end,
    }


def _acteur(uid, *mandats):
    return {"uid": {"#text": uid}, "mandats": {"mandat": list(mandats)}}


class TestAnMandateEnd:
    def test_a_running_seat_has_no_end(self):
        assert an_mandate_end(_acteur("PA1", _seat("2024-07-07"))) is None

    def test_an_ended_seat_gives_its_end_date(self):
        acteur = _acteur("PA1", _seat("2024-07-07", "2026-09-30T00:00:00.000+02:00"))
        assert an_mandate_end(acteur) == "2026-09-30"

    def test_the_latest_end_wins_when_both_seats_started_on_election_day(self):
        # Astrid Panosyan-Bouvet: appointed minister, then back, then left.
        acteur = _acteur(
            "PA795050",
            _seat("2024-07-07", "2024-10-21"),
            _seat("2024-07-07", "2026-08-04"),
        )
        assert an_mandate_end(acteur) == "2026-08-04"

    def test_any_running_seat_means_still_sitting(self):
        acteur = _acteur("PA1", _seat("2024-07-07", "2024-10-21"), _seat("2025-01-01"))
        assert an_mandate_end(acteur) is None

    def test_other_legislatures_and_organes_are_ignored(self):
        acteur = _acteur(
            "PA1",
            _seat("2022-06-22", "2024-06-09", legislature="16"),
            _seat("2026-10-01", organe="SENAT", legislature=None),
        )
        assert an_mandate_end(acteur) is None

    def test_a_single_mandate_may_come_as_a_dict(self):
        acteur = {"uid": {"#text": "PA1"}, "mandats": {"mandat": _seat("2024-07-07", "2026-07-08")}}
        assert an_mandate_end(acteur) == "2026-07-08"


def _named(uid, *mandats, groupe=None):
    acteur = _acteur(uid, *mandats)
    acteur["etatCivil"] = {"ident": {"prenom": "Hélène", "nom": "Partie"}}
    if groupe:
        acteur["mandats"]["mandat"].append(
            {"typeOrgane": "GP", "dateDebut": "2024-07-07", "organes": {"organeRef": groupe}}
        )
    return acteur


RN_GROUP = {"uid": "PO845401", "codeType": "GP", "libelle": "Rassemblement National"}


def _conn(departed_ids, known_ids=()):
    conn = MagicMock()
    cur = conn.cursor.return_value.__enter__.return_value
    cur.fetchall.side_effect = [[(d,) for d in departed_ids], [(k,) for k in known_ids]]
    return conn, cur


def _record(active_ids, acteurs, conn, organes=()):
    with (
        patch.object(ingest_deputies, "connect_with_retry", return_value=conn),
        patch.object(ingest_deputies.psycopg2.extras, "execute_batch") as batch,
    ):
        result = record_departed_deputies(
            active_ids, fetch_all_mandates=lambda: amo_zip(acteurs, organes)
        )
    closed = batch.call_args_list[0].args[2]
    inserted = batch.call_args_list[1].args[2]
    return result, closed, inserted


class TestCloseDepartedMandates:
    def test_closes_each_departed_deputy_with_its_amo20_end_date(self):
        conn, cur = _conn(["PA719218", "PA841017"], ["PA719218", "PA841017", "PA840135"])
        acteurs = [
            _acteur("PA719218", _seat("2024-07-07", "2026-08-04")),
            _acteur("PA841017", _seat("2024-07-07", "2026-07-25")),
        ]
        result, closed, _ = _record(["PA840135"], acteurs, conn)

        assert result["ends"] == {"PA719218": "2026-08-04", "PA841017": "2026-07-25"}
        assert cur.execute.call_args_list[0].args[1] == {"active_ids": ["PA840135"]}
        assert closed == [
            {"deputy_id": "PA719218", "mandate_end": "2026-08-04"},
            {"deputy_id": "PA841017", "mandate_end": "2026-07-25"},
        ]
        conn.close.assert_called_once()

    def test_leaves_a_deputy_amo20_does_not_show_as_departed(self):
        conn, _ = _conn(["PA1", "PA2"], ["PA1", "PA2"])
        acteurs = [_acteur("PA1", _seat("2024-07-07"))]
        result, closed, _ = _record([], acteurs, conn)
        assert result["ends"] == {"PA1": None, "PA2": None}
        assert closed == []

    def test_never_raises_into_the_critical_step(self):
        conn, _ = _conn(["PA1"])

        def broken():
            raise OSError("AN portal down")

        with patch.object(ingest_deputies, "connect_with_retry", return_value=conn):
            assert record_departed_deputies([], fetch_all_mandates=broken) == {
                "ends": {},
                "inserted": [],
            }

    def test_a_failed_connection_does_not_raise_either(self):
        with patch.object(ingest_deputies, "connect_with_retry", side_effect=OSError("down")):
            result = record_departed_deputies([], fetch_all_mandates=lambda: amo_zip([]))
        assert result == {"ends": {}, "inserted": []}


class TestDepartedDeputiesTheDatabaseNeverSaw:
    def test_a_deputy_who_left_before_the_first_run_is_added_already_departed(self):
        conn, _ = _conn([], ["PA1"])
        gone = _named(
            "PA9",
            _seat("2024-07-07", "2024-10-21"),
            _seat("2025-01-10", "2025-07-11"),
            groupe="PO845401",
        )
        result, _, inserted = _record(["PA1"], [gone], conn, [RN_GROUP])

        assert result["inserted"] == ["PA9"]
        (row,) = inserted
        assert row["deputy_id"] == "PA9"
        assert row["full_name"] == "Hélène Partie"
        assert (row["mandate_start"], row["mandate_end"]) == ("2025-01-10", "2025-07-11")
        assert (row["party"], row["party_short"]) == ("Rassemblement National", "RN")

    def test_known_sitting_and_other_legislature_acteurs_are_not_added(self):
        conn, _ = _conn([], ["PA2"])
        acteurs = [
            _named("PA1", _seat("2024-07-07")),
            _named("PA2", _seat("2024-07-07", "2025-01-01")),
            _named("PA3", _seat("2022-06-22", "2024-06-09", legislature="16")),
            _named("PA4", _seat("2024-07-07", "2025-01-01"), _seat("2025-03-01")),
            _named("PA5", _seat("2026-10-01", "2026-11-01", organe="SENAT", legislature=None)),
        ]
        result, _, inserted = _record(["PA1"], acteurs, conn)
        assert result["inserted"] == []
        assert inserted == []

    def test_a_group_outside_the_canonical_labels_stays_null(self):
        conn, _ = _conn([])
        gone = _named("PA9", _seat("2024-07-07", "2025-07-11"), groupe="PO1")
        organe = {"uid": "PO1", "codeType": "GP", "libelle": "Groupe disparu"}
        _, _, (row,) = _record([], [gone], conn, [organe])
        assert (row["party"], row["party_short"]) == (None, None)


def test_upsert_records_departed_deputies_after_writing_the_sitting_ones():
    item = {
        "uid": {"#text": "PA1"},
        "etatCivil": {"ident": {"prenom": "Jean", "nom": "Dupont"}},
        "mandats": {"mandat": _seat("2024-07-07")},
    }
    with (
        patch.object(ingest_deputies, "_upsert_records") as upsert,
        patch.object(ingest_deputies, "record_departed_deputies") as record,
    ):
        ingest_deputies.upsert_deputies([item])
    upsert.assert_called_once()
    record.assert_called_once_with(["PA1"])
