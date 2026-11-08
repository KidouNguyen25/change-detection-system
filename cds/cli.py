import argparse
import getpass
import os
import sys

import psycopg
from argon2 import PasswordHasher

from .db import connect, init_db


def create_user(args):
    password = getpass.getpass("Mật khẩu: ")
    if not password or password != getpass.getpass("Nhập lại mật khẩu: "):
        sys.exit("Mật khẩu rỗng hoặc không khớp.")
    init_db()
    try:
        with connect() as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash, display_name, role) VALUES (%s, %s, %s, %s)",
                (args.username, PasswordHasher().hash(password), args.name or args.username,
                 "admin" if args.admin else "user"))
    except psycopg.errors.UniqueViolation:
        sys.exit("Tên đăng nhập đã tồn tại.")
    print("Đã tạo tài khoản", args.username)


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
    s.set_defaults(func=create_user)

    s = sub.add_parser("init-db", help="tạo bảng")
    s.set_defaults(func=lambda a: init_db())

    args = p.parse_args()
    args.func(args)
