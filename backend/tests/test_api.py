import os
import tempfile

# banco temporario, definido antes de importar o app
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["SECRET_KEY"] = "chave-de-teste"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

GPX = """<?xml version="1.0"?>
<gpx version="1.1" creator="t" xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>
<trkpt lat="-20.3000" lon="-40.3000"><time>2026-12-06T10:00:00Z</time></trkpt>
<trkpt lat="-20.3009" lon="-40.3000"><time>2026-12-06T10:00:30Z</time></trkpt>
<trkpt lat="-20.3018" lon="-40.3000"><time>2026-12-06T10:01:00Z</time></trkpt>
</trkseg></trk></gpx>"""


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def auth(client):
    r = client.post("/api/auth/register", json={"username": "armando", "password": "segredo123"})
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_registration_closes_after_first_user(client, auth):
    assert client.get("/api/auth/status").json() == {"has_users": True, "registration_open": False}
    r = client.post("/api/auth/register", json={"username": "outro", "password": "segredo123"})
    assert r.status_code == 403


def test_login_and_me(client, auth):
    bad = client.post("/api/auth/login", data={"username": "armando", "password": "errada"})
    assert bad.status_code == 401
    ok = client.post("/api/auth/login", data={"username": "armando", "password": "segredo123"})
    assert ok.status_code == 200
    me = client.get("/api/auth/me", headers=auth).json()
    assert me["username"] == "armando" and me["is_admin"] is True and me["strava_connected"] is False
    assert client.get("/api/auth/me").status_code == 401


def test_workout_crud(client, auth):
    body = {
        "name": "Tiros 5k",
        "segments": [
            {"label": "Aquecimento", "distance_m": 1000, "kind": "warmup"},
            {"label": "Tiro", "distance_m": 400, "kind": "fast"},
        ],
    }
    w = client.post("/api/workouts", json=body, headers=auth).json()
    assert w["total_m"] == 1400
    body["segments"].append({"label": "Volta", "distance_m": 600, "kind": "cooldown"})
    upd = client.put(f"/api/workouts/{w['id']}", json=body, headers=auth).json()
    assert upd["total_m"] == 2000
    assert len(client.get("/api/workouts", headers=auth).json()) == 1
    bad = client.post("/api/workouts", json={"name": "x", "segments": []}, headers=auth)
    assert bad.status_code == 422
    assert client.delete(f"/api/workouts/{w['id']}", headers=auth).status_code == 204


def test_live_run_accumulates_distance_and_drops_gps_jumps(client, auth):
    run = client.post("/api/runs", json={"name": "Corrida teste"}, headers=auth).json()
    t0 = 1_765_000_000_000
    pts = [
        {"lat": -20.3000, "lon": -40.3000, "t": t0},
        {"lat": -20.3009, "lon": -40.3000, "t": t0 + 10_000},  # cerca de 100 m
        {"lat": -20.5000, "lon": -40.3000, "t": t0 + 12_000},  # salto absurdo, ignorado
        {"lat": -20.3018, "lon": -40.3000, "t": t0 + 20_000, "acc": 8},  # mais 100 m
        {"lat": -20.3100, "lon": -40.3000, "t": t0 + 30_000, "acc": 200},  # impreciso, ignorado
    ]
    r = client.post(f"/api/runs/{run['id']}/points", json={"points": pts}, headers=auth).json()
    assert 195 < r["distance_m"] < 205
    assert r["duration_s"] == 20
    fin = client.post(f"/api/runs/{run['id']}/finish", headers=auth).json()
    assert fin["status"] == "finished"
    again = client.post(f"/api/runs/{run['id']}/points", json={"points": pts[:1]}, headers=auth)
    assert again.status_code == 409
    detail = client.get(f"/api/runs/{run['id']}", headers=auth).json()
    assert len(detail["points"]) == 3


def test_import_gpx(client, auth):
    files = {"file": ("manha.gpx", GPX.encode(), "application/gpx+xml")}
    r = client.post("/api/import/file", files=files, headers=auth)
    assert r.status_code == 201
    run = r.json()
    assert run["source"] == "file" and 195 < run["distance_m"] < 205 and run["duration_s"] == 60
    bad = client.post("/api/import/file", files={"file": ("x.txt", b"oi", "text/plain")}, headers=auth)
    assert bad.status_code == 400


def test_strava_not_configured(client, auth):
    assert client.get("/api/strava/auth-url", headers=auth).status_code == 503
