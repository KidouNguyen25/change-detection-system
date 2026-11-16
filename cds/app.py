import hashlib
import ipaddress
import json
import logging
import math
import mimetypes
import os
import re
import secrets
import threading
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Literal
from urllib.parse import unquote, urlparse
from uuid import UUID

import psycopg
import rasterio
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Cookie, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from shapely.errors import GEOSException
from shapely.geometry import shape
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import worker
from . import secrets as cds_secrets
from .db import MIN_FREE_BYTES, connect, free_bytes, init_db, job_dir

VERSION = "1.0.12"
COOKIE = "cds_session"
SESSION_HOURS = 8
MAX_UPLOAD = 4 * 1024**3
ROLES = ("before", "after")
MAX_FLYCAM_IMAGES = 100
FLYCAM_FILE = re.compile(r"[A-Za-z0-9_-]+\.(png|json)")  # tệp kết quả flycam, đặt theo tên ảnh
FLYCAM_FILES = {f"flycam_khung_bao.{e}" for e in ("shp", "shx", "dbf", "prj", "cpg", "zip")} | {
    "flycam_khung_bao.csv",
    "flycam_khung_bao_README.txt",
    "thong_ke.json",
}
SENTINEL2_FILES = {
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
    "s2_vung_bien_dong.shx",
    "s2_vung_bien_dong.dbf",
    "s2_vung_bien_dong.prj",
    "s2_vung_bien_dong.cpg",
    "s2_vung_bien_dong.kml",
    "s2_vung_bien_dong.kmz",
}
SHP_PARTS = ("shp", "shx", "dbf", "prj", "cpg")
MEDIA_TYPES = {
    ".json": "application/json",
    ".csv": "text/csv; charset=utf-8",
    ".gpkg": "application/geopackage+sqlite3",
    ".shp": "application/x-shapefile",
    ".zip": "application/zip",
    ".geojson": "application/geo+json",
    ".kml": "application/vnd.google-earth.kml+xml",
    ".kmz": "application/vnd.google-earth.kmz",
    ".prj": "text/plain; charset=utf-8",
    ".cpg": "text/plain; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".tif": "image/tiff",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".pdf": "application/pdf",
    ".html": "text/html; charset=utf-8",
}
FILES = {f"bien_dong.{e}" for e in SHP_PARTS} | {
    "lop_bien_dong.tif",
    "ban_do_bien_dong.png",
    "ban_do_bien_dong.pdf",
    "bao_cao.html",
    "bao_cao.json",
    "dien_tich.csv",
    "danh_sach_vung.csv",
    "ket_qua.zip",
    "xem_anh_truoc.jpg",
    "xem_anh_sau.jpg",
    "xem_lop_phu.png",
}
LABELS = {
    "waiting_images": "Chờ tải ảnh",
    "submitted": "Đã ghi nhận, chờ xử lý",
    "queued": "Trong hàng đợi",
    "running": "Đang tính",
    "done": "Hoàn thành",
    "failed": "Lỗi",
}
META_KEYS = (
    "area_name",
    "province_id",
    "district_id",
    "captured_before",
    "captured_after",
    "operator_name",
    "organization",
    "note",
)

KEY_PREFIX = "cds_"
MAX_KEYS = 10
KEY_ACTIVE = "revoked_at IS NULL AND (expires_at IS NULL OR expires_at > now())"
KEY_FIELDS = "id, name, prefix, created_at, expires_at, last_used_at"

log = logging.getLogger("cds.app")

hasher = PasswordHasher()
DUMMY_HASH = hasher.hash("khong-ton-tai")

# Rate limiting constants (NFR-19): 5 failed attempts in 15 minutes per username and IP
LOGIN_MAX_ATTEMPTS = 5
LOGIN_WINDOW_MINUTES = 15


class WebFiles(StaticFiles):
    """Tệp web luôn được trình duyệt hỏi lại (ETag), để cập nhật bản mới không bị kẹt bộ nhớ đệm."""

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-cache"
        return response


def err(status: int, message: str) -> HTTPException:
    return HTTPException(status, message)


def iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# ---- Xác thực ----


def user_json(u):
    return {
        "id": str(u["id"]),
        "username": u["username"],
        "display_name": u["display_name"],
        "role": u["role"],
    }


def key_user(auth: str):
    scheme, _, secret = auth.partition(" ")
    if scheme.lower() != "bearer" or not secret.startswith(KEY_PREFIX):
        return None
    with connect() as conn:
        u = conn.execute(
            f"""SELECT u.*, k.id AS key_id,
                       (k.last_used_at IS NULL OR k.last_used_at < now() - interval '1 minute') AS stale
                FROM api_keys k JOIN users u ON u.id = k.user_id
                WHERE k.key_hash = %s AND {KEY_ACTIVE} AND u.is_active""",
            (token_hash(secret),),
        ).fetchone()
        if u:
            key_id, stale = u.pop("key_id"), u.pop("stale")
            if stale:  # ghi nhiều nhất một lần mỗi phút cho mỗi khóa
                conn.execute("UPDATE api_keys SET last_used_at = now() WHERE id = %s", (key_id,))
        return u


def current_user(request: Request, cds_session: str | None = Cookie(None)):
    auth = request.headers.get("authorization")
    if auth is not None:  # có Authorization thì chỉ xét khóa API, không quay về cookie
        u = key_user(auth)
        if u:
            return u
    elif cds_session:
        with connect() as conn:
            u = conn.execute(
                """SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id
                   WHERE s.token_hash = %s AND s.expires_at > now() AND u.is_active""",
                (token_hash(cds_session),),
            ).fetchone()
        if u:
            return u
    raise err(401, "Chưa đăng nhập hoặc phiên đã hết hạn.")


def session_user(request: Request, user=Depends(current_user)):
    if "authorization" in request.headers:
        raise err(403, "Khóa API không được dùng để quản lý khóa.")
    return user


def check_origin(request: Request):
    # Yêu cầu có Authorization không dùng cookie nên không thể bị giả mạo từ trang khác.
    if request.method in ("POST", "PUT", "DELETE") and "authorization" not in request.headers:
        origin = request.headers.get("origin")
        if origin and urlparse(origin).netloc != request.headers.get("host"):
            raise err(403, "Nguồn yêu cầu không hợp lệ.")


class Login(BaseModel):
    username: str
    password: str


api = APIRouter(prefix="/api")


@api.get("/health")
def health():
    try:
        with connect() as conn:
            counts = {
                r["status"]: r["n"]
                for r in conn.execute(
                    "SELECT status, count(*) AS n FROM jobs WHERE status IN ('queued', 'running') GROUP BY status"
                )
            }
        db, code = "ok", 200
    except psycopg.Error:
        counts, db, code = {}, "error", 503
    body = {
        "status": "ok" if code == 200 else "degraded",
        "version": VERSION,
        "time": iso(datetime.now(timezone.utc)),
        "database": db,
        "queue": {"queued": counts.get("queued", 0), "running": counts.get("running", 0)},
        "last_scan_at": None,
        "storage": {"free_gb": round(free_bytes() / 1024**3, 1), "low": free_bytes() < MIN_FREE_BYTES},
    }
    return JSONResponse(body, status_code=code)


@api.post("/auth/login")
def login(body: Login, request: Request, response: Response):
    # Rate limiting: check failed attempts in last 15 minutes per username + IP (NFR-19)
    client_ip = request.client.host if request.client else "unknown"
    username = body.username.strip().lower()
    with connect() as conn:
        recent_fails = conn.execute(
            """SELECT count(*) AS n FROM login_attempts
               WHERE lower(username) = lower(%s) AND ip = %s
                 AND success = false
                 AND created_at > now() - make_interval(mins => %s::int)""",
            (username, client_ip, LOGIN_WINDOW_MINUTES),
        ).fetchone()["n"]
        if recent_fails >= LOGIN_MAX_ATTEMPTS:
            raise err(429, f"Quá nhiều lần đăng nhập sai. Vui lòng thử lại sau {LOGIN_WINDOW_MINUTES} phút.")

        u = conn.execute("SELECT * FROM users WHERE lower(username) = lower(%s)", (body.username,)).fetchone()
        try:
            hasher.verify(u["password_hash"] if u else DUMMY_HASH, body.password)
            ok = u is not None and u["is_active"]
        except VerifyMismatchError:
            ok = False

        # Record login attempt
        conn.execute(
            "INSERT INTO login_attempts (username, ip, success) VALUES (%s, %s, %s)", (username, client_ip, ok)
        )

        if not ok:
            conn.commit()
            raise err(401, "Sai tên đăng nhập hoặc mật khẩu.")

        token = secrets.token_urlsafe(32)
        conn.execute(
            "INSERT INTO sessions (user_id, token_hash, expires_at) VALUES (%s, %s, now() + make_interval(hours => %s))",
            (u["id"], token_hash(token), SESSION_HOURS),
        )
        conn.execute("UPDATE users SET last_login_at = now() WHERE id = %s", (u["id"],))
        conn.execute("DELETE FROM sessions WHERE expires_at < now()")
    response.set_cookie(
        COOKIE, token, max_age=SESSION_HOURS * 3600, httponly=True, samesite="lax", secure=request.url.scheme == "https"
    )
    return user_json(u)


@api.post("/auth/logout", status_code=204)
def logout(cds_session: str | None = Cookie(None)):
    if cds_session:
        with connect() as conn:
            conn.execute("DELETE FROM sessions WHERE token_hash = %s", (token_hash(cds_session),))
    resp = Response(status_code=204)
    resp.delete_cookie(COOKIE)
    return resp


@api.get("/auth/me")
def me(user=Depends(current_user)):
    return user_json(user)


# ---- Khóa API ----


class KeyCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=60)
    expires_in_days: int | None = Field(None, ge=1, le=365)


def key_json(k):
    return {
        "id": str(k["id"]),
        "name": k["name"],
        "prefix": k["prefix"],
        "created_at": iso(k["created_at"]),
        "expires_at": iso(k["expires_at"]),
        "last_used_at": iso(k["last_used_at"]),
    }


def list_keys(conn, user_id):
    return conn.execute(
        f"SELECT {KEY_FIELDS} FROM api_keys WHERE user_id = %s AND revoked_at IS NULL ORDER BY created_at DESC",
        (user_id,),
    ).fetchall()


def create_key(conn, user_id, name, days):
    """Trả về (hàng khóa, mã bí mật). Mã bí mật chỉ còn ở giá trị trả về, DB chỉ giữ băm."""
    conn.execute("SELECT 1 FROM users WHERE id = %s FOR UPDATE", (user_id,))  # tạo khóa lần lượt, giữ đúng giới hạn
    n = conn.execute(f"SELECT count(*) AS n FROM api_keys WHERE user_id = %s AND {KEY_ACTIVE}", (user_id,)).fetchone()[
        "n"
    ]
    if n >= MAX_KEYS:
        raise err(409, f"Mỗi tài khoản chỉ có tối đa {MAX_KEYS} khóa API đang dùng.")
    secret = KEY_PREFIX + secrets.token_urlsafe(30)
    row = conn.execute(
        f"""INSERT INTO api_keys (user_id, name, prefix, key_hash, expires_at)
            VALUES (%s, %s, %s, %s, now() + make_interval(days => %s)) RETURNING {KEY_FIELDS}""",
        (user_id, name, secret[:12], token_hash(secret), days),
    ).fetchone()
    return row, secret


@api.get("/keys")
def read_keys(user=Depends(session_user)):
    with connect() as conn:
        return {"items": [key_json(k) for k in list_keys(conn, user["id"])]}


@api.post("/keys", status_code=201)
def add_key(body: KeyCreate, user=Depends(session_user)):
    with connect() as conn:
        row, secret = create_key(conn, user["id"], body.name, body.expires_in_days)
    return {"key": key_json(row), "secret": secret}


@api.delete("/keys/{key_id}", status_code=204)
def revoke_key(key_id: UUID, user=Depends(session_user)):
    with connect() as conn:
        k = conn.execute("SELECT user_id FROM api_keys WHERE id = %s AND revoked_at IS NULL", (key_id,)).fetchone()
        if not k:
            raise err(404, "Không tìm thấy khóa.")
        if user["role"] != "admin" and k["user_id"] != user["id"]:
            raise err(403, "Bạn không có quyền với khóa này.")
        conn.execute("UPDATE api_keys SET revoked_at = now() WHERE id = %s", (key_id,))
    return Response(status_code=204)


# ---- Đổi mật khẩu ----


class PasswordChange(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=12, max_length=128)


@api.post("/auth/password/change")
def change_password(body: PasswordChange, user=Depends(session_user)):
    with connect() as conn:
        u = conn.execute("SELECT * FROM users WHERE id = %s", (user["id"],)).fetchone()
        try:
            hasher.verify(u["password_hash"], body.current_password)
        except VerifyMismatchError:
            raise err(401, "Mật khẩu hiện tại không đúng.")

        if len(body.new_password) < 12:
            raise err(400, "Mật khẩu mới phải có ít nhất 12 ký tự.")
        if body.new_password == body.current_password:
            raise err(400, "Mật khẩu mới phải khác mật khẩu hiện tại.")

        new_hash = hasher.hash(body.new_password)
        conn.execute("UPDATE users SET password_hash = %s WHERE id = %s", (new_hash, user["id"]))
        # Invalidate all existing sessions for this user
        conn.execute("DELETE FROM sessions WHERE user_id = %s", (user["id"],))
    return {"message": "Đổi mật khẩu thành công. Vui lòng đăng nhập lại."}


# ---- Earth Engine Credentials ----


class EESecretCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    project: str = Field(min_length=1, max_length=200)
    service_account_json: str = Field(min_length=1, max_length=64 * 1024)


class EESecretResponse(BaseModel):
    configured: bool
    unreadable: bool = False
    fingerprint: str | None = None
    project: str | None = None


@api.put("/profile/earth-engine", status_code=200)
def upsert_ee_secret(body: EESecretCreate, request: Request, user=Depends(session_user)):
    """Store the user's Earth Engine credentials; never return the submitted key."""
    client_host = request.client.host if request.client else ""
    try:
        is_loopback = ipaddress.ip_address(client_host).is_loopback
    except ValueError:
        is_loopback = False
    is_localhost = (request.url.hostname or "").lower() in {"localhost", "127.0.0.1", "::1"}
    allow_insecure_secrets = os.environ.get("CDS_ALLOW_INSECURE_SECRETS") == "1"
    if not allow_insecure_secrets and request.url.scheme != "https" and not (is_loopback and is_localhost):
        raise err(400, "Khóa Earth Engine chỉ được gửi qua kết nối HTTPS.")

    if not cds_secrets.has_master_key():
        raise err(503, "Earth Engine chưa được cấu hình trên máy chủ này.")

    try:
        sa_data = cds_secrets.validate_service_account_json(body.service_account_json)
    except ValueError:
        raise err(400, "Service account JSON không hợp lệ.") from None

    if sa_data["project_id"] != body.project:
        raise err(400, "Project trong service account JSON không khớp với project đã nhập.")

    fingerprint = cds_secrets.generate_key_fingerprint(sa_data)
    ciphertext = cds_secrets.encrypt_secret(body.service_account_json, user["id"])

    with connect() as conn:
        conn.execute(
            """INSERT INTO user_secrets (user_id, kind, ciphertext, key_fingerprint, ee_project)
               VALUES (%s, 'earth_engine', %s, %s, %s)
               ON CONFLICT (user_id, kind) DO UPDATE SET
                   ciphertext = EXCLUDED.ciphertext,
                   key_fingerprint = EXCLUDED.key_fingerprint,
                   ee_project = EXCLUDED.ee_project,
                   updated_at = now()""",
            (user["id"], ciphertext, fingerprint, body.project),
        )

    return {"message": "Đã lưu khóa Earth Engine thành công."}


@api.get("/profile/earth-engine", response_model=EESecretResponse)
def get_ee_secret(user=Depends(session_user)):
    """Return credential status only; never return encrypted or decrypted content."""
    with connect() as conn:
        row = conn.execute(
            """SELECT ciphertext, key_fingerprint, ee_project FROM user_secrets
               WHERE user_id = %s AND kind = 'earth_engine'""",
            (user["id"],),
        ).fetchone()

    if not row:
        return EESecretResponse(configured=False, unreadable=False)

    try:
        plaintext = cds_secrets.decrypt_secret(row["ciphertext"], user["id"])
        cds_secrets.validate_service_account_json(plaintext)
    except (cds_secrets.UnreadableSecretError, ValueError):
        return EESecretResponse(
            configured=False,
            unreadable=True,
            fingerprint=row["key_fingerprint"],
            project=row["ee_project"],
        )
    except cds_secrets.SecretStoreUnavailable:
        return EESecretResponse(
            configured=False,
            unreadable=True,
            fingerprint=row["key_fingerprint"],
            project=row["ee_project"],
        )

    return EESecretResponse(
        configured=True,
        unreadable=False,
        fingerprint=row["key_fingerprint"],
        project=row["ee_project"],
    )


@api.delete("/profile/earth-engine", status_code=204)
def delete_ee_secret(user=Depends(session_user)):
    """Delete the current user's Earth Engine credentials."""
    with connect() as conn:
        conn.execute("DELETE FROM user_secrets WHERE user_id = %s AND kind = 'earth_engine'", (user["id"],))
    return Response(status_code=204)


# ---- Việc ----


class JobCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_type: str
    name: str = Field("", max_length=120)
    params: dict = {}
    before_image: str | None = None
    after_image: str | None = None
    metadata: dict = {}


class Sentinel2Params(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    before_date: date
    after_date: date
    before_scene_id: str = Field(min_length=1, max_length=200, pattern=r"^[A-Za-z0-9_-]+$")
    after_scene_id: str = Field(min_length=1, max_length=200, pattern=r"^[A-Za-z0-9_-]+$")
    aoi: dict | None = None
    target_date: date | None = None
    compare_date: date | None = None
    scene_pair: dict | None = None
    before_scenes: list[dict | str] | None = None
    after_scenes: list[dict | str] | None = None
    classifier_mode: str | None = None
    reproduce: bool | None = None
    cloud_threshold: float = Field(10.0, ge=0, le=100, allow_inf_nan=False)

    @model_validator(mode="after")
    def dates_are_ordered(self):
        if self.after_date <= self.before_date:
            raise ValueError("Ngày sau phải lớn hơn ngày trước.")
        return self


class Sentinel2TargetDateParams(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    target_date: date
    compare_date: date | None = None
    aoi: dict | None = None
    cloud_threshold: float = Field(10.0, ge=0, le=100, allow_inf_nan=False)

    @model_validator(mode="after")
    def compare_date_must_be_before_target(self):
        if self.compare_date is not None and self.compare_date >= self.target_date:
            raise ValueError("Ngày so sánh phải trước ngày mục tiêu.")
        return self


def validate_sentinel2_aoi(value):
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) != {"type", "coordinates"}:
        raise err(400, "AOI phải là GeoJSON Polygon hoặc MultiPolygon.")
    if value.get("type") not in ("Polygon", "MultiPolygon"):
        raise err(400, "AOI phải là GeoJSON Polygon hoặc MultiPolygon.")

    point_count = 0

    def check_coordinates(coords, depth=0):
        nonlocal point_count
        if not isinstance(coords, (list, tuple)) or depth > 8:
            raise err(400, "Tọa độ AOI không hợp lệ.")
        if len(coords) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in coords):
            lon, lat = coords
            if not (math.isfinite(lon) and math.isfinite(lat) and -180 <= lon <= 180 and -90 <= lat <= 90):
                raise err(400, "Tọa độ AOI phải theo thứ tự kinh độ, vĩ độ.")
            point_count += 1
            if point_count > 2000:
                raise err(400, "AOI vượt giới hạn số đỉnh.")
            return
        for item in coords:
            check_coordinates(item, depth + 1)

    try:
        check_coordinates(value["coordinates"])
        geometry = shape(value)
    except (GEOSException, TypeError, ValueError, KeyError):
        raise err(400, "Hình học AOI không hợp lệ.") from None

    if point_count < 4 or point_count > 2000 or geometry.is_empty or not geometry.is_valid:
        raise err(400, "AOI rỗng, tự giao hoặc vượt giới hạn số đỉnh.")
    min_lon, min_lat, max_lon, max_lat = geometry.bounds
    if min_lon < 106 or max_lon > 107 or min_lat < 20 or max_lat > 21 or geometry.area > 0.05:
        raise err(400, "AOI phải nằm trong phạm vi nghiên cứu Thái Thụy.")
    return value


@api.post("/sentinel2/aoi")
async def upload_sentinel2_aoi(request: Request, user=Depends(session_user)):
    """Đọc tệp vùng nghiên cứu (shapefile .zip, KML, KMZ, GeoJSON) và trả về GeoJSON WGS84."""
    from cds.sentinel2.aoi_file import MAX_BYTES, AoiFileError, parse_aoi_file

    length = request.headers.get("content-length")
    if not length or not length.isdigit():
        raise err(411, "Thiếu Content-Length.")
    if int(length) > MAX_BYTES:
        raise err(413, "Tệp vượt quá 10 MB.")
    file_name = Path(unquote(request.headers.get("x-file-name", ""))).name
    if not file_name:
        raise err(400, "Thiếu tên tệp.")
    data = await request.body()
    try:
        geometry = await run_in_threadpool(parse_aoi_file, file_name, data)
    except AoiFileError as exc:
        raise err(400, str(exc)) from None
    geometry = validate_sentinel2_aoi(geometry)
    return {"aoi": geometry, "file": file_name}


class Sentinel2SceneImage(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    scene_id: str = Field(min_length=1, max_length=200, pattern=r"^[A-Za-z0-9_-]+$")
    scene_date: date
    aoi: dict | None = None
    kind: Literal["preview", "geotiff"] = "preview"


@api.post("/sentinel2/scene-image")
async def sentinel2_scene_image(body: Sentinel2SceneImage, user=Depends(session_user)):
    """Ảnh xem trước (PNG) hoặc dữ liệu GeoTIFF của một cảnh đã chọn, cắt theo vùng nghiên cứu."""
    from cds.sentinel2.errors import EARTH_ENGINE_NOT_CONFIGURED_MESSAGE, EarthEngineNotConfigured
    from cds.sentinel2.pipeline import scene_image

    aoi = validate_sentinel2_aoi(body.aoi)
    try:
        credentials = cds_secrets.get_user_ee_credentials(user["id"])
        kwargs = {}
        if credentials is not None:
            kwargs = {"credentials_info": credentials[0], "project": credentials[1]}
        data, media_type, extension = await run_in_threadpool(
            scene_image, body.scene_id, body.scene_date.isoformat(), aoi, body.kind, **kwargs
        )
    except EarthEngineNotConfigured as exc:
        raise err(503, EARTH_ENGINE_NOT_CONFIGURED_MESSAGE) from exc
    except cds_secrets.UnreadableSecretError as exc:
        log.warning("Sentinel-2 scene image failed: stored key unreadable.")
        raise err(409, cds_secrets.UNREADABLE_EE_KEY_MESSAGE) from exc
    except cds_secrets.SecretStoreUnavailable as exc:
        raise err(503, str(exc)) from exc
    except ValueError as exc:
        log.warning("Sentinel-2 scene image rejected (%s).", type(exc).__name__)
        raise err(400, "Không lấy được ảnh cho cảnh và vùng đã chọn.") from exc
    except RuntimeError as exc:
        log.warning("Sentinel-2 scene image failed (%s).", type(exc).__name__)
        raise err(502, "Earth Engine không trả được ảnh, thử lại sau.") from exc
    headers = {"Cache-Control": "no-store"}
    if body.kind == "geotiff":
        headers["Content-Disposition"] = f'attachment; filename="{body.scene_id}_{extension}"'
    return Response(content=data, media_type=media_type, headers=headers)


def sentinel2_scenes(day, aoi=None, limit=100, user_id=None):
    from cds.sentinel2.errors import EARTH_ENGINE_NOT_CONFIGURED_MESSAGE, EarthEngineNotConfigured
    from cds.sentinel2.pipeline import list_scenes

    try:
        credentials = cds_secrets.get_user_ee_credentials(user_id) if user_id else None
        if credentials is None:
            return list_scenes(day.isoformat(), aoi, limit)
        credentials_info, project = credentials
        return list_scenes(day.isoformat(), aoi, limit, credentials_info=credentials_info, project=project)
    except EarthEngineNotConfigured as exc:
        log.warning("Sentinel-2 scene lookup failed (%s).", type(exc).__name__)
        raise err(503, EARTH_ENGINE_NOT_CONFIGURED_MESSAGE) from exc
    except cds_secrets.UnreadableSecretError as exc:
        log.warning("Sentinel-2 scene lookup failed: stored key unreadable.")
        raise err(409, cds_secrets.UNREADABLE_EE_KEY_MESSAGE) from exc
    except cds_secrets.SecretStoreUnavailable as exc:
        log.warning("Sentinel-2 scene lookup failed (%s).", type(exc).__name__)
        raise err(503, str(exc)) from exc


JOB_SELECT = "SELECT j.*, u.username FROM jobs j LEFT JOIN users u ON u.id = j.created_by"


def out_files(job_id, flycam=False, sentinel2=False):
    d = job_dir(job_id) / "out"
    if flycam:
        return sorted(
            p.name
            for p in d.glob("*")
            if p.is_file()
            and (p.name in FLYCAM_FILES or FLYCAM_FILE.fullmatch(p.name))
            and not p.name.endswith(SHP_PARTS[1:])
        )
    if sentinel2:
        return sorted(n for n in SENTINEL2_FILES if (d / n).is_file())
    return sorted(n for n in FILES if (d / n).is_file() and not n.endswith(SHP_PARTS[1:]))


def job_json(j, detail=False):
    done = j["status"] == "done"
    result = j["result"] or {}
    saved = j.get("saved_at") is not None
    expires_at = None
    if saved:
        expires_at = iso(j["saved_at"] + timedelta(days=30))
    elif j.get("finished_at") is not None:
        expires_at = iso(j["finished_at"] + timedelta(days=7))
    elif j.get("archived_at") is not None:
        expires_at = iso(j["archived_at"] + timedelta(days=7))
    out = {
        "job_id": str(j["id"]),
        "job_type": j["job_type"],
        "name": j["name"],
        "source": j["source"],
        "status": j["status"],
        "status_label": LABELS[j["status"]],
        "progress": j["progress"],
        "step": j["step"],
        "message": j["message"],
        "error": j["message"] if j["status"] == "failed" else None,
        "params": j["params"],
        "before_image": j["before_image"],
        "after_image": j["after_image"],
        "created_by": {"id": str(j["created_by"]), "username": j["username"]} if j["created_by"] else None,
        "created_at": iso(j["created_at"]),
        "queued_at": iso(j["queued_at"]),
        "started_at": iso(j["started_at"]),
        "finished_at": iso(j["finished_at"]),
        "saved": saved,
        "saved_at": iso(j.get("saved_at")),
        "expires_at": expires_at,
        "warnings": j["warnings"],
        "metadata": j["metadata"],
        "areas": result.get("areas") if done else None,
    }
    if detail and done:
        out["result"] = result
        out["files"] = out_files(j["id"], j["job_type"] == "flycam", j["job_type"] == "sentinel2")
    return out


def get_job(conn, job_id):
    j = conn.execute(JOB_SELECT + " WHERE j.id = %s", (job_id,)).fetchone()
    if not j:
        raise err(404, "Không tìm thấy việc.")
    return j


def own_or_admin(j, user):
    if user["role"] != "admin" and j["created_by"] != user["id"]:
        raise err(403, "Bạn không có quyền với việc này.")


def require_free_space():
    free = free_bytes()
    if free < MIN_FREE_BYTES:
        raise err(
            507,
            f"Cảnh báo: dung lượng trống của máy chủ còn {free / 1024**3:.1f} GB, dưới 3 GB. "
            "Hệ thống tạm không lưu thêm dữ liệu. Hãy báo quản trị viên dọn dẹp.",
        )


@api.post("/jobs", status_code=201)
def create_job(body: JobCreate, user=Depends(current_user)):
    require_free_space()
    if body.job_type not in ("uav", "flycam", "sentinel2"):
        raise err(400, "Loại việc không được hỗ trợ.")
    if body.before_image or body.after_image:
        raise err(400, "Bản demo chưa hỗ trợ chọn ảnh từ thư viện. Hãy tải ảnh lên.")
    if body.job_type == "sentinel2":
        if "target_date" in body.params:
            try:
                target = Sentinel2TargetDateParams.model_validate(body.params)
            except ValidationError as exc:
                for error in exc.errors():
                    if "Ngày so sánh phải trước ngày mục tiêu." in str(error.get("msg", "")):
                        raise err(400, "Ngày so sánh phải trước ngày mục tiêu.")
                raise err(400, "Tham số Sentinel-2 không hợp lệ.") from None
            aoi = validate_sentinel2_aoi(target.aoi)
            pair = _select_sentinel2_pair(
                target.target_date,
                aoi,
                user["id"],
                cloud_threshold=target.cloud_threshold,
                compare_date=target.compare_date,
            )
            try:
                s2 = Sentinel2Params.model_validate(
                    {
                        "before_date": pair["before"]["date"],
                        "after_date": pair["after"]["date"],
                        "before_scene_id": pair["before"]["scene_id"],
                        "after_scene_id": pair["after"]["scene_id"],
                        "before_scenes": pair.get("before_scenes"),
                        "after_scenes": pair.get("after_scenes"),
                        "aoi": aoi,
                        "target_date": target.target_date,
                        "compare_date": target.compare_date,
                        "scene_pair": pair,
                        "cloud_threshold": target.cloud_threshold,
                    }
                )
            except (KeyError, TypeError, ValidationError):
                raise err(422, "Không thể tạo cặp cảnh Sentinel-2 hợp lệ.") from None
        else:
            try:
                s2 = Sentinel2Params.model_validate(body.params)
            except ValidationError:
                raise err(400, "Tham số Sentinel-2 không hợp lệ.") from None
            aoi = validate_sentinel2_aoi(s2.aoi)
            if not (s2.before_scenes and s2.after_scenes):
                before_scenes = sentinel2_scenes(s2.before_date, aoi, user_id=user["id"])
                after_scenes = sentinel2_scenes(s2.after_date, aoi, user_id=user["id"])
                before_ids = {item.get("scene_id") for item in before_scenes}
                after_ids = {item.get("scene_id") for item in after_scenes}
                if s2.before_scene_id not in before_ids or s2.after_scene_id not in after_ids:
                    raise err(400, "Cảnh Sentinel-2 đã chọn không khớp ngày hoặc AOI.")
        params = s2.model_dump(mode="json", exclude_none=True)
    else:
        flycam = body.job_type == "flycam"
        key, default = ("min_pixels", 100) if flycam else ("min_area_m2", 50)
        value = body.params.get(key, default)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise err(400, "Ngưỡng tối thiểu phải là số dương.")
        params = {key: value, "images": {}} if flycam else {key: value}
    meta = {k: body.metadata.get(k) for k in META_KEYS}
    with connect() as conn:
        row = conn.execute(
            "INSERT INTO jobs (name, job_type, params, metadata, created_by) VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (body.name, body.job_type, Jsonb(params), Jsonb(meta), user["id"]),
        ).fetchone()
        job = get_job(conn, row["id"])
    base = f"/api/jobs/{row['id']}"
    return {
        "job": job_json(job),
        "upload_urls": {} if body.job_type in ("flycam", "sentinel2") else {r: f"{base}/images/{r}" for r in ROLES},
        "submit_url": f"{base}/submit",
    }


def inspect_raster(path):
    try:
        with rasterio.open(path) as ds:
            return ds.width, ds.height, ds.count
    except Exception:
        return None


@api.put("/jobs/{job_id}/images/{role}")
async def upload_image(job_id: UUID, role: str, request: Request, user=Depends(current_user)):
    require_free_space()
    with connect() as conn:
        j = get_job(conn, job_id)
    if j["job_type"] == "sentinel2":
        own_or_admin(j, user)
        raise err(404, "Loại việc Sentinel-2 không nhận tệp tải lên.")
    flycam = j["job_type"] == "flycam"
    # flycam: role là số thứ tự ảnh 1..MAX_FLYCAM_IMAGES; UAV: before hoặc after
    if flycam and not (role.isascii() and role.isdigit() and 1 <= int(role) <= MAX_FLYCAM_IMAGES):
        raise err(404, "Không tìm thấy vị trí ảnh.")
    if not flycam and role not in ROLES:
        raise err(404, "Không tìm thấy loại ảnh.")
    own_or_admin(j, user)
    if j["status"] != "waiting_images":
        raise err(409, "Việc không còn ở bước tải ảnh.")
    length = request.headers.get("content-length")
    if not length or not length.isdigit():
        raise err(411, "Thiếu Content-Length.")
    size = int(length)
    if size > MAX_UPLOAD:
        raise err(413, "Tệp vượt quá 4 GB.")
    file_name = Path(unquote(request.headers.get("x-file-name", ""))).name
    if not file_name or size == 0:
        raise err(400, "Thiếu tên tệp hoặc tệp rỗng.")

    d = job_dir(job_id) / "in"
    d.mkdir(parents=True, exist_ok=True)
    part = d / f"{role}.part"
    received = 0
    try:
        with open(part, "wb") as f:
            async for chunk in request.stream():
                received += len(chunk)
                if received > size:
                    raise err(413, "Tệp lớn hơn Content-Length.")
                f.write(chunk)
        if received != size:
            raise err(400, "Tệp tải lên không đủ dung lượng.")
        info = await run_in_threadpool(inspect_raster, part)
        if info is None:
            raise err(
                400,
                "Không đọc được ảnh. Hãy dùng JPEG, PNG hoặc TIFF."
                if flycam
                else "Không đọc được ảnh. Hãy dùng tệp GeoTIFF.",
            )
        if info[2] < 3:
            raise err(400, "Ảnh phải có ít nhất 3 băng.")
        os.replace(part, d / role)
    finally:
        part.unlink(missing_ok=True)
    with connect() as conn:
        if flycam:
            label = unquote(request.headers.get("x-image-name", "")).strip()[:120] or Path(file_name).stem
            conn.execute(
                """UPDATE jobs SET params = jsonb_set(params, ARRAY['images', %s::text], %s)
                            WHERE id = %s AND status = 'waiting_images'""",
                (role, Jsonb({"file_name": file_name, "name": label}), job_id),
            )
        else:
            conn.execute(
                f"UPDATE jobs SET {role}_image = %s WHERE id = %s AND status = 'waiting_images'", (file_name, job_id)
            )
    return {
        "job_id": str(job_id),
        "role": role,
        "file_name": file_name,
        "width": info[0],
        "height": info[1],
        "band_count": info[2],
    }


@api.post("/jobs/{job_id}/submit")
def submit_job(job_id: UUID, user=Depends(current_user)):
    with connect() as conn:
        j = get_job(conn, job_id)
        own_or_admin(j, user)
        if j["status"] != "waiting_images":
            raise err(409, "Việc đã được gửi.")
        if j["job_type"] == "sentinel2":
            try:
                s2 = Sentinel2Params.model_validate(j["params"])
            except ValidationError:
                raise err(400, "Tham số Sentinel-2 không hợp lệ.") from None
            validate_sentinel2_aoi(s2.aoi)
        elif j["job_type"] == "flycam":
            if not j["params"].get("images"):
                raise err(400, "Chưa có ảnh nào.")
        elif not j["before_image"]:
            raise err(400, "Chưa có ảnh trước.")
        elif not j["after_image"]:
            raise err(400, "Chưa có ảnh sau.")
        conn.execute(
            "UPDATE jobs SET status = 'queued', queued_at = now(), step = 'Trong hàng đợi' WHERE id = %s", (job_id,)
        )
        j = get_job(conn, job_id)
    return {"job": job_json(j)}


def _load_regions():
    path = Path(__file__).resolve().parent / "data" / "provinces.json"
    if not path.is_file():
        return [], {}
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    provinces = []
    districts_by_province = {}
    for p in raw:
        p_code = str(p["code"]).strip()
        provinces.append(
            {
                "code": p_code,
                "name": p["name"],
                "id": p_code,
            }
        )
        d_list = [
            {
                "code": str(d["code"]).strip(),
                "name": d["name"],
                "province_code": p_code,
                "id": str(d["code"]).strip(),
            }
            for d in p.get("districts", [])
        ]
        districts_by_province[p_code] = d_list
        try:
            padded = f"{int(p_code):02d}"
            if padded != p_code:
                districts_by_province[padded] = d_list
        except ValueError:
            pass
    return provinces, districts_by_province


PROVINCES, DISTRICTS_BY_PROVINCE = _load_regions()


@api.get("/regions/provinces")
def list_provinces(user=Depends(current_user)):
    return PROVINCES


@api.get("/regions/provinces/{code}/districts")
def list_province_districts(code: str, user=Depends(current_user)):
    c = str(code).strip()
    if c not in DISTRICTS_BY_PROVINCE:
        raise err(404, "Không tìm thấy tỉnh thành.")
    return DISTRICTS_BY_PROVINCE[c]


@api.get("/regions/districts")
def query_districts(province_id: str | None = None, user=Depends(current_user)):
    if province_id is None:
        seen = set()
        result = []
        for p in PROVINCES:
            for d in DISTRICTS_BY_PROVINCE.get(p["code"], []):
                if d["code"] not in seen:
                    seen.add(d["code"])
                    result.append(d)
        return result
    p_id = str(province_id).strip()
    if p_id not in DISTRICTS_BY_PROVINCE:
        raise err(404, "Không tìm thấy tỉnh thành.")
    return DISTRICTS_BY_PROVINCE[p_id]


@api.get("/sentinel2/scenes")
def read_sentinel2_scenes(
    date: date,
    aoi: str | None = Query(None, max_length=200_000),
    limit: int = Query(20, ge=1, le=100),
    user=Depends(current_user),
):
    import json

    if aoi:
        try:
            geometry = json.loads(aoi)
        except json.JSONDecodeError:
            raise err(400, "AOI phải là GeoJSON hợp lệ.") from None
        geometry = validate_sentinel2_aoi(geometry)
    else:
        geometry = None
    return {"items": sentinel2_scenes(date, geometry, limit, user_id=user["id"])}


def _select_sentinel2_pair(
    target_date: date,
    geometry: dict | None = None,
    user_id: str = "",
    cloud_threshold: float = 10.0,
    compare_date: date | None = None,
) -> dict:
    from cds.sentinel2.chon_canh import ScenePairUnavailable, TideDataUnavailable, select_scene_pair
    from cds.sentinel2.errors import EARTH_ENGINE_NOT_CONFIGURED_MESSAGE, EarthEngineNotConfigured

    extra = {}
    if compare_date is not None:
        extra["compare_date"] = compare_date

    try:
        credentials = cds_secrets.get_user_ee_credentials(user_id) if user_id else None
        if credentials is None:
            return select_scene_pair(
                target_date,
                geometry,
                cloud_threshold=cloud_threshold,
                **extra,
            )
        credentials_info, project = credentials
        return select_scene_pair(
            target_date,
            geometry,
            credentials_info=credentials_info,
            project=project,
            cloud_threshold=cloud_threshold,
            **extra,
        )
    except EarthEngineNotConfigured as exc:
        log.warning("Sentinel-2 pair lookup failed (%s).", type(exc).__name__)
        raise err(503, EARTH_ENGINE_NOT_CONFIGURED_MESSAGE) from exc
    except cds_secrets.UnreadableSecretError as exc:
        log.warning("Sentinel-2 pair lookup failed: stored key unreadable.")
        raise err(409, cds_secrets.UNREADABLE_EE_KEY_MESSAGE) from exc
    except cds_secrets.SecretStoreUnavailable as exc:
        log.warning("Sentinel-2 pair lookup failed (%s).", type(exc).__name__)
        raise err(503, str(exc)) from exc
    except TideDataUnavailable as exc:
        log.warning("Sentinel-2 pair lookup failed (%s).", type(exc).__name__)
        raise err(503, str(exc)) from exc
    except ScenePairUnavailable as exc:
        log.warning("Sentinel-2 pair lookup failed (%s).", type(exc).__name__)
        raise err(422, str(exc)) from exc
    except ValueError as exc:
        log.warning("Sentinel-2 pair lookup failed (%s).", type(exc).__name__)
        if "Ngày so sánh phải trước ngày mục tiêu." in str(exc):
            raise err(400, "Ngày so sánh phải trước ngày mục tiêu.") from exc
        raise err(400, "AOI phải nằm trong ranh giới nghiên cứu đã duyệt.") from exc


@api.get("/sentinel2/pair")
def read_sentinel2_pair(
    date: date,
    aoi: str | None = Query(None, max_length=200_000),
    cloud_threshold: float = Query(10.0, ge=0, le=100, allow_inf_nan=False),
    compare_date: date | None = None,
    user=Depends(current_user),
):
    if compare_date is not None and compare_date >= date:
        raise err(400, "Ngày so sánh phải trước ngày mục tiêu.")
    import json

    if aoi:
        try:
            geometry = json.loads(aoi)
        except json.JSONDecodeError:
            raise err(400, "AOI phải là GeoJSON hợp lệ.") from None
        geometry = validate_sentinel2_aoi(geometry)
    else:
        geometry = None
    return _select_sentinel2_pair(date, geometry, user["id"], cloud_threshold, compare_date=compare_date)


@api.get("/jobs")
def list_jobs(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    status: str | None = None,
    job_type: str | None = None,
    created_by: str | None = None,
    include_archived: bool = Query(False),
    include_saved: bool = Query(False),
    user=Depends(current_user),
):
    where, args = [], []
    if not include_archived:
        where.append("j.archived_at IS NULL")
    if status:
        where.append("j.status = %s")
        args.append(status)
    if job_type:
        where.append("j.job_type = %s")
        args.append(job_type)
    if created_by == "me":
        where.append("j.created_by = %s")
        args.append(user["id"])
    if include_saved:
        where.append("j.saved_at IS NOT NULL")
    clause = " WHERE " + " AND ".join(where) if where else ""
    with connect() as conn:
        total = conn.execute(f"SELECT count(*) AS n FROM jobs j{clause}", args).fetchone()["n"]
        rows = conn.execute(
            f"{JOB_SELECT}{clause} ORDER BY j.created_at DESC LIMIT %s OFFSET %s", [*args, limit, offset]
        ).fetchall()
    return {"items": [job_json(r) for r in rows], "total": total, "limit": limit, "offset": offset}


@api.get("/jobs/{job_id}")
def read_job(job_id: UUID, user=Depends(current_user)):
    with connect() as conn:
        j = get_job(conn, job_id)
    if j["archived_at"] is not None and j["created_by"] != user["id"]:
        raise err(404, "Không tìm thấy việc.")
    return job_json(j, detail=True)


@api.delete("/jobs/{job_id}", status_code=204)
def delete_job(job_id: UUID, user=Depends(current_user)):
    """Lưu trữ việc: ẩn khỏi danh sách, giữ dữ liệu ARCHIVE_DAYS ngày rồi mới xóa hẳn."""
    with connect() as conn:
        j = get_job(conn, job_id)
        own_or_admin(j, user)
        if j["status"] == "running":
            raise err(409, "Việc đang chạy, chưa thể lưu trữ.")
        conn.execute("UPDATE jobs SET archived_at = now() WHERE id = %s", (job_id,))
    return Response(status_code=204)


@api.post("/jobs/{job_id}/save")
def save_job(job_id: UUID, user=Depends(current_user)):
    """Lưu việc: đánh dấu việc đã lưu, hạn xóa 30 ngày kể từ lúc lưu. Chỉ chủ việc."""
    with connect() as conn:
        j = get_job(conn, job_id)
        if j["created_by"] != user["id"]:
            raise err(403, "Chỉ chủ việc mới có quyền lưu việc này.")
        if j["status"] != "done":
            raise err(400, "Chỉ lưu được việc đã hoàn thành.")
        conn.execute("UPDATE jobs SET saved_at = now() WHERE id = %s", (job_id,))
        j = get_job(conn, job_id)
    return job_json(j, detail=True)


@api.delete("/jobs/{job_id}/save")
def unsave_job(job_id: UUID, user=Depends(current_user)):
    """Bỏ lưu việc: chuyển về hạn 7 ngày sau finished_at. Chỉ chủ việc."""
    with connect() as conn:
        j = get_job(conn, job_id)
        if j["created_by"] != user["id"]:
            raise err(403, "Chỉ chủ việc mới có quyền bỏ lưu việc này.")
        conn.execute("UPDATE jobs SET saved_at = NULL WHERE id = %s", (job_id,))
        j = get_job(conn, job_id)
    return job_json(j, detail=True)


@api.get("/jobs/{job_id}/files/{name}")
def job_file(job_id: UUID, name: str, download: int = 0, user=Depends(current_user)):
    with connect() as conn:
        j = get_job(conn, job_id)
    allowed = (
        FILES
        | (SENTINEL2_FILES if j["job_type"] == "sentinel2" else set())
        | (FLYCAM_FILES if j["job_type"] == "flycam" else set())
    )
    if name not in allowed and not (j["job_type"] == "flycam" and FLYCAM_FILE.fullmatch(name)):
        raise err(400, "Tên tệp không hợp lệ.")
    path = job_dir(job_id) / "out" / name
    if not path.is_file():
        raise err(404, "Không có tệp này.")
    ext = Path(name).suffix.lower()
    media_type = MEDIA_TYPES.get(ext) or mimetypes.guess_type(name)[0] or "application/octet-stream"
    return FileResponse(
        path,
        media_type=media_type,
        filename=name if download else None,
    )


# ---- Ứng dụng ----


def create_app() -> FastAPI:
    stop = threading.Event()

    @asynccontextmanager
    async def lifespan(app):
        init_db()
        if os.environ.get("CDS_ROLE", "all") in ("all", "worker"):
            worker.start(stop)
        yield
        stop.set()

    app = FastAPI(title="Hệ thống biến động", version=VERSION, lifespan=lifespan, dependencies=[Depends(check_origin)])

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request, exc):
        return JSONResponse({"error": str(exc.detail)}, status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"error": "Dữ liệu không hợp lệ."}, status_code=400)

    @app.exception_handler(psycopg.OperationalError)
    async def db_down(request, exc):
        return JSONResponse({"error": "Cơ sở dữ liệu không phản hồi."}, status_code=503)

    @app.exception_handler(Exception)
    async def crash(request, exc):
        return JSONResponse({"error": "Lỗi máy chủ."}, status_code=500)

    app.include_router(api)
    web = Path(__file__).resolve().parent.parent / "web"
    if web.is_dir():
        app.mount("/", WebFiles(directory=web, html=True), name="web")
    return app
