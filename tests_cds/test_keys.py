import hashlib
import uuid

import psycopg
import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient

from cds.app import create_app
from cds.db import connect, init_db

PASSWORD = "mat-khau-thu"
MANAGE_ERROR = "Khóa API không được dùng để quản lý khóa."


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


@pytest.fixture
def anon(client):
    """Cùng ứng dụng nhưng không có cookie, để chứng minh khóa API tự đủ."""
    return TestClient(client.app)


def make_user(admin=False):
    name = "t" + uuid.uuid4().hex[:10]
    with connect() as conn:
        conn.execute("INSERT INTO users (username, password_hash, display_name, role) VALUES (%s, %s, %s, %s)",
                     (name, PasswordHasher().hash(PASSWORD), name, "admin" if admin else "user"))
    return name


def login(client, name):
    r = client.post("/api/auth/login", json={"username": name, "password": PASSWORD})
    assert r.status_code == 200
    return r


def new_key(client, name="Tập lệnh", days=None):
    r = client.post("/api/keys", json={"name": name, "expires_in_days": days})
    assert r.status_code == 201, r.text
    return r.json()


def bearer(secret):
    return {"Authorization": f"Bearer {secret}"}


def key_row(key_id):
    with connect() as conn:
        return conn.execute("SELECT * FROM api_keys WHERE id = %s", (key_id,)).fetchone()


def test_create_and_list(client):
    login(client, make_user())
    body = new_key(client, "Máy trạm", days=30)
    key, secret = body["key"], body["secret"]
    assert secret.startswith("cds_") and len(secret) == 44
    assert key["name"] == "Máy trạm"
    assert key["prefix"] == secret[:12]
    assert key["expires_at"] and key["last_used_at"] is None
    assert set(key) == {"id", "name", "prefix", "created_at", "expires_at", "last_used_at"}

    items = client.get("/api/keys").json()["items"]
    assert [i["id"] for i in items] == [key["id"]]
    assert secret not in client.get("/api/keys").text

    assert client.post("/api/keys", json={"name": ""}).status_code == 400
    assert client.post("/api/keys", json={"name": "x" * 61}).status_code == 400
    assert client.post("/api/keys", json={"name": "a", "expires_in_days": 0}).status_code == 400
    assert client.post("/api/keys", json={"name": "a", "expires_in_days": 366}).status_code == 400
    assert new_key(client, "Không hạn")["key"]["expires_at"] is None


def test_bearer_works_without_cookie(client, anon):
    name = make_user()
    login(client, name)
    secret = new_key(client)["secret"]

    assert anon.get("/api/jobs").status_code == 401
    assert anon.get("/api/jobs", headers=bearer(secret)).status_code == 200
    assert anon.get("/api/auth/me", headers=bearer(secret)).json()["username"] == name

    # Có Authorization thì không có cookie nào được dùng, nên bỏ qua kiểm tra Origin.
    r = anon.post("/api/jobs", json={"job_type": "uav"},
                  headers={**bearer(secret), "Origin": "http://noi-khac.example"})
    assert r.status_code == 201
    assert r.json()["job"]["created_by"]["username"] == name
    # Yêu cầu bằng cookie vẫn bị kiểm tra Origin.
    r = client.post("/api/jobs", json={"job_type": "uav"}, headers={"Origin": "http://noi-khac.example"})
    assert r.status_code == 403


def test_bearer_keeps_access_rules(client, anon):
    login(client, make_user())
    job_id = client.post("/api/jobs", json={"job_type": "uav"}).json()["job"]["job_id"]
    login(client, make_user())
    other = new_key(client)["secret"]
    assert anon.get(f"/api/jobs/{job_id}", headers=bearer(other)).status_code == 200
    assert anon.delete(f"/api/jobs/{job_id}", headers=bearer(other)).status_code == 403


def test_bearer_cannot_manage_keys(client, anon):
    login(client, make_user())
    body = new_key(client)
    headers = bearer(body["secret"])
    for r in (anon.get("/api/keys", headers=headers),
              anon.post("/api/keys", json={"name": "con"}, headers=headers),
              anon.delete(f"/api/keys/{body['key']['id']}", headers=headers),
              # kể cả khi trình duyệt còn cookie hợp lệ
              client.get("/api/keys", headers=headers)):
        assert r.status_code == 403
        assert r.json() == {"error": MANAGE_ERROR}
    assert len(client.get("/api/keys").json()["items"]) == 1


def test_bad_bearer_does_not_fall_back_to_cookie(client):
    login(client, make_user())
    assert client.get("/api/auth/me").status_code == 200
    for value in ("Bearer cds_" + "x" * 40, "Bearer khong-phai-khoa", "Basic abc", "Bearer"):
        r = client.get("/api/auth/me", headers={"Authorization": value})
        assert r.status_code == 401
        assert r.json()["error"]


def test_revoked_key_rejected(client, anon):
    login(client, make_user())
    body = new_key(client)
    key_id, headers = body["key"]["id"], bearer(body["secret"])
    assert anon.get("/api/jobs", headers=headers).status_code == 200

    assert client.delete(f"/api/keys/{key_id}").status_code == 204
    assert anon.get("/api/jobs", headers=headers).status_code == 401
    assert client.get("/api/keys").json()["items"] == []
    assert client.delete(f"/api/keys/{key_id}").status_code == 404
    assert client.delete(f"/api/keys/{uuid.uuid4()}").status_code == 404


def test_expired_key_rejected(client, anon):
    login(client, make_user())
    body = new_key(client, days=1)
    headers = bearer(body["secret"])
    assert anon.get("/api/jobs", headers=headers).status_code == 200
    with connect() as conn:
        conn.execute("UPDATE api_keys SET expires_at = now() - interval '1 minute' WHERE id = %s",
                     (body["key"]["id"],))
    assert anon.get("/api/jobs", headers=headers).status_code == 401


def test_inactive_user_rejected(client, anon):
    name = make_user()
    login(client, name)
    headers = bearer(new_key(client)["secret"])
    assert anon.get("/api/jobs", headers=headers).status_code == 200
    with connect() as conn:
        conn.execute("UPDATE users SET is_active = false WHERE username = %s", (name,))
    assert anon.get("/api/jobs", headers=headers).status_code == 401


def test_secret_not_stored(client):
    login(client, make_user())
    body = new_key(client)
    secret = body["secret"]
    row = key_row(body["key"]["id"])
    assert row["key_hash"] == hashlib.sha256(secret.encode()).hexdigest()
    assert row["prefix"] == secret[:12]
    assert secret not in " ".join(str(v) for v in row.values())


def test_last_used_written_at_most_once_a_minute(client, anon):
    login(client, make_user())
    body = new_key(client)
    key_id, headers = body["key"]["id"], bearer(body["secret"])
    assert key_row(key_id)["last_used_at"] is None

    anon.get("/api/jobs", headers=headers)
    first = key_row(key_id)["last_used_at"]
    assert first is not None
    anon.get("/api/jobs", headers=headers)
    assert key_row(key_id)["last_used_at"] == first

    with connect() as conn:
        conn.execute("UPDATE api_keys SET last_used_at = now() - interval '2 minutes' WHERE id = %s", (key_id,))
    anon.get("/api/jobs", headers=headers)
    assert key_row(key_id)["last_used_at"] > first
    assert client.get("/api/keys").json()["items"][0]["last_used_at"] is not None


def test_max_active_keys(client):
    login(client, make_user())
    ids = [new_key(client, f"k{i}")["key"]["id"] for i in range(10)]
    r = client.post("/api/keys", json={"name": "thừa"})
    assert r.status_code == 409
    assert r.json()["error"]
    assert client.delete(f"/api/keys/{ids[0]}").status_code == 204
    new_key(client, "thay thế")


def test_revoke_permission(client):
    owner = make_user()
    login(client, owner)
    key_id = new_key(client)["key"]["id"]
    login(client, make_user())
    assert client.delete(f"/api/keys/{key_id}").status_code == 403
    assert client.get("/api/keys").json()["items"] == []
    login(client, make_user(admin=True))
    assert client.delete(f"/api/keys/{key_id}").status_code == 204
