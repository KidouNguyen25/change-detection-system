import time
import uuid

import psycopg
import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient

from cds.app import create_app
from cds.db import connect, init_db

PASSWORD = "mat-khau-dai-du-12"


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


def make_user():
    name = "t" + uuid.uuid4().hex[:10]
    with connect() as conn:
        conn.execute("INSERT INTO users (username, password_hash, display_name, role) VALUES (%s, %s, %s, %s)",
                     (name, PasswordHasher().hash(PASSWORD), name, "user"))
    return name


def login(client, name, password=PASSWORD):
    return client.post("/api/auth/login", json={"username": name, "password": password})


class TestRateLimit:
    """Test login rate limiting (NFR-19: 5 failed attempts in 15 minutes per username and IP)"""

    def test_login_rate_limit_exceeded(self, client):
        name = make_user()
        wrong_password = "sai-mat-khau-day-du-12"

        # 4 failed attempts should succeed (return 401)
        for _ in range(4):
            r = login(client, name, wrong_password)
            assert r.status_code == 401
            assert "Sai tên đăng nhập" in r.json()["error"]

        # 5th failed attempt should be rate limited (429)
        r = login(client, name, wrong_password)
        assert r.status_code == 429
        assert "Quá nhiều lần đăng nhập sai" in r.json()["error"]

    def test_login_rate_limit_resets_after_window(self, client):
        """Test that rate limit would reset after 15 minutes (we test by cleaning up)"""
        name = make_user()
        wrong_password = "sai-mat-khau-day-du-12"

        # Trigger rate limit
        for _ in range(5):
            login(client, name, wrong_password)

        # Clean up login_attempts for this user
        with connect() as conn:
            conn.execute("DELETE FROM login_attempts WHERE username = %s", (name,))

        # Should be able to attempt again
        r = login(client, name, wrong_password)
        assert r.status_code == 401  # Back to normal 401, not 429

    def test_login_rate_limit_per_username_and_ip(self, client):
        """Rate limit should be per username AND IP combination"""
        name1 = make_user()
        name2 = make_user()
        wrong_password = "sai-mat-khau-day-du-12"

        # Exhaust rate limit for name1
        for _ in range(5):
            login(client, name1, wrong_password)

        # name2 should still be able to attempt
        r = login(client, name2, wrong_password)
        assert r.status_code == 401  # Not rate limited


class TestPasswordChange:
    """Test password change endpoint"""

    def test_change_password_success(self, client):
        name = make_user()
        new_password = "mat-khau-moi-day-du-12345"

        # Login first
        login_resp = login(client, name)
        assert login_resp.status_code == 200

        # Change password
        r = client.post("/api/auth/password/change", json={
            "current_password": PASSWORD,
            "new_password": new_password
        })
        assert r.status_code == 200
        assert r.json()["message"] == "Đổi mật khẩu thành công. Vui lòng đăng nhập lại."

        # Old password should no longer work
        r = login(client, name, PASSWORD)
        assert r.status_code == 401

        # New password should work
        r = login(client, name, new_password)
        assert r.status_code == 200

    def test_change_password_wrong_current(self, client):
        name = make_user()

        login(client, name)
        r = client.post("/api/auth/password/change", json={
            "current_password": "sai-mat-khau-day-du-12",
            "new_password": "mat-khau-moi-day-du-12345"
        })
        assert r.status_code == 401
        assert "Mật khẩu hiện tại không đúng" in r.json()["error"]

    def test_change_password_too_short(self, client):
        name = make_user()

        login(client, name)
        r = client.post("/api/auth/password/change", json={
            "current_password": PASSWORD,
            "new_password": "ngan"
        })
        assert r.status_code == 400
        assert "ít nhất 12 ký tự" in r.json()["error"]

    def test_change_password_same_as_current(self, client):
        name = make_user()

        login(client, name)
        r = client.post("/api/auth/password/change", json={
            "current_password": PASSWORD,
            "new_password": PASSWORD
        })
        assert r.status_code == 400
        assert "phải khác mật khẩu hiện tại" in r.json()["error"]

    def test_change_password_invalidates_sessions(self, client):
        name = make_user()
        new_password = "mat-khau-moi-day-du-12345"

        # Login and get cookie
        login_resp = login(client, name)
        assert login_resp.status_code == 200
        cookie = login_resp.cookies.get("cds_session")
        assert cookie

        # Change password
        r = client.post("/api/auth/password/change", json={
            "current_password": PASSWORD,
            "new_password": new_password
        })
        assert r.status_code == 200

        # Old cookie should be invalid
        r = client.get("/api/auth/me", cookies={"cds_session": cookie})
        assert r.status_code == 401

    def test_change_password_requires_auth(self, client):
        """Should require valid session (not API key)"""
        name = make_user()
        login(client, name)

        # Create API key
        key_resp = client.post("/api/keys", json={"name": "test"})
        secret = key_resp.json()["secret"]

        # Try to use API key for password change
        r = client.post("/api/auth/password/change",
                        headers={"Authorization": f"Bearer {secret}"},
                        json={"current_password": PASSWORD, "new_password": "moi-day-du-12345"})
        assert r.status_code == 403
        assert "Khóa API không được dùng" in r.json()["error"]

    def test_change_password_min_length_12(self, client):
        """Test minimum 12 characters for new password"""
        name = make_user()

        login(client, name)

        # Exactly 12 chars should work
        r = client.post("/api/auth/password/change", json={
            "current_password": PASSWORD,
            "new_password": "a" * 12
        })
        assert r.status_code == 200

        # 11 chars should fail
        name2 = make_user()
        login(client, name2)
        r = client.post("/api/auth/password/change", json={
            "current_password": PASSWORD,
            "new_password": "a" * 11
        })
        assert r.status_code == 400