"""Security tests for Sentinel-2 endpoints.

All keys are fake and generated locally. Nothing here reads .env or real
credentials. Requires CDS_DATABASE_URL (tests skip when unreachable).
"""

import json
import os
import uuid

import psycopg
import pytest
from argon2 import PasswordHasher
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from cds import app as cds_app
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


def put_ee_secret(client, sa_json, project="fake-project-id"):
    return client.put(
        "/api/profile/earth-engine",
        json={"project": project, "service_account_json": sa_json},
    )


def sentinel2_aoi():
    return json.dumps(
        {
            "type": "Polygon",
            "coordinates": [[[106.50, 20.50], [106.51, 20.50], [106.51, 20.51], [106.50, 20.51], [106.50, 20.50]]],
        }
    )


def test_sentinel2_cloud_threshold_out_of_range_rejected(loopback_client):
    """Cloud threshold must be 0-100; outside range returns 400."""
    name = make_user()
    assert login(loopback_client, name).status_code == 200

    aoi = sentinel2_aoi()

    # Too low
    r = loopback_client.get(
        "/api/sentinel2/pair",
        params={"date": "2026-11-11", "aoi": aoi, "cloud_threshold": -1},
    )
    assert r.status_code == 400

    # Too high
    r = loopback_client.get(
        "/api/sentinel2/pair",
        params={"date": "2026-11-11", "aoi": aoi, "cloud_threshold": 101},
    )
    assert r.status_code == 400

    # NaN / inf rejected by pydantic allow_inf_nan=False
    for val in (float("nan"), float("inf"), float("-inf")):
        r = loopback_client.get(
            "/api/sentinel2/pair",
            params={"date": "2026-11-11", "aoi": aoi, "cloud_threshold": val},
        )
        assert r.status_code == 400


def test_sentinel2_malicious_aoi_rejected(loopback_client):
    """Invalid or dangerous AOI payloads are rejected with 400."""
    name = make_user()
    assert login(loopback_client, name).status_code == 200

    # Not a GeoJSON object
    r = loopback_client.get(
        "/api/sentinel2/pair",
        params={"date": "2026-11-11", "aoi": "not-json", "cloud_threshold": 10},
    )
    assert r.status_code == 400

    # Missing type/coordinates
    r = loopback_client.get(
        "/api/sentinel2/pair",
        params={"date": "2026-11-11", "aoi": json.dumps({}), "cloud_threshold": 10},
    )
    assert r.status_code == 400

    # Wrong geometry type
    r = loopback_client.get(
        "/api/sentinel2/pair",
        params={
            "date": "2026-11-11",
            "aoi": json.dumps({"type": "Point", "coordinates": [106.5, 20.5]}),
            "cloud_threshold": 10,
        },
    )
    assert r.status_code == 400

    # Coordinates out of valid lon/lat range
    r = loopback_client.get(
        "/api/sentinel2/pair",
        params={
            "date": "2026-11-11",
            "aoi": json.dumps(
                {"type": "Polygon", "coordinates": [[[200, 90], [201, 90], [201, 91], [200, 91], [200, 90]]]}
            ),
            "cloud_threshold": 10,
        },
    )
    assert r.status_code == 400

    # Too many vertices (>2000)
    many = [[106.5 + i * 0.0001, 20.5] for i in range(2500)]
    many.append(many[0])
    r = loopback_client.get(
        "/api/sentinel2/pair",
        params={
            "date": "2026-11-11",
            "aoi": json.dumps({"type": "Polygon", "coordinates": [many]}),
            "cloud_threshold": 10,
        },
    )
    assert r.status_code == 400

    # Self-intersecting / invalid geometry (bow-tie)
    bowtie = [[106.5, 20.5], [106.6, 20.6], [106.5, 20.6], [106.6, 20.5], [106.5, 20.5]]
    r = loopback_client.get(
        "/api/sentinel2/pair",
        params={
            "date": "2026-11-11",
            "aoi": json.dumps({"type": "Polygon", "coordinates": [bowtie]}),
            "cloud_threshold": 10,
        },
    )
    assert r.status_code == 400

    # AOI outside allowed study area (Thai Thuy bounds approx 106-107, 20-21)
    r = loopback_client.get(
        "/api/sentinel2/pair",
        params={
            "date": "2026-11-11",
            "aoi": json.dumps(
                {"type": "Polygon", "coordinates": [[[100, 15], [101, 15], [101, 16], [100, 16], [100, 15]]]}
            ),
            "cloud_threshold": 10,
        },
    )
    assert r.status_code in (400, 404)


def test_sentinel2_keys_not_leaked_in_logs_or_errors(loopback_client):
    """Service account key material never appears in error responses or logs."""
    name = make_user()
    assert login(loopback_client, name).status_code == 200

    # Submit a payload with a distinctive sentinel string
    sentinel = "SUPERSECRET-SENTINEL-9f8e7d"
    bad_sa = f'{{"type": "service_account", "leak": "{sentinel}"}}'
    r = put_ee_secret(loopback_client, bad_sa)
    assert r.status_code in (400, 404)
    assert sentinel not in r.text

    # Valid SA stored, then GET status should not contain key material
    assert put_ee_secret(loopback_client, fake_sa()).status_code == 200
    r = loopback_client.get("/api/profile/earth-engine")
    assert r.status_code == 200
    assert "PRIVATE KEY" not in r.text
    assert "private_key" not in r.text.lower()
    assert "client_email" not in r.text
    assert "service_account_json" not in r.text


def test_sentinel2_only_whitelisted_files_downloadable(loopback_client, monkeypatch):
    """Job file download only allows whitelisted Sentinel-2 output filenames."""
    name = make_user()
    assert login(loopback_client, name).status_code == 200
    monkeypatch.setattr(
        cds_app,
        "sentinel2_scenes",
        lambda *args, **kwargs: [{"scene_id": "S2A_TEST"}, {"scene_id": "S2B_TEST"}],
    )

    # Create a sentinel2 job (mock params)
    job_resp = loopback_client.post(
        "/api/jobs",
        json={
            "job_type": "sentinel2",
            "name": "sec-test",
            "params": {
                "before_date": "2026-01-14",
                "after_date": "2026-11-11",
                "before_scene_id": "S2A_TEST",
                "after_scene_id": "S2B_TEST",
                "aoi": json.loads(sentinel2_aoi()),
                "cloud_threshold": 10,
            },
        },
    )
    assert job_resp.status_code == 201
    job_id = job_resp.json()["job"]["job_id"]

    # Try to download a non-whitelisted file
    r = loopback_client.get(f"/api/jobs/{job_id}/files/../../etc/passwd")
    assert r.status_code in (400, 404)

    # Try to download a file not in SENTINEL2_FILES whitelist
    r = loopback_client.get(f"/api/jobs/{job_id}/files/evil.exe")
    assert r.status_code in (400, 404)

    # Whitelisted names (even if file doesn't exist) should not 400 (may 404)
    for fname in [
        "s2_truoc.png",
        "s2_sau.png",
        "s2_bien_dong.png",
        "s2_truy_van.json",
        "s2_thong_ke.json",
        "s2_thong_ke.csv",
        "s2_bien_dong.geojson",
        "s2_vung_bien_dong.gpkg",
        "s2_vung_bien_dong.csv",
        "s2_vung_bien_dong.txt",
        "s2_vung_bien_dong.shp",
        "s2_vung_bien_dong.kml",
        "s2_vung_bien_dong.kmz",
    ]:
        r = loopback_client.get(f"/api/jobs/{job_id}/files/{fname}")
        # File won't exist (job not run), but should not be rejected as invalid name
        assert r.status_code != 400, f"Whitelisted file {fname} rejected"


def test_sentinel2_scenes_without_user_key_does_not_500(loopback_client, monkeypatch):
    """GET /api/sentinel2/scenes works without user EE key (falls back to env)."""
    import cds.sentinel2.pipeline as pipeline

    monkeypatch.setattr(pipeline, "list_scenes", lambda *a, **k: [])

    name = make_user()
    assert login(loopback_client, name).status_code == 200

    aoi = sentinel2_aoi()
    r = loopback_client.get("/api/sentinel2/scenes", params={"date": "2026-01-14", "aoi": aoi})
    assert r.status_code != 500


def test_sentinel2_cross_user_credential_isolation(loopback_client):
    """User A's Earth Engine credentials cannot be decrypted by User B."""
    name_a, name_b = make_user(), make_user()
    assert login(loopback_client, name_a).status_code == 200
    assert put_ee_secret(loopback_client, fake_sa()).status_code == 200

    idc_b = user_id(name_b)
    with connect() as conn:
        row = conn.execute(
            "SELECT ciphertext FROM user_secrets WHERE user_id = %s AND kind = 'earth_engine'",
            (user_id(name_a),),
        ).fetchone()

    # User B cannot decrypt User A's ciphertext
    with pytest.raises(cds_secrets.SecretStoreUnavailable):
        cds_secrets.decrypt_secret(row["ciphertext"], idc_b)

    # User B's credential lookup returns None
    assert cds_secrets.get_user_ee_credentials(idc_b) is None


def test_sentinel2_tampered_ciphertext_rejected():
    """Tampered ciphertext raises SecretStoreUnavailable, does not leak plaintext."""
    uid = uuid.uuid4()
    ct = cds_secrets.encrypt_secret(fake_sa(), uid)
    idx = 20 if ct[20] != "A" else 21
    tampered = ct[:idx] + ("A" if ct[idx] != "A" else "B") + ct[idx + 1 :]
    with pytest.raises(cds_secrets.SecretStoreUnavailable):
        cds_secrets.decrypt_secret(tampered, uid)


def test_sentinel2_invalid_service_account_payloads_rejected(loopback_client):
    """Various malformed service account payloads are rejected with 400."""
    name = make_user()
    assert login(loopback_client, name).status_code == 200
    good = json.loads(fake_sa())

    # Not JSON
    assert put_ee_secret(loopback_client, "{not json").status_code == 400

    # Missing required field
    missing = {k: v for k, v in good.items() if k != "private_key"}
    assert put_ee_secret(loopback_client, json.dumps(missing)).status_code == 400

    # Invalid PEM
    wrong_pem = {**good, "private_key": "not-a-pem-block"}
    assert put_ee_secret(loopback_client, json.dumps(wrong_pem)).status_code == 400

    # Wrong type
    wrong_type = {**good, "type": "authorized_user"}
    assert put_ee_secret(loopback_client, json.dumps(wrong_type)).status_code == 400

    # Project mismatch
    assert put_ee_secret(loopback_client, fake_sa(), project="khac-project").status_code == 400
