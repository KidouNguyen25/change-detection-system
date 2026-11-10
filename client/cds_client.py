#!/usr/bin/env python3
"""Máy khách dòng lệnh cho Hệ thống biến động.

Một tệp, chỉ dùng thư viện chuẩn, Python 3.9 trở lên, chạy trên Windows và Linux.

Cấu hình
    CDS_URL       địa chỉ máy chủ, ví dụ http://127.0.0.1:8765
    CDS_API_KEY   khóa API, dạng cds_...
    --url, --key  ghi đè hai biến trên. Phải đặt TRƯỚC tên lệnh.
                  Nên dùng biến môi trường: giá trị của --key nằm trong lịch sử shell.
    Khóa không bao giờ được in ra.

Mã thoát: 0 thành công, 1 lỗi, 2 sai cách dùng.

Ví dụ
    export CDS_URL=http://127.0.0.1:8765
    export CDS_API_KEY=cds_xxxxxxxx

    # Gửi cặp ảnh. Stdout chỉ in mã việc, tiến độ tải lên nằm ở stderr.
    JOB=$(python cds_client.py submit truoc.tif sau.tif --name "Khu A" --min-area 50 \\
          --area-name "Khu A" --operator "Nguyễn Văn A" --organization "Đơn vị A")

    # Gửi và chờ xong luôn
    python cds_client.py submit truoc.tif sau.tif --wait --timeout 7200

    python cds_client.py status "$JOB"                # trạng thái, tiến độ, lỗi
    python cds_client.py list --limit 20 --mine       # bảng các việc, lọc thêm --status done
    python cds_client.py wait "$JOB" --interval 5     # thoát 0 khi xong, 1 khi lỗi hoặc quá hạn
    python cds_client.py download "$JOB"              # ket_qua.zip vào thư mục hiện tại
    python cds_client.py download --out ket_qua "$JOB" ket_qua.zip bao_cao.json
    python cds_client.py delete "$JOB" --yes          # bỏ --yes để được hỏi xác nhận

Với lệnh download, đặt --out trước JOB_ID hoặc sau danh sách tệp.
Windows PowerShell: $env:CDS_URL = "http://127.0.0.1:8765"; $env:CDS_API_KEY = "cds_..."
"""

from __future__ import annotations

import argparse
import contextlib
import http.client
import json
import math
import os
import re
import sys
import time
import uuid
from pathlib import Path
from typing import Optional
from urllib.parse import quote, urlencode, urlsplit

CHUNK = 1 << 20  # 1 MiB cho tải lên và tải xuống
TIMEOUT = 120  # giây, cho mỗi thao tác socket
DEFAULT_FILE = "ket_qua.zip"


class CdsError(Exception):
    """Lỗi đã biết, in thông điệp và thoát với mã 1."""


def _say(text: str, end: str = "\n") -> None:
    print(text, end=end, file=sys.stderr, flush=True)


class _Progress:
    """In 'nhãn: xx%' lên stderr mỗi khi phần trăm đổi. Không biết tổng thì im lặng."""

    def __init__(self, label: str, total: Optional[int]):
        self.label, self.total, self.count, self.shown = label, total, 0, -1

    def add(self, n: int) -> None:
        self.count += n
        if not self.total:
            return
        pct = min(100, self.count * 100 // self.total)
        if pct != self.shown:
            self.shown = pct
            _say(f"\r{self.label}: {pct}%", end="")

    def close(self) -> None:
        if self.shown >= 0:
            _say("")


class _ProgressReader:
    """Bọc tệp để http.client đọc từng khối và báo tiến độ."""

    def __init__(self, f, progress: _Progress):
        self.f, self.progress = f, progress

    def read(self, n: int = -1) -> bytes:
        data = self.f.read(n)
        self.progress.add(len(data))
        return data


def _error_text(resp: http.client.HTTPResponse) -> str:
    try:
        text = json.loads(resp.read(65536).decode("utf-8")).get("error")
    except (ValueError, AttributeError, OSError, http.client.HTTPException):
        text = None
    return text if isinstance(text, str) and text else f"Máy chủ trả về lỗi HTTP {resp.status}."


class Client:
    def __init__(self, url: str, key: str):
        parts = urlsplit(url)
        self.url, self.key = url, key
        self.https = parts.scheme == "https"
        self.host, self.port = parts.hostname, parts.port
        self.prefix = parts.path.rstrip("/")

    @contextlib.contextmanager
    def _open(self, method: str, path: str, body=None, headers=None):
        cls = http.client.HTTPSConnection if self.https else http.client.HTTPConnection
        conn = cls(self.host, self.port, timeout=TIMEOUT, blocksize=CHUNK)
        all_headers = {"Authorization": "Bearer " + self.key, **(headers or {})}
        try:
            send_error = None
            try:
                conn.request(method, self.prefix + path, body=body, headers=all_headers)
            except OSError as e:
                if conn.sock is None:
                    raise CdsError(f"Không kết nối được tới {self.url}: {e}") from e
                # Máy chủ có thể đã trả lỗi rồi đóng kết nối khi ta còn đang gửi thân.
                send_error = e
            try:
                resp = conn.getresponse()
            except (OSError, http.client.HTTPException) as e:
                raise CdsError(f"Không kết nối được tới {self.url}: {send_error or e}") from e
            if resp.status == 401:
                raise CdsError("Khóa API không hợp lệ hoặc đã hết hạn.")
            if resp.status >= 300:
                raise CdsError(_error_text(resp))
            if send_error is not None:
                raise CdsError(f"Mất kết nối khi gửi dữ liệu tới {self.url}: {send_error}") from send_error
            yield resp
        finally:
            conn.close()

    def call(self, method: str, path: str, payload=None):
        body = headers = None
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers = {"Content-Type": "application/json"}
        with self._open(method, path, body, headers) as resp:
            data = resp.read()
        if not data:
            return None
        try:
            return json.loads(data)
        except ValueError as e:
            raise CdsError("Phản hồi của máy chủ không phải JSON.") from e

    def upload(self, path: str, file: Path, label: str) -> None:
        size = file.stat().st_size
        progress = _Progress(label, size)
        headers = {
            "Content-Type": "application/octet-stream",
            "Content-Length": str(size),
            "X-File-Name": quote(file.name, safe=""),
        }
        try:
            with file.open("rb") as f, self._open("PUT", path, _ProgressReader(f, progress), headers):
                pass
        finally:
            progress.close()

    def download(self, job_id: str, name: str, dest: Path) -> None:
        part = dest.with_name(dest.name + ".part")
        try:
            with (
                self._open("GET", f"/api/jobs/{job_id}/files/{quote(name, safe='')}?download=1") as resp,
                part.open("wb") as f,
            ):
                progress = _Progress(f"Tải {name}", resp.length)
                try:
                    while chunk := resp.read(CHUNK):
                        f.write(chunk)
                        progress.add(len(chunk))
                finally:
                    progress.close()
            os.replace(part, dest)
        finally:
            part.unlink(missing_ok=True)


def _percent(job: dict) -> int:
    return round((job.get("progress") or 0) * 100)


def wait_job(client: Client, job_id: str, interval: float, timeout: float) -> int:
    deadline = time.monotonic() + timeout
    shown = None
    while True:
        job = client.call("GET", f"/api/jobs/{job_id}")
        state = (job["status"], _percent(job))
        if state != shown:
            shown = state
            _say(f"{job.get('status_label') or job['status']} ({state[1]}%)")
        if job["status"] == "done":
            return 0
        if job["status"] == "failed":
            _say("Lỗi: " + (job.get("error") or job.get("message") or "không rõ nguyên nhân."))
            return 1
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            _say(f"Hết thời gian chờ ({timeout:g} giây), việc vẫn chưa xong.")
            return 1
        time.sleep(min(interval, remaining))


# ---- Các lệnh ----


def cmd_submit(client: Client, args) -> int:
    uploads = [("before", Path(args.before), "Tải ảnh trước"), ("after", Path(args.after), "Tải ảnh sau")]
    for _, path, _ in uploads:
        if not path.is_file():
            raise CdsError(f"Không thấy tệp ảnh: {path}")
    metadata = {
        k: v
        for k, v in (
            ("area_name", args.area_name),
            ("operator_name", args.operator),
            ("organization", args.organization),
        )
        if v
    }
    payload = {"job_type": "uav", "params": {}, "metadata": metadata}
    if args.name:
        payload["name"] = args.name
    if args.min_area is not None:
        payload["params"]["min_area_m2"] = args.min_area

    created = client.call("POST", "/api/jobs", payload)
    job_id = created["job"]["job_id"]
    try:
        for role, path, label in uploads:
            client.upload(created["upload_urls"][role], path, label)
        client.call("POST", created["submit_url"])
    except (CdsError, OSError, http.client.HTTPException):
        _say(f"Việc {job_id} đã được tạo nhưng chưa gửi đi. Xóa bằng: cds_client.py delete {job_id}")
        raise
    print(job_id)
    if args.wait:
        return wait_job(client, job_id, args.interval, args.timeout)
    return 0


def cmd_status(client: Client, args) -> int:
    job = client.call("GET", f"/api/jobs/{args.job_id}")
    print(f"Trạng thái: {job['status_label']}")
    print(f"Tiến độ: {_percent(job)}%")
    if job.get("error"):
        print(f"Lỗi: {job['error']}")
    return 0


def cmd_list(client: Client, args) -> int:
    query = {"limit": args.limit}
    if args.status:
        query["status"] = args.status
    if args.mine:
        query["created_by"] = "me"
    items = client.call("GET", "/api/jobs?" + urlencode(query))["items"]
    if not items:
        print("Không có việc nào.")
        return 0
    rows = [("ID", "Tên", "Trạng thái", "Tạo lúc")]
    rows += [(j["job_id"], j.get("name") or "-", j["status_label"], j.get("created_at") or "-") for j in items]
    widths = [max(len(row[i]) for row in rows) for i in range(4)]
    for row in rows:
        print("  ".join(cell.ljust(w) for cell, w in zip(row, widths)).rstrip())
    return 0


def cmd_wait(client: Client, args) -> int:
    return wait_job(client, args.job_id, args.interval, args.timeout)


def cmd_download(client: Client, args) -> int:
    names = args.files or [DEFAULT_FILE]
    for name in names:
        if not name or name in (".", "..") or any(c in name for c in "/\\:"):
            raise CdsError(f"Từ chối tên tệp nằm ngoài thư mục đích: {name!r}")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name in names:
        dest = out / name
        client.download(args.job_id, name, dest)
        print(dest)
    return 0


def cmd_delete(client: Client, args) -> int:
    if not args.yes:
        _say(f"Xóa hẳn việc {args.job_id} và kết quả của nó? Không thể hoàn tác. [y/N] ", end="")
        try:
            answer = input()
        except EOFError:
            answer = ""
        if answer.strip().lower() not in ("y", "yes", "c", "có"):
            _say("Đã hủy.")
            return 1
    client.call("DELETE", f"/api/jobs/{args.job_id}")
    print(f"Đã xóa việc {args.job_id}.")
    return 0


# ---- Dòng lệnh ----


def _positive(cast):
    def parse(text: str):
        try:
            value = cast(text)
        except ValueError:
            raise argparse.ArgumentTypeError(f"không phải số hợp lệ: {text!r}")
        if not 0 < value < math.inf:
            raise argparse.ArgumentTypeError("phải là số dương")
        return value

    return parse


def _job_id(text: str) -> str:
    try:
        return str(uuid.UUID(text))
    except ValueError:
        raise argparse.ArgumentTypeError(f"không phải mã việc hợp lệ: {text!r}")


def _wait_options(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--interval",
        type=_positive(float),
        default=3,
        metavar="GIÂY",
        help="số giây giữa hai lần hỏi (mặc định %(default)s)",
    )
    p.add_argument(
        "--timeout",
        type=_positive(float),
        default=3600,
        metavar="GIÂY",
        help="chờ tối đa bao nhiêu giây (mặc định %(default)s)",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cds_client.py", description="Máy khách cho Hệ thống biến động.")
    parser.add_argument("--url", help="địa chỉ máy chủ (mặc định: biến môi trường CDS_URL)")
    parser.add_argument("--key", help="khóa API (nên dùng biến môi trường CDS_API_KEY)")
    sub = parser.add_subparsers(dest="command", required=True, metavar="LỆNH")

    p = sub.add_parser("submit", help="gửi cặp ảnh UAV để tính biến động")
    p.add_argument("before", metavar="BEFORE", help="ảnh trước")
    p.add_argument("after", metavar="AFTER", help="ảnh sau")
    p.add_argument("--name", help="tên việc")
    p.add_argument("--min-area", type=_positive(float), metavar="M2", help="diện tích tối thiểu, m2")
    p.add_argument("--area-name", help="tên khu vực")
    p.add_argument("--operator", help="người bay")
    p.add_argument("--organization", help="đơn vị")
    p.add_argument("--wait", action="store_true", help="chờ đến khi việc xong")
    _wait_options(p)
    p.set_defaults(func=cmd_submit)

    p = sub.add_parser("status", help="xem trạng thái một việc")
    p.add_argument("job_id", metavar="JOB_ID", type=_job_id)
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("list", help="liệt kê các việc, mới nhất trước")
    p.add_argument("--limit", type=_positive(int), default=50, metavar="N", help="số dòng, tối đa 200")
    p.add_argument("--status", help="lọc theo mã trạng thái, ví dụ done")
    p.add_argument("--mine", action="store_true", help="chỉ việc của tôi")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("wait", help="chờ một việc xong")
    p.add_argument("job_id", metavar="JOB_ID", type=_job_id)
    _wait_options(p)
    p.set_defaults(func=cmd_wait)

    p = sub.add_parser("download", help="tải tệp kết quả")
    p.add_argument("job_id", metavar="JOB_ID", type=_job_id)
    p.add_argument("files", metavar="FILE", nargs="*", help=f"tên tệp (mặc định {DEFAULT_FILE})")
    p.add_argument("--out", default=".", metavar="DIR", help="thư mục lưu (mặc định thư mục hiện tại)")
    p.set_defaults(func=cmd_download)

    p = sub.add_parser("delete", help="xóa hẳn một việc")
    p.add_argument("job_id", metavar="JOB_ID", type=_job_id)
    p.add_argument("--yes", action="store_true", help="không hỏi xác nhận")
    p.set_defaults(func=cmd_delete)
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    url = (args.url or os.environ.get("CDS_URL") or "").strip().rstrip("/")
    key = (args.key or os.environ.get("CDS_API_KEY") or "").strip()
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        parser.error("thiếu hoặc sai địa chỉ máy chủ. Đặt CDS_URL hoặc dùng --url, ví dụ http://127.0.0.1:8765")
    if not re.fullmatch(r"[\x21-\x7e]+", key):
        parser.error("thiếu hoặc sai khóa API. Đặt CDS_API_KEY hoặc dùng --key")
    try:
        return args.func(Client(url, key), args)
    except (CdsError, OSError, http.client.HTTPException) as e:
        _say(f"Lỗi: {e}")
    except KeyboardInterrupt:
        _say("Đã dừng.")
    return 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
