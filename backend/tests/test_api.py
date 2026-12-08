"""API and standards engine tests for AquaSense AI (isolated temp SQLite DB)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import main as app_main  # noqa: E402
from app.database import connection as db_conn  # noqa: E402
from app.database.connection import Base, get_db  # noqa: E402
from app.database.seed import seed_initial_data  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    db_file = tmp_path_factory.mktemp("db") / "test_aquasense.db"
    test_engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)
    Base.metadata.create_all(bind=test_engine)

    with TestingSessionLocal() as db:
        seed_initial_data(db)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    orig_engine = db_conn.engine
    orig_session = db_conn.SessionLocal
    orig_main_engine = app_main.engine
    orig_main_session = app_main.SessionLocal
    db_conn.engine = test_engine
    db_conn.SessionLocal = TestingSessionLocal
    app_main.engine = test_engine
    app_main.SessionLocal = TestingSessionLocal
    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as c:
            yield c
    finally:
        app.dependency_overrides.clear()
        db_conn.engine = orig_engine
        db_conn.SessionLocal = orig_session
        app_main.engine = orig_main_engine
        app_main.SessionLocal = orig_main_session
        test_engine.dispose()


def test_health_and_sensors_status(client: TestClient):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["db_connected"] is True

    sr = client.get("/api/v1/sensors/status")
    assert sr.status_code == 200
    data = sr.json()
    assert data["connection_status"] == "Not Connected – Hardware Integration Pending"
    assert len(data["parameters"]) == 4


def test_overview_locations_and_nearby(client: TestClient):
    ov = client.get("/api/v1/dashboard/overview?origin=ALL")
    assert ov.status_code == 200
    body = ov.json()
    assert body["total_samples"] >= 14
    assert body["demo_samples"] >= 14
    assert body["averages"]["ph"] is not None

    locs = client.get("/api/v1/locations?pune_only=true")
    assert locs.status_code == 200
    loc_list = locs.json()
    assert len(loc_list) >= 10
    assert any(l["locality_name"] == "Shivajinagar" for l in loc_list)

    near = client.get("/api/v1/locations/nearby?lat=18.5204&lon=73.8567&radius_km=6")
    assert near.status_code == 200
    assert len(near.json()["items"]) >= 1


def test_standards_devices_weather_and_audit(client: TestClient):
    stds = client.get("/api/v1/standards")
    assert stds.status_code == 200
    assert len(stds.json()) == 4

    devs = client.get("/api/v1/devices")
    assert devs.status_code == 200
    assert devs.json()[0]["device_code"] == "ESP32-PUNE-01"

    cals = client.get("/api/v1/devices/ESP32-PUNE-01/calibrations")
    assert cals.status_code == 200
    assert len(cals.json()["calibrations"]) == 4

    w = client.get("/api/v1/weather")
    assert w.status_code == 200
    assert len(w.json()) >= 1

    logs = client.get("/api/v1/audit-logs")
    assert logs.status_code == 200
    assert len(logs.json()) >= 1


def test_manual_assessment_and_persistence(client: TestClient):
    r_safe = client.post(
        "/api/v1/predictions/assess",
        json={
            "ph": 7.2,
            "tds_mg_l": 240.0,
            "turbidity_ntu": 0.6,
            "temperature_c": 22.0,
            "water_source": "Tap",
            "region": "Pune, Maharashtra",
            "locality_name": "Kothrud",
            "save_to_db": False,
        },
    )
    assert r_safe.status_code == 200
    d_safe = r_safe.json()
    assert d_safe["saved"] is False
    assert d_safe["prediction"]["assessment_status"] == "Safe"
    assert d_safe["prediction"]["ml_potability_status"] == "Assessment Unavailable"
    assert d_safe["prediction"]["is_certified_test"] is False

    r_high = client.post(
        "/api/v1/samples",
        json={
            "ph": 5.4,
            "tds_mg_l": 2350.0,
            "turbidity_ntu": 9.8,
            "temperature_c": 33.5,
            "water_source": "Well",
            "region": "Pune, Maharashtra",
            "locality_name": "Katraj",
            "save_to_db": True,
        },
    )
    assert r_high.status_code == 200
    d_high = r_high.json()
    assert d_high["saved"] is True
    assert d_high["prediction"]["assessment_status"] == "High Risk"
    assert d_high["alerts_triggered"] >= 3
    assert d_high["sample"]["data_origin"] == "USER_MANUAL"

    hist = client.get("/api/v1/samples?data_origin=USER_MANUAL")
    assert hist.status_code == 200
    assert hist.json()["total"] >= 1

    csv_resp = client.get("/api/v1/samples/export?data_origin=USER_MANUAL")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert "AQ-2026-" in csv_resp.text


def test_invalid_inputs_rejected(client: TestClient):
    r_bad = client.post(
        "/api/v1/predictions/assess",
        json={
            "ph": 16.5,
            "tds_mg_l": -10,
            "turbidity_ntu": 1.0,
            "temperature_c": 24.0,
            "water_source": "Tap",
            "locality_name": "Baner",
            "save_to_db": False,
        },
    )
    assert r_bad.status_code == 422


def test_model_performance_endpoint(client: TestClient):
    r = client.get("/api/v1/model/performance")
    assert r.status_code == 200
    body = r.json()
    assert body["model_available"] is True
    assert body["model_report"]["selected_model"] in ("Random Forest", "XGBoost")
    assert body["dataset_audit"]["total_rows"] == 1048575
