import pytest
from fastapi.testclient import TestClient

from cds import app as cds_app


@pytest.fixture
def auth_client(monkeypatch):
    monkeypatch.setenv("CDS_ROLE", "none")
    monkeypatch.setattr(cds_app, "init_db", lambda: None)
    app = cds_app.create_app()
    app.dependency_overrides[cds_app.check_origin] = lambda: None
    app.dependency_overrides[cds_app.current_user] = lambda: {
        "id": "test-user-id",
        "username": "tester",
        "role": "user",
    }
    with TestClient(app) as client:
        yield client


@pytest.fixture
def unauth_client(monkeypatch):
    monkeypatch.setenv("CDS_ROLE", "none")
    monkeypatch.setattr(cds_app, "init_db", lambda: None)
    app = cds_app.create_app()
    app.dependency_overrides[cds_app.check_origin] = lambda: None
    with TestClient(app) as client:
        yield client


def test_regions_endpoints_require_authentication(unauth_client):
    assert unauth_client.get("/api/regions/provinces").status_code == 401
    assert unauth_client.get("/api/regions/provinces/1/districts").status_code == 401
    assert unauth_client.get("/api/regions/districts").status_code == 401


def test_list_provinces_returns_all_63_provinces(auth_client):
    r = auth_client.get("/api/regions/provinces")
    assert r.status_code == 200
    provinces = r.json()
    assert isinstance(provinces, list)
    assert len(provinces) == 63
    first = provinces[0]
    assert "code" in first and "name" in first and "id" in first


def test_list_province_districts_returns_districts(auth_client):
    # Hà Nội (code "1")
    r = auth_client.get("/api/regions/provinces/1/districts")
    assert r.status_code == 200
    districts = r.json()
    assert isinstance(districts, list)
    assert len(districts) == 30
    first = districts[0]
    assert "code" in first and "name" in first and "province_code" in first
    assert first["province_code"] == "1"


def test_list_province_districts_unknown_code_returns_404(auth_client):
    r = auth_client.get("/api/regions/provinces/9999/districts")
    assert r.status_code == 404
    error_msg = r.json().get("error", "")
    assert "Không tìm thấy" in error_msg


def test_query_districts_by_province_id(auth_client):
    r = auth_client.get("/api/regions/districts", params={"province_id": "1"})
    assert r.status_code == 200
    districts = r.json()
    assert isinstance(districts, list)
    assert len(districts) == 30

    r_invalid = auth_client.get("/api/regions/districts", params={"province_id": "invalid_code"})
    assert r_invalid.status_code == 404
