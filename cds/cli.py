import argparse
import getpass
import os
import sys
from uuid import UUID

import psycopg
from argon2 import PasswordHasher

from .db import connect, init_db


def load_env_file(path=".env"):
    """Nạp KEY=VALUE từ .env, stdlib only, không đè biến đã có trong môi trường."""
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.readlines()
    except OSError:
        return
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key and key not in os.environ:
            os.environ[key] = value


def create_user(args):
    if getattr(args, "password_env", None):
        password = os.environ.get(args.password_env)
        if not password:
            sys.exit(f"Biến môi trường '{args.password_env}' rỗng hoặc không tồn tại.")
    else:
        password = getpass.getpass("Mật khẩu: ")
        if not password or password != getpass.getpass("Nhập lại mật khẩu: "):
            sys.exit("Mật khẩu rỗng hoặc không khớp.")
    init_db()
    try:
        with connect() as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash, display_name, role) VALUES (%s, %s, %s, %s)",
                (
                    args.username,
                    PasswordHasher().hash(password),
                    args.name or args.username,
                    "admin" if args.admin else "user",
                ),
            )
    except psycopg.errors.UniqueViolation:
        sys.exit("Tên đăng nhập đã tồn tại.")
    print("Đã tạo tài khoản", args.username)


def key_owner(conn, username):
    u = conn.execute("SELECT id FROM users WHERE lower(username) = lower(%s)", (username,)).fetchone()
    if not u:
        sys.exit("Không có tài khoản này.")
    return u["id"]


def key_create(args):
    from fastapi import HTTPException
    from pydantic import ValidationError

    from .app import KeyCreate, create_key

    try:
        body = KeyCreate(name=args.name, expires_in_days=args.days)
    except ValidationError:
        sys.exit("Tên khóa dài 1 đến 60 ký tự, số ngày từ 1 đến 365.")
    init_db()
    try:
        with connect() as conn:
            _, secret = create_key(conn, key_owner(conn, args.username), body.name, body.expires_in_days)
    except HTTPException as e:
        sys.exit(e.detail)
    print("Hãy lưu khóa này ngay, hệ thống không hiển thị lại.", file=sys.stderr)
    print(secret)


def key_list(args):
    from .app import iso, list_keys

    init_db()
    with connect() as conn:
        for k in list_keys(conn, key_owner(conn, args.username)):
            print(k["id"], k["prefix"], iso(k["expires_at"]) or "-", iso(k["last_used_at"]) or "-", k["name"], sep="\t")


def key_revoke(args):
    init_db()
    with connect() as conn:
        done = conn.execute(
            "UPDATE api_keys SET revoked_at = now() WHERE id = %s AND revoked_at IS NULL RETURNING id", (args.key_id,)
        ).fetchone()
    if not done:
        sys.exit("Không tìm thấy khóa.")
    print("Đã thu hồi khóa", args.key_id)


def init_db_cmd(args):
    target = init_db()
    print(f"Đã khởi tạo CSDL: {target}")


def serve(args):
    import uvicorn

    os.environ["CDS_ROLE"] = args.role
    uvicorn.run("cds.app:create_app", factory=True, host=args.host, port=args.port)


def main():
    p = argparse.ArgumentParser(prog="cds")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("serve", help="chạy máy chủ")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8765)
    s.add_argument("--role", choices=["all", "api", "worker"], default="all")
    s.set_defaults(func=serve)

    s = sub.add_parser("create-user", help="tạo tài khoản")
    s.add_argument("username")
    s.add_argument("--name", default="")
    s.add_argument("--admin", action="store_true")
    s.add_argument("--password-env", default="", help="Đọc mật khẩu từ biến môi trường")
    s.set_defaults(func=create_user)

    s = sub.add_parser("key", help="quản lý khóa API")
    ks = s.add_subparsers(dest="action", required=True)

    k = ks.add_parser("create", help="tạo khóa, in mã một lần")
    k.add_argument("username")
    k.add_argument("--name", required=True)
    k.add_argument("--days", type=int)
    k.set_defaults(func=key_create)

    k = ks.add_parser("list", help="liệt kê khóa của một tài khoản")
    k.add_argument("username")
    k.set_defaults(func=key_list)

    k = ks.add_parser("revoke", help="thu hồi khóa")
    k.add_argument("key_id", type=UUID)
    k.set_defaults(func=key_revoke)

    s = sub.add_parser("init-db", help="tạo bảng")
    s.set_defaults(func=init_db_cmd)

    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    args = p.parse_args()
    load_env_file()
    args.func(args)


if __name__ == "__main__":
    main()
