import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.api import routes
from src.app import app
from src.config.settings import Settings
from src.services.distance_cache import DistanceCacheService
from src.services.result_store import ResultStore

ROOT = Path(__file__).resolve().parents[1]
SMALL = json.loads((ROOT / "inputs/CVRPTW_SMALL.json").read_text())


@pytest.fixture
def client(tmp_path, monkeypatch):
    cache = DistanceCacheService(str(tmp_path / "cache.db"), "http://127.0.0.1:9")
    monkeypatch.setattr(routes.service, "distance_cache", cache)
    monkeypatch.setattr(routes.service, "results", ResultStore(str(tmp_path / "results")))
    monkeypatch.setattr(routes.settings, "api_key", None)
    return TestClient(app)


def check_schedule(result):
    """Every route respects capacity, windows, travel time and shift end."""
    assert result["status"] == "success"
    for route in result["routes"]:
        assert route["load_units"] <= route["capacity"]
        stops = route["stops"]
        assert stops[-1]["arrival_min"] <= 1260
        for previous, stop in zip(stops, stops[1:]):
            assert stop["start_min"] >= previous["departure_min"] + stop["leg_min"]
        for stop in stops[1:-1]:
            hours, minutes = map(int, stop["window"][1].split(":"))
            assert stop["start_min"] <= hours * 60 + minutes


@pytest.mark.parametrize("solver", ["ortools", "gurobi"])
def test_solves_and_saves(client, solver):
    if solver not in client.get("/config").json()["solvers"]:
        pytest.skip("gurobipy not installed")
    result = client.post(f"/solve?time_limit=2&solver={solver}", json=SMALL).json()
    check_schedule(result)
    assert result["summary"]["customers_served"] == 4
    assert result["distance_source"] == "estimated"
    assert client.get(f"/results/{result['id']}").json() == result
    assert client.get("/results").json()[0]["id"] == result["id"]
    assert client.delete(f"/results/{result['id']}").status_code == 204
    assert client.get("/results").json() == []


def test_reports_customers_that_cannot_be_served(client):
    payload = json.loads(json.dumps(SMALL))
    payload["customers"][0]["demand_units"] = 999
    result = client.post("/solve?time_limit=1", json=payload).json()
    assert result["dropped_customers"][0]["reason"].startswith("Demand is larger")
    assert result["summary"]["customers_served"] == 3


def test_stream_ends_with_result(client):
    body = client.post("/solve-stream?time_limit=1", json=SMALL).text
    events = [json.loads(line[6:]) for line in body.splitlines() if line.startswith("data: ")]
    assert events[-1]["type"] == "result"
    assert any(e["type"] == "log" for e in events)
    assert not routes.service.is_busy()


def test_rejects_bad_input(client):
    assert client.post("/solve", json={"customers": []}).status_code == 422
    assert client.post("/solve?solver=nope", json=SMALL).status_code == 400
    empty = {**SMALL, "customers": []}
    assert client.post("/solve", json=empty).json()["status"] == "no_active_customers"
    assert client.get("/results/..%2F..%2Fetc").status_code == 404
    assert not routes.service.is_busy()


def test_api_key(client, monkeypatch):
    monkeypatch.setattr(routes.settings, "api_key", "secret")
    assert client.get("/results").status_code == 401
    assert client.get("/results", headers={"api-key": "secret"}).status_code == 200


def test_cors_origins_accept_comma_list(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "http://a.test, http://b.test")
    assert Settings().cors_origins == ["http://a.test", "http://b.test"]


def test_road_table_is_fetched_once(tmp_path, monkeypatch):
    calls = []
    cache = DistanceCacheService(str(tmp_path / "c.db"), "http://osrm.test")

    def table(sources, targets):
        calls.append(1)
        return ([[2000] * len(targets) for _ in sources],
                [[600] * len(targets) for _ in sources])

    monkeypatch.setattr(cache, "_fetch_table", table)
    points = [(1.0, 1.0), (1.1, 1.1), (1.2, 1.2)]
    for _ in range(2):
        km, times, source = cache.matrices(points)
    assert (len(calls), km[0][1], source) == (1, 2.0, "osrm")
    assert times["morning"][0][1] == pytest.approx(11.5)
