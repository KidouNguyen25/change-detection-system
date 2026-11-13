"""Security tests for per-user Earth Engine secret storage.

All keys are fake and generated locally. Nothing here reads .env or real
credentials. Requires CDS_DATABASE_URL (tests skip when unreachable).
"""

import json
import os
import re
import uuid

import psycopg
import pytest
from argon2 import PasswordHasher
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from cds import secrets as cds_secrets
from cds.app import create_app
from cds.db import connect, init_db

PASSWORD = "mat-khau-thu"
FAKE_MASTER_KEY = Fernet.generate_key().decode()

LOOPBACK = dict(base_url="http://localhost", client=("127.0.0.1", 50000))
HTTPS_REMOTE = dict(base_url="https://cds.example.test", client=("203.0.113.7", 50000))
HTTP_REMOTE = dict(base_url="http://cds.example.test", client=("203.0.113.7", 50000))
HTTP_DEFAULT = dict()  # TestClient default: client "testclient", host "testserver"


def fake_sa(project="fake-project-id", key_id="deadbeef" * 4):
    return json.dumps(
        {
            "type": "service_account",
            "project_id": project,
            "private_key_id": key_id,
            "private_key": (
                "-----BEGIN PRIVATE KEY-----\nFAKEFAKEFAKEfake-key-body-not-a-real-key\n-----END PRIVATE KEY-----\n"
            ),
            "client_email": f"fake-{key_id[:8]}@fake-project-id.iam.gserviceaccount.com",
        },
        separators=(",", ":"),
    )


@pytest.fixture(scope="module", autouse=True)
def _env(tmp_path_factory):
    os.environ["CDS_ROLE"] = "api"
    os.environ["CDS_DATA_DIR"] = str(tmp_path_factory.mktemp("data"))
    os.environ["CDS_SECRETS_KEY"] = FAKE_MASTER_KEY
    try:
        init_db()
    except psycopg.Error:
        pytest.skip("Không kết nối được CDS_DATABASE_URL")


@pytest.fixture()
def loopback_client():
    with TestClient(create_app(), **LOOPBACK) as c:
        yield c


def make_user(admin=False):
    name = "t" + uuid.uuid4().hex[:10]
    with connect() as conn:
        conn.execute(
            "INSERT INTO users (username, password_hash, display_name, role) VALUES (%s, %s, %s, %s)",
            (name, PasswordHasher().hash(PASSWORD), name, "admin" if admin else "user"),
        )
    return name


def user_id(name):
    with connect() as conn:
        row = conn.execute("SELECT id FROM users WHERE username = %s", (name,)).fetchone()
    return row["id"] if row else None


def login(client, name):
    return client.post("/api/auth/login", json={"username": name, "password": PASSWORD})


def put_secret(client, sa_json, project="fake-project-id"):
    return client.put(
        "/api/profile/earth-engine",
        json={"project": project, "service_account_json": sa_json},
    )


def test_put_rejected_over_remote_http(monkeypatch):
    monkeypatch.delenv("CDS_ALLOW_INSECURE_SECRETS", raising=False)
    name = make_user()
    with TestClient(create_app(), **HTTP_REMOTE) as c:
        assert login(c, name).status_code == 200
        r = put_secret(c, fake_sa())
        assert r.status_code == 400
    with TestClient(create_app(), **HTTP_DEFAULT) as c:
        assert login(c, name).status_code == 200
        r = put_secret(c, fake_sa())
        assert r.status_code == 400
    with connect() as conn:
        row = conn.execute(
            "SELECT id FROM user_secrets WHERE user_id = %s AND kind = 'earth_engine'",
            (user_id(name),),
        ).fetchone()
    assert row is None


def test_put_allowed_over_remote_http_when_insecure_flag_enabled(monkeypatch):
    monkeypatch.setenv("CDS_ALLOW_INSECURE_SECRETS", "1")
    name = make_user()
    with TestClient(create_app(), **HTTP_REMOTE) as c:
        assert login(c, name).status_code == 200
        assert put_secret(c, fake_sa()).status_code == 200


def test_put_ok_loopback_and_get_status_only(loopback_client):
    name = make_user()
    assert login(loopback_client, name).status_code == 200
    r = put_secret(loopback_client, fake_sa())
    assert r.status_code == 200

    r = loopback_client.get("/api/profile/earth-engine")
    assert r.status_code == 200
    body = r.json()
    assert set(body) <= {"configured", "fingerprint", "project", "unreadable"}
    assert body["configured"] is True
    assert body["unreadable"] is False
    assert body["project"] == "fake-project-id"
    assert re.fullmatch(r"[0-9a-f]{16}", body["fingerprint"])
    assert "PRIVATE KEY" not in r.text
    assert "service_account_json" not in r.text


def test_put_ok_over_https_remote():
    name = make_user()
    with TestClient(create_app(), **HTTPS_REMOTE) as c:
        assert login(c, name).status_code == 200
        assert put_secret(c, fake_sa()).status_code == 200


def test_put_without_master_key_returns_503(monkeypatch, loopback_client):
    monkeypatch.delenv("CDS_SECRETS_KEY", raising=False)
    name = make_user()
    assert login(loopback_client, name).status_code == 200
    r = put_secret(loopback_client, fake_sa())
    assert r.status_code == 503
    with connect() as conn:
        row = conn.execute(
            "SELECT id FROM user_secrets WHERE user_id = %s AND kind = 'earth_engine'",
            (user_id(name),),
        ).fetchone()
    assert row is None


def test_ciphertext_contains_no_plaintext(loopback_client):
    name = make_user()
    assert login(loopback_client, name).status_code == 200
    sa = fake_sa(key_id="sentinel-key-id-1234")
    assert put_secret(loopback_client, sa).status_code == 200
    with connect() as conn:
        row = conn.execute(
            "SELECT ciphertext FROM user_secrets WHERE user_id = %s AND kind = 'earth_engine'",
            (user_id(name),),
        ).fetchone()
    ct = row["ciphertext"]
    for sentinel in ("PRIVATE KEY", "sentinel-key-id-1234", "client_email", "fake-project-id"):
        assert sentinel not in ct
    # Và giải mã đúng người dùng thì trả lại JSON gốc
    assert cds_secrets.decrypt_secret(ct, user_id(name)) == sa


def test_error_response_does_not_reflect_submitted_secret(loopback_client):
    name = make_user()
    assert login(loopback_client, name).status_code == 200
    sentinel = "SUPERSECRET-SENTINEL-9f8e7d"
    r = put_secret(loopback_client, f'{{"type": "service_account", "leak": "{sentinel}"}}')
    assert r.status_code == 400
    assert sentinel not in r.text


def test_cross_user_ciphertext_isolated(loopback_client):
    name_a, name_b = make_user(), make_user()
    assert login(loopback_client, name_a).status_code == 200
    assert put_secret(loopback_client, fake_sa()).status_code == 200
    idc_b = user_id(name_b)
    with connect() as conn:
        row = conn.execute(
            "SELECT ciphertext FROM user_secrets WHERE user_id = %s AND kind = 'earth_engine'",
            (user_id(name_a),),
        ).fetchone()
    with pytest.raises(cds_secrets.SecretStoreUnavailable):
        cds_secrets.decrypt_secret(row["ciphertext"], idc_b)
    assert cds_secrets.get_user_ee_credentials(idc_b) is None


def test_invalid_payloads_rejected(loopback_client):
    name = make_user()
    assert login(loopback_client, name).status_code == 200
    good = json.loads(fake_sa())

    bad_json = "{not json at all"
    assert put_secret(loopback_client, bad_json).status_code == 400

    missing = {k: v for k, v in good.items() if k != "private_key"}
    assert put_secret(loopback_client, json.dumps(missing)).status_code == 400

    wrong_pem = {**good, "private_key": "not-a-pem-block"}
    assert put_secret(loopback_client, json.dumps(wrong_pem)).status_code == 400

    wrong_type = {**good, "type": "authorized_user"}
    assert put_secret(loopback_client, json.dumps(wrong_type)).status_code == 400

    # project trong body không khớp project_id trong JSON
    assert put_secret(loopback_client, fake_sa(), project="khac-project").status_code == 400


def test_tampered_ciphertext_raises_secreterror():
    uid = uuid.uuid4()
    ct = cds_secrets.encrypt_secret(fake_sa(), uid)
    idx = 20 if ct[20] != "A" else 21
    tampered = ct[:idx] + ("A" if ct[idx] != "A" else "B") + ct[idx + 1 :]
    with pytest.raises(cds_secrets.SecretStoreUnavailable):
        cds_secrets.decrypt_secret(tampered, uid)


def test_scenes_without_key_does_not_500(monkeypatch, loopback_client):
    import cds.sentinel2.pipeline as pipeline

    monkeypatch.setattr(pipeline, "list_scenes", lambda *a, **k: [])
    name = make_user()
    assert login(loopback_client, name).status_code == 200
    aoi = json.dumps(
        {
            "type": "Polygon",
            "coordinates": [[[106.50, 20.50], [106.51, 20.50], [106.51, 20.51], [106.50, 20.51], [106.50, 20.50]]],
        }
    )
    r = loopback_client.get("/api/sentinel2/scenes", params={"date": "2026-01-14", "aoi": aoi})
    assert r.status_code != 500


def test_unreadable_stored_credentials_marks_profile_and_raises(loopback_client, monkeypatch):
    name = make_user()
    assert login(loopback_client, name).status_code == 200
    assert put_secret(loopback_client, fake_sa()).status_code == 200

    new_master_key = Fernet.generate_key().decode()
    monkeypatch.setenv("CDS_SECRETS_KEY", new_master_key)

    r = loopback_client.get("/api/profile/earth-engine")
    assert r.status_code == 200
    data = r.json()
    assert data["configured"] is False
    assert data["unreadable"] is True
    assert data["project"] == "fake-project-id"
    assert "PRIVATE KEY" not in r.text

    uid = user_id(name)
    with pytest.raises(cds_secrets.UnreadableSecretError) as exc_info:
        cds_secrets.get_user_ee_credentials(uid)
    assert "không còn đọc được" in str(exc_info.value)
    assert "PRIVATE KEY" not in str(exc_info.value)


def test_corrupted_ciphertext_marks_profile_unreadable(loopback_client):
    name = make_user()
    assert login(loopback_client, name).status_code == 200
    assert put_secret(loopback_client, fake_sa()).status_code == 200

    uid = user_id(name)
    with connect() as conn:
        conn.execute("UPDATE user_secrets SET ciphertext = 'corrupted-data' WHERE user_id = %s", (uid,))

    r = loopback_client.get("/api/profile/earth-engine")
    assert r.status_code == 200
    data = r.json()
    assert data["configured"] is False
    assert data["unreadable"] is True
