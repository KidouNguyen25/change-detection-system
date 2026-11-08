import uuid

import psycopg
import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient

from cds.app import create_app
from cds.db import connect, init_db

PASSWORD = "mat-khau-thu"


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    import os
    os.environ["CDS_ROLE"] = "api"
    os.environ["CDS_DATA_DIR"] = str(tmp_path_factory.mktemp("data"))
    try:
        init_db()
    except psycopg.Error:
        pytest.skip("Không kết nối được CDS_DATABASE_URL")
    with TestClient(create_app()) as c:
        yield c


def make_user(admin=False):
    name = "t" + uuid.uuid4().hex[:10]
    with connect() as conn:
        conn.execute("INSERT INTO users (username, password_hash, display_name, role) VALUES (%s, %s, %s, %s)",
                     (name, PasswordHasher().hash(PASSWORD), name, "admin" if admin else "user"))
    return name


def login(client, name, password=PASSWORD):
    return client.post("/api/auth/login", json={"username": name, "password": password})


def test_login_fail(client):
    r = login(client, make_user(), "sai")
    assert r.status_code == 401
    assert r.json()["error"]
    assert client.get("/api/auth/me").status_code == 401


def test_login_ok(client):
    name = make_user()
    r = login(client, name)
    assert r.status_code == 200
    assert r.json()["username"] == name
    assert "httponly" in r.headers["set-cookie"].lower()
    assert client.get("/api/auth/me").json()["role"] == "user"
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401


def test_create_job(client):
    login(client, make_user())
    r = client.post("/api/jobs", json={"job_type": "uav", "name": "Khu A"})
    assert r.status_code == 201
    body = r.json()
    assert body["job"]["status"] == "waiting_images"
    assert body["submit_url"].endswith("/submit")
    assert client.post("/api/jobs/" + body["job"]["job_id"] + "/submit").status_code == 400
    assert client.post("/api/jobs", json={"job_type": "flycam"}).status_code == 400
    assert client.get("/api/jobs?created_by=me").json()["total"] >= 1


def test_delete_permission(client):
    login(client, make_user())
    job_id = client.post("/api/jobs", json={"job_type": "uav"}).json()["job"]["job_id"]
    login(client, make_user())
    assert client.get(f"/api/jobs/{job_id}").status_code == 200
    assert client.delete(f"/api/jobs/{job_id}").status_code == 403
    login(client, make_user(admin=True))
    assert client.delete(f"/api/jobs/{job_id}").status_code == 204
    assert client.get(f"/api/jobs/{job_id}").status_code == 404
