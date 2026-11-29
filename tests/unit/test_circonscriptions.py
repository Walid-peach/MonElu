"""Unit tests for POST /circonscriptions/locate and GET /circonscriptions/abroad (#662)."""

import logging
import math
from unittest.mock import patch

import pytest
from shapely import STRtree
from shapely.geometry import Polygon, box

import api.routers.circonscriptions as circ
from api.circonscriptions_data import (
    ABROAD_SEAT_REGIONS,
    BOUNDARY_TOLERANCE_M,
    METRES_PER_DEGREE,
    ground_distances_m,
)
from api.main import _drop_private_request_data

DEPUTY = {
    "deputy_id": "PA1",
    "full_name": "Une Députée",
    "party": "Groupe",
    "party_short": "G",
    "department": "Nord",
    "circonscription": "1",
    "photo_url": "https://example.org/p.jpg",
}

# Two neighbouring seats in the Nord split at longitude 3.0: west is 59-1, east 59-2.
WEST = ("59", 1)
EAST = ("59", 2)
METRES_PER_DEGREE_AT_50N = METRES_PER_DEGREE * math.cos(math.radians(50))


@pytest.fixture
def two_seats():
    geoms = [box(2.9, 49.9, 3.0, 50.1), box(3.0, 49.9, 3.1, 50.1)]
    index = circ._Index(keys=[WEST, EAST], geoms=geoms, tree=STRtree(geoms))
    with patch.object(circ, "_index", return_value=index):
        yield


def lon_east_of_boundary(metres: float) -> float:
    return 3.0 + metres / METRES_PER_DEGREE_AT_50N


# --- locate_point -----------------------------------------------------------


def test_a_point_well_inside_one_seat_is_sure(two_seats):
    assert circ.locate_point(50.0, 3.05) == [EAST]


def test_a_point_near_the_boundary_lists_both_seats_containing_first(two_seats):
    near = lon_east_of_boundary(BOUNDARY_TOLERANCE_M / 2)
    assert circ.locate_point(50.0, near) == [EAST, WEST]


def test_just_beyond_the_tolerance_is_sure_again(two_seats):
    far = lon_east_of_boundary(BOUNDARY_TOLERANCE_M * 1.5)
    assert circ.locate_point(50.0, far) == [EAST]


def test_a_point_in_no_seat_but_near_one_gets_that_seat(two_seats):
    outside = 3.1 + (BOUNDARY_TOLERANCE_M / 2) / METRES_PER_DEGREE_AT_50N
    assert circ.locate_point(50.0, outside) == [EAST]


def test_a_point_far_from_every_seat_gets_none(two_seats):
    assert circ.locate_point(50.0, 4.0) == []


def test_real_file_places_known_points():
    assert circ.locate_point(50.6292, 3.0573) == [("59", 1)]  # Lille, city centre
    assert circ.locate_point(48.8566, 2.3522) == [("75", 7)]  # Paris, Hôtel de Ville
    assert circ.locate_point(46.0, -5.0) == []  # Atlantic
    assert circ.locate_point(80.0, 10.0) == []


def _seat_across_an_edge(lat0, lon0, angle_deg, metres):
    """A large square seat whose nearest edge runs at `angle_deg` on the ground,
    `metres` from (lat0, lon0), with the point outside it."""
    c = math.cos(math.radians(lat0))
    t = math.radians(angle_deg)
    dx, dy = math.cos(t), math.sin(t)
    nx, ny = -dy, dx
    foot = (nx * metres, ny * metres)
    a = (foot[0] - dx * 2000, foot[1] - dy * 2000)
    b = (foot[0] + dx * 2000, foot[1] + dy * 2000)

    def degrees(q):
        return (lon0 + q[0] / (METRES_PER_DEGREE * c), lat0 + q[1] / METRES_PER_DEGREE)

    def beyond(q):
        return (q[0] + nx * 2000, q[1] + ny * 2000)

    return Polygon([degrees(a), degrees(b), degrees(beyond(b)), degrees(beyond(a))])


@pytest.mark.parametrize("lat0", [-21.1, 16.2, 43.3, 48.85, 51.0])
@pytest.mark.parametrize("angle", range(0, 180, 3))
def test_distance_is_measured_on_the_ground_across_an_edge_at_any_angle(lat0, angle):
    seat = _seat_across_an_edge(lat0, 2.35, angle, 49.0)
    (metres,) = ground_distances_m([2.35], [lat0], [seat], BOUNDARY_TOLERANCE_M)
    assert metres == pytest.approx(49.0, abs=0.05)


def test_a_seat_49_metres_away_across_an_oblique_edge_is_kept():
    """#746: the nearest point in raw degrees put this seat 53.3 m away."""
    seat = _seat_across_an_edge(48.85, 2.35, 57, 49.0)
    home = box(2.30, 48.80, 2.40, 48.90).difference(seat)
    geoms = [home, seat]
    index = circ._Index(keys=[WEST, EAST], geoms=geoms, tree=STRtree(geoms))
    with patch.object(circ, "_index", return_value=index):
        assert circ.locate_point(48.85, 2.35) == [WEST, EAST]


def test_a_seat_51_metres_away_is_not():
    seat = _seat_across_an_edge(48.85, 2.35, 57, 51.0)
    home = box(2.30, 48.80, 2.40, 48.90).difference(seat)
    geoms = [home, seat]
    index = circ._Index(keys=[WEST, EAST], geoms=geoms, tree=STRtree(geoms))
    with patch.object(circ, "_index", return_value=index):
        assert circ.locate_point(48.85, 2.35) == [WEST]


def test_seat_labels():
    assert circ.seat_label("59", 1) == "Nord, 1re circonscription"
    assert circ.seat_label("2A", 2) == "Corse-du-Sud, 2e circonscription"


# --- POST /circonscriptions/locate --------------------------------------------


def test_locate_returns_the_seat_and_its_deputy(client, mock_cursor, two_seats):
    mock_cursor.fetchone.return_value = DEPUTY
    resp = client.post("/circonscriptions/locate", json={"lat": 50.0, "lon": 2.95})
    assert resp.status_code == 200
    body = resp.json()
    assert body["uncertain"] is False
    assert body["seats"] == [
        {
            "department_code": "59",
            "department_name": "Nord",
            "circonscription": 1,
            "label": "Nord, 1re circonscription",
            "vacant": False,
            "deputy": DEPUTY,
        }
    ]
    params = mock_cursor.execute.call_args.args[1]
    assert params["circonscription"] == 1
    assert "Nord" in params["departments"]


def test_locate_near_a_boundary_is_uncertain(client, mock_cursor, two_seats):
    mock_cursor.fetchone.return_value = DEPUTY
    near = lon_east_of_boundary(BOUNDARY_TOLERANCE_M / 2)
    body = client.post("/circonscriptions/locate", json={"lat": 50.0, "lon": near}).json()
    assert body["uncertain"] is True
    assert [s["circonscription"] for s in body["seats"]] == [2, 1]


def test_locate_reports_a_vacant_seat(client, mock_cursor, two_seats):
    mock_cursor.fetchone.return_value = None
    body = client.post("/circonscriptions/locate", json={"lat": 50.0, "lon": 3.05}).json()
    assert body["seats"][0]["vacant"] is True
    assert "deputy" not in body["seats"][0]


def test_locate_outside_every_seat_is_404(client, mock_cursor, two_seats):
    resp = client.post("/circonscriptions/locate", json={"lat": 50.0, "lon": 4.0})
    assert resp.status_code == 404
    mock_cursor.execute.assert_not_called()


@pytest.mark.parametrize(
    "body",
    [{}, {"lat": 50.0}, {"lat": 91, "lon": 3}, {"lat": 50, "lon": 181}, {"lat": "x", "lon": 3}],
)
def test_locate_rejects_an_invalid_body(client, mock_cursor, body):
    assert client.post("/circonscriptions/locate", json=body).status_code == 422


def test_locate_is_not_a_get(client):
    assert client.get("/circonscriptions/locate?lat=50&lon=3").status_code == 405


def test_locate_logs_no_coordinates(client, mock_cursor, two_seats, caplog):
    mock_cursor.fetchone.return_value = DEPUTY
    with caplog.at_level(logging.DEBUG):
        client.post("/circonscriptions/locate", json={"lat": 50.0123, "lon": 2.9456})
        with (
            patch.object(circ, "get_conn", side_effect=RuntimeError("db down")),
            pytest.raises(RuntimeError),
        ):
            # The test client re-raises; in production the global handler answers 500
            # and logs the method, the path and the traceback, which holds no body.
            client.post("/circonscriptions/locate", json={"lat": 50.0123, "lon": 2.9456})
    assert "50.0123" not in caplog.text
    assert "2.9456" not in caplog.text


def test_locate_response_is_not_cached(client, mock_cursor, two_seats):
    mock_cursor.fetchone.return_value = DEPUTY
    resp = client.post("/circonscriptions/locate", json={"lat": 50.0, "lon": 2.95})
    assert "public" not in resp.headers.get("cache-control", "")


def test_sentry_events_for_locate_carry_no_body():
    event = {
        "request": {
            "url": "https://monelu-production.up.railway.app/circonscriptions/locate",
            "data": {"lat": 50.0, "lon": 3.0},
        }
    }
    assert "data" not in _drop_private_request_data(event, None)["request"]


# --- GET /circonscriptions/abroad --------------------------------------------


def test_abroad_lists_the_eleven_seats_with_their_region(client, mock_cursor):
    mock_cursor.fetchone.return_value = {**DEPUTY, "department": "99"}
    resp = client.get("/circonscriptions/abroad")
    assert resp.status_code == 200
    seats = resp.json()
    assert [s["circonscription"] for s in seats] == list(range(1, 12))
    assert all(s["department_code"] == "99" for s in seats)
    assert seats[3]["region"] == ABROAD_SEAT_REGIONS[4]
    assert seats[0]["label"] == "Français établis hors de France, 1re circonscription"
