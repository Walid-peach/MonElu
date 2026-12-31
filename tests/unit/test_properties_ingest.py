"""Property tests for ingestion bugs that were fixed once and must stay fixed.

Each test states the general rule a past bug broke, over generated inputs,
rather than the single payload that exposed it.
"""

from __future__ import annotations

import io
import json
import re
import zipfile

import pytest
import requests
from hypothesis import HealthCheck, example, given, settings
from hypothesis import strategies as st

from scripts import _http, ingest_votes
from scripts._cache_scope import FAMILIES, MAX_ENTITY_IDS, CacheScope
from scripts.ingest_agenda import _odj_points
from scripts.ingest_dossiers import flatten_actes
from scripts.ingest_organes import build_deputy_party_map
from scripts.ingest_votes import parse_vote

PROPERTY = settings(
    max_examples=150,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)

valid_refs = st.one_of(
    st.from_regex(r"DLR5L17N[0-9]{4,6}", fullmatch=True),
    st.text("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789", min_size=1).map(
        lambda tail: "DLR" + tail
    ),
)
junk_refs = st.one_of(
    st.text(max_size=20).filter(lambda s: not re.fullmatch(r"DLR[A-Za-z0-9]+", s)),
    st.from_regex(r"PO[0-9]{6}", fullmatch=True),
    valid_refs.map(lambda ref: ref + " "),
    valid_refs.map(lambda ref: ref + "\n"),
    valid_refs.map(lambda ref: " " + ref),
    valid_refs.map(lambda ref: ref + "é"),
)


@st.composite
def wrapped_ref(draw, ref):
    """A dossier reference in one of the shapes the AN export publishes."""
    return draw(
        st.sampled_from(
            [
                ref,
                {"dossierRef": ref},
                {"#text": ref},
            ]
        )
    )


@st.composite
def scrutin_with_ref(draw):
    valid = draw(st.booleans())
    ref = draw(valid_refs if valid else junk_refs)
    location = draw(st.sampled_from(["top", "objet"]))
    item = {
        "uid": draw(st.from_regex(r"VTANR5L17V[0-9]{1,5}", fullmatch=True)),
        "dateScrutin": "2026-03-26",
        "titre": "l'amendement n° 12",
        "objet": {"libelle": "l'amendement n° 12"},
    }
    if location == "top":
        item["dossierRef"] = draw(st.sampled_from([ref, {"#text": ref}, {"ref": ref}]))
    else:
        item["objet"]["dossierLegislatif"] = draw(wrapped_ref(ref))
    return item, ref, valid


@PROPERTY
@given(scrutin_with_ref())
def test_stored_dossier_id_is_the_published_ref_or_null(case):
    """MON-89, MON-258: a stored dossier_id is the ref itself, never a repr or junk.

    For any scrutin, whatever wrapper carries its dossier reference, the stored
    `dossier_id` either matches the dossierRef pattern and equals the published
    ref, or is null.
    """
    item, ref, valid = case
    stored = parse_vote(item)["dossier_id"]
    if valid:
        assert stored == ref
    else:
        assert stored is None


@st.composite
def acte_tree(draw, depth=0):
    uid = draw(st.uuids()).hex
    node = {"uid": uid, "codeActe": draw(st.sampled_from(["AN1", "AN1-COM", "AN1-DEBATS", "SN1"]))}
    if depth < 3:
        children = draw(st.lists(acte_tree(depth=depth + 1), max_size=3))
        if children:
            node["children"] = children
    return node


def _count(node) -> int:
    return 1 + sum(_count(c) for c in node.get("children", []))


def _render(node, singleton_as_dict: bool) -> dict:
    """The AN shape: a container whose `acteLegislatif` is a dict for one child."""
    out = {k: v for k, v in node.items() if k != "children"}
    children = [_render(c, singleton_as_dict) for c in node.get("children", [])]
    if children:
        value = children[0] if singleton_as_dict and len(children) == 1 else children
        out["actesLegislatifs"] = {"acteLegislatif": value}
    return out


@PROPERTY
@given(st.lists(acte_tree(), min_size=1, max_size=3), st.booleans())
def test_acte_tree_flattens_whatever_the_singleton_shape(top_level, singleton_as_dict):
    """ADR-035: `acteLegislatif` is a bare dict for one child and a list otherwise.

    For any acte tree, flattening keeps every node once, numbers them in
    pre-order from zero, and gives the same rows whether single children are
    published as a dict or as a one-element list.
    """
    rendered = [_render(n, singleton_as_dict) for n in top_level]
    as_lists = [_render(n, False) for n in top_level]
    rows = flatten_actes("DLR5L17N1", rendered)
    assert len(rows) == sum(_count(n) for n in top_level)
    assert [r["ordinal"] for r in rows] == list(range(len(rows)))
    by_uid = {r["acte_uid"]: r for r in rows}
    for row in rows:
        if row["parent_uid"] is not None:
            parent = by_uid[row["parent_uid"]]
            assert parent["ordinal"] < row["ordinal"]
            assert row["depth"] == parent["depth"] + 1
    assert rows == flatten_actes("DLR5L17N1", as_lists)


@PROPERTY
@given(st.lists(st.fixed_dictionaries({"uid": st.uuids().map(str)}), max_size=4), st.booleans())
def test_odj_points_accepts_both_shapes(points, singleton_as_dict):
    """MON-210: `pointODJ` is a bare object for one point and a list otherwise."""
    if not points:
        reunion = {"ODJ": {"pointsODJ": None}}
    else:
        value = points[0] if singleton_as_dict and len(points) == 1 else points
        reunion = {"ODJ": {"pointsODJ": {"pointODJ": value}}}
    assert _odj_points(reunion) == points


def _acteur_zip(acteurs: list[dict]) -> zipfile.ZipFile:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for i, acteur in enumerate(acteurs):
            zf.writestr(f"json/acteur/PA{i}.json", json.dumps({"acteur": acteur}))
    buf.seek(0)
    return zipfile.ZipFile(buf)


@st.composite
def mandat_with_refs(draw):
    gp_ref = "PO800000"
    others = draw(st.lists(st.from_regex(r"PO9[0-9]{5}", fullmatch=True), max_size=3, unique=True))
    refs = draw(st.permutations([gp_ref, *others]))
    organe_ref = refs[0] if len(refs) == 1 and draw(st.booleans()) else refs
    return {"typeOrgane": "GP", "dateFin": None, "organes": {"organeRef": organe_ref}}


@PROPERTY
@given(mandat_with_refs())
def test_group_resolves_whatever_the_organe_ref_shape(mandat):
    """MON-124: `organeRef` is a string for one organe and a list for several.

    For any mandat whose organes include a known group, the deputy is mapped to
    that group, wherever the group sits in the list and whatever the shape.
    """
    zf = _acteur_zip([{"uid": {"#text": "PA1"}, "mandats": {"mandat": [mandat]}}])
    assert build_deputy_party_map(zf, {"PO800000": "Groupe A"}) == {"PA1": "Groupe A"}


class _Response:
    def __init__(self, status: int):
        self.status_code = status
        self.headers = {}
        self.raw = self
        self.left = [b"PK ok"]

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return None

    def read1(self, amt, decode_content):
        return self.left.pop() if self.left else b""

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(response=self)


CONNECTION_ERROR = 0


@PROPERTY
@given(
    statuses=st.lists(
        st.one_of(
            st.just(429),
            st.integers(500, 599),
            st.integers(400, 499),
            st.just(200),
            st.just(CONNECTION_ERROR),
        ),
        min_size=1,
        max_size=_http.DOWNLOAD_ATTEMPTS,
    )
)
def test_download_retries_only_transient_statuses(monkeypatch, statuses):
    """MON-222: a permanent 4xx stops at once; only 429, 5xx and network errors are retried.

    For any sequence of responses, the download makes one request per transient
    failure until it succeeds, fails permanently or runs out of attempts.
    """
    calls: list[int] = []
    queue = iter(statuses + [200] * _http.DOWNLOAD_ATTEMPTS)

    def fake_get(url, **kwargs):
        status = next(queue)
        calls.append(status)
        if status == CONNECTION_ERROR:
            raise requests.ConnectionError("connection reset")
        return _Response(status)

    monkeypatch.setattr(_http.requests, "get", fake_get)
    monkeypatch.setattr(_http.time, "sleep", lambda s: None)

    def transient(s: int) -> bool:
        return s in (429, CONNECTION_ERROR) or s >= 500

    expected: list[int] = []
    for status in statuses + [200] * _http.DOWNLOAD_ATTEMPTS:
        if len(expected) == _http.DOWNLOAD_ATTEMPTS:
            break
        expected.append(status)
        if not transient(status):
            break

    last = expected[-1]
    if last == 200:
        assert _http.download_with_retry("https://example.test/x.zip") == b"PK ok"
    else:
        with pytest.raises(RuntimeError):
            _http.download_with_retry("https://example.test/x.zip")
    assert calls == expected


ids = st.integers(0, 2 * MAX_ENTITY_IDS).flatmap(
    lambda n: st.sets(st.integers(0, 10**6), min_size=n, max_size=n).map(
        lambda s: {f"VTANR5L17V{i}" for i in s}
    )
)


@PROPERTY
@given(ids, ids, st.sets(st.sampled_from(sorted(FAMILIES))))
def test_cache_scope_never_under_purges(votes, deputies, families):
    """GH #353: a targeted purge names every changed entity, or the run purges everything.

    For any set of changed scrutins and deputies, the payload is either None
    (the full purge) or lists each changed id; dropping ids while keeping a
    targeted payload would leave their pages stale.
    """
    scope = CacheScope()
    scope.add_votes(sorted(votes))
    scope.add_deputies(sorted(deputies))
    for family in families:
        scope.add_family(family)
    payload = scope.to_payload()
    if len(votes) > MAX_ENTITY_IDS or len(deputies) > MAX_ENTITY_IDS:
        assert payload is None
    else:
        assert payload is not None
        assert set(payload.get("votes", [])) == votes
        assert set(payload.get("deputies", [])) == deputies


@PROPERTY
@example(total=20, bad=1)
@example(total=20, bad=2)
@example(total=100, bad=5)
@example(total=100, bad=6)
@given(total=st.integers(1, 400), bad=st.integers(0, 400))
def test_vote_ingestion_aborts_above_the_skip_rate(monkeypatch, total, bad):
    """MON-220: more than 5% unparseable scrutins stops the run before any upsert.

    Exactly 5% still runs; the examples pin both sides of that boundary.
    """
    bad = min(bad, total)
    items = [{"uid": f"VTANR5L17V{i}"} for i in range(total - bad)] + [{}] * bad
    written: list[int] = []
    monkeypatch.setattr(ingest_votes, "_upsert_records", lambda r: written.append(len(r)))
    monkeypatch.setattr(ingest_votes, "check_dossier_refs", lambda items: None)
    if bad / total > _http.SKIP_RATE_THRESHOLD:
        with pytest.raises(SystemExit):
            ingest_votes.upsert_votes(items)
        assert written == []
    else:
        assert ingest_votes.upsert_votes(items) == total - bad
        assert written == [total - bad]
