"""Kiểm thử giao diện dòng lệnh cds (cli)."""

from types import SimpleNamespace

import pytest
from argon2 import PasswordHasher

from cds.cli import create_user, init_db_cmd
from cds.db import connect


def test_init_db_cmd(capsys):
    init_db_cmd(None)
    out = capsys.readouterr().out
    assert "Đã khởi tạo CSDL:" in out
    assert "/" in out


def test_create_user_with_password_env(monkeypatch):
    monkeypatch.setenv("CDS_TEST_PW", "SecretPass123!")
    username = "test_cli_env_user"
    args = SimpleNamespace(username=username, name="Test User", admin=True, password_env="CDS_TEST_PW")

    # Dọn dẹp trước khi chạy
    with connect() as conn:
        conn.execute("DELETE FROM users WHERE username = %s", (username,))

    try:
        create_user(args)
        with connect() as conn:
            u = conn.execute("SELECT * FROM users WHERE username = %s", (username,)).fetchone()
            assert u is not None
            assert u["display_name"] == "Test User"
            assert u["role"] == "admin"
            PasswordHasher().verify(u["password_hash"], "SecretPass123!")
    finally:
        with connect() as conn:
            conn.execute("DELETE FROM users WHERE username = %s", (username,))


def test_create_user_with_missing_password_env(monkeypatch):
    monkeypatch.delenv("NONEXISTENT_PW_VAR", raising=False)
    args = SimpleNamespace(username="user_fail", name="", admin=False, password_env="NONEXISTENT_PW_VAR")

    with pytest.raises(SystemExit) as exc_info:
        create_user(args)
    assert "rỗng hoặc không tồn tại" in str(exc_info.value)


def test_create_user_with_empty_password_env(monkeypatch):
    monkeypatch.setenv("EMPTY_PW_VAR", "")
    args = SimpleNamespace(username="user_fail2", name="", admin=False, password_env="EMPTY_PW_VAR")

    with pytest.raises(SystemExit) as exc_info:
        create_user(args)
    assert "rỗng hoặc không tồn tại" in str(exc_info.value)


def test_cli_prints_vietnamese_on_cp1252_console():
    import os
    import subprocess
    import sys

    env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
    r = subprocess.run([sys.executable, "-m", "cds.cli", "--help"], env=env, capture_output=True)
    assert r.returncode == 0, r.stderr.decode(errors="replace")
