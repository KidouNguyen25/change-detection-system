#!/usr/bin/env python3
"""Chạy việc thử UAV và Flycam bằng dữ liệu mẫu. Chỉ dùng thư viện chuẩn, không cần khóa Earth Engine.

Biến môi trường:
    CDS_URL        địa chỉ máy chủ, mặc định http://127.0.0.1:8765
    CDS_USERNAME   tên đăng nhập (bắt buộc)
    CDS_PASSWORD   mật khẩu (bắt buộc)
"""

import http.cookiejar
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

MAU = Path(__file__).parent
URL = os.environ.get("CDS_URL", "http://127.0.0.1:8765").rstrip("/")
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def call(method, path, payload=None, data=None, headers=None):
    h = dict(headers or {})
    if payload is not None:
        data = json.dumps(payload).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(URL + path, data=data, method=method, headers=h)
    try:
        with opener.open(req, timeout=120) as r:
            body = r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"Lỗi {e.code} tại {method} {path}: {e.read().decode(errors='replace')}")
    return json.loads(body) if body else {}


def upload(url, file):
    call(
        "PUT",
        url,
        data=file.read_bytes(),
        headers={"X-File-Name": file.name, "Content-Type": "application/octet-stream"},
    )


def wait(job_id, timeout=600):
    end = time.time() + timeout
    while time.time() < end:
        job = call("GET", f"/api/jobs/{job_id}")
        if job["status"] in ("done", "failed"):
            return job
        time.sleep(3)
    sys.exit(f"Việc {job_id} quá hạn chờ {timeout} giây.")


def run(job_type, name, files):
    created = call("POST", "/api/jobs", {"job_type": job_type, "name": name, "params": {}, "metadata": {}})
    job_id = created["job"]["job_id"]
    base = f"/api/jobs/{job_id}"
    if job_type == "uav":
        for role, file in zip(("before", "after"), files):
            upload(created["upload_urls"][role], file)
    else:
        for i, file in enumerate(files, 1):
            upload(f"{base}/images/{i}", file)
    call("POST", created["submit_url"])
    job = wait(job_id)
    print(f"{name}: {job['status']} (việc {job_id}), tệp kết quả: {', '.join(job.get('files') or [])}")
    return job["status"] == "done"


def main():
    user, password = os.environ.get("CDS_USERNAME"), os.environ.get("CDS_PASSWORD")
    if not user or not password:
        sys.exit("Đặt CDS_USERNAME và CDS_PASSWORD trước khi chạy.")
    call("POST", "/api/auth/login", {"username": user, "password": password})
    ok = run("uav", "Mẫu UAV", [MAU / "uav" / "before.tif", MAU / "uav" / "after.tif"])
    ok = run("flycam", "Mẫu Flycam", sorted((MAU / "flycam").glob("*.jpg"))) and ok
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
