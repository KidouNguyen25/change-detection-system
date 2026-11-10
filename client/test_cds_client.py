"""Kiểm thử cds_client với máy chủ giả chạy thật trên 127.0.0.1, không dùng mạng ngoài."""

import json
import os
import socket
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

import pytest

import cds_client

KEY = "cds_testkey123"
LABELS = {
    "waiting_images": "Chờ tải ảnh",
    "queued": "Trong hàng đợi",
    "running": "Đang tính",
    "done": "Hoàn thành",
    "failed": "Lỗi",
}
PROGRESS = {"waiting_images": 0.0, "queued": 0.0, "running": 0.5, "done": 1.0, "failed": 0.5}
FAIL_TEXT = "Ảnh không chồng lấp."
IMAGE = bytes(range(256)) * 6144  # 1,5 MiB: một khối đầy và một nửa khối
ZIP = b"PK-" + bytes(range(256)) * 10240  # hơn 2,5 MiB: nhiều khối tải xuống


class Fake:
    """Trạng thái của máy chủ giả."""

    def __init__(self):
        self.jobs = {}
        self.created = []
        self.requests = []
        self.queries = []
        self.sequence = ["queued", "running", "done"]  # trạng thái trả lần lượt sau khi submit
        self.files = {"ket_qua.zip": ZIP, "bao_cao.json": b'{"ok": true}'}
        self.upload_error = None  # (mã, thông điệp)

    def add_job(self, status="done", progress=None, error=None, name="Khu A"):
        job_id = str(uuid.uuid4())
        self.jobs[job_id] = {
            "job_id": job_id,
            "name": name,
            "status": status,
            "progress": PROGRESS[status] if progress is None else progress,
            "error": error,
            "created_at": "2026-11-09T07:30:00Z",
            "uploads": {},
            "sequence": None,
            "polls": 0,
        }
        return job_id

    def view(self, job):
        keys = ("job_id", "name", "status", "progress", "error", "created_at")
        return {**{k: job[k] for k in keys}, "status_label": LABELS[job["status"]]}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, payload=None, raw=None):
        body = raw if raw is not None else b"" if payload is None else json.dumps(payload).encode()
        self.send_response(code)
        if code != 204:
            self.send_header("Content-Type", "application/json" if raw is None else "application/octet-stream")
            self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = do_POST = do_PUT = do_DELETE = lambda self: self.route(self.command)

    def route(self, method):
        fake = self.server.fake
        url = urlsplit(self.path)
        fake.requests.append((method, self.path))
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        if self.headers.get("Authorization") != f"Bearer {KEY}":
            return self.reply(401, {"error": "Chưa đăng nhập hoặc phiên đã hết hạn."})
        parts = url.path.strip("/").split("/")[2:]  # sau /api/jobs
        if not parts:
            if method == "POST":
                fake.created.append(json.loads(body))
                job_id = fake.add_job("waiting_images", name=fake.created[-1].get("name", ""))
                base = f"/api/jobs/{job_id}"
                return self.reply(
                    201,
                    {
                        "job": fake.view(fake.jobs[job_id]),
                        "upload_urls": {"before": f"{base}/images/before", "after": f"{base}/images/after"},
                        "submit_url": f"{base}/submit",
                    },
                )
            fake.queries.append(parse_qs(url.query))
            items = [fake.view(j) for j in reversed(list(fake.jobs.values()))]
            return self.reply(200, {"items": items, "total": len(items), "limit": 50, "offset": 0})
        job = fake.jobs.get(parts[0])
        if job is None:
            return self.reply(404, {"error": "Không tìm thấy việc."})
        if len(parts) == 1 and method == "GET":
            if job["sequence"]:
                status = job["sequence"][min(job["polls"], len(job["sequence"]) - 1)]
                job.update(status=status, progress=PROGRESS[status], error=FAIL_TEXT if status == "failed" else None)
                job["polls"] += 1
            return self.reply(200, fake.view(job))
        if len(parts) == 1 and method == "DELETE":
            del fake.jobs[parts[0]]
            return self.reply(204)
        if parts[1] == "images" and method == "PUT":
            if fake.upload_error:
                return self.reply(fake.upload_error[0], {"error": fake.upload_error[1]})
            job["uploads"][parts[2]] = {"name": unquote(self.headers["X-File-Name"]), "data": body, "length": length}
            return self.reply(200, {"job_id": parts[0], "role": parts[2]})
        if parts[1] == "submit" and method == "POST":
            if "after" not in job["uploads"]:
                return self.reply(400, {"error": "Chưa có ảnh sau."})
            job.update(status="queued", sequence=list(fake.sequence), polls=0)
            return self.reply(200, {"job": fake.view(job)})
        if parts[1] == "files" and method == "GET":
            if parts[2] not in fake.files:
                return self.reply(404, {"error": "Không có tệp này."})
            return self.reply(200, raw=fake.files[parts[2]])
        return self.reply(404, {"error": "Không tìm thấy."})


@pytest.fixture
def fake(monkeypatch):
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.fake = Fake()
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()
    monkeypatch.setenv("CDS_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setenv("CDS_API_KEY", KEY)
    yield server.fake
    server.shutdown()
    server.server_close()
    thread.join()


def run(*argv):
    return cds_client.main([str(a) for a in argv])


@pytest.fixture
def images(tmp_path):
    before, after = tmp_path / "truoc.tif", tmp_path / "ảnh sau.tif"
    before.write_bytes(IMAGE)
    after.write_bytes(IMAGE[::-1])
    return before, after


# ---- submit ----


def test_submit_uploads_both_images_and_prints_only_job_id(fake, images, capsys):
    before, after = images
    code = run(
        "submit",
        before,
        after,
        "--name",
        "Khu A",
        "--min-area",
        "25",
        "--area-name",
        "Khu A",
        "--operator",
        "Nguyễn Văn A",
        "--organization",
        "Đơn vị A",
    )
    out, err = capsys.readouterr()
    (job_id,) = fake.jobs
    assert code == 0
    assert out == job_id + "\n"
    assert fake.created == [
        {
            "job_type": "uav",
            "name": "Khu A",
            "params": {"min_area_m2": 25},
            "metadata": {"area_name": "Khu A", "operator_name": "Nguyễn Văn A", "organization": "Đơn vị A"},
        }
    ]
    uploads = fake.jobs[job_id]["uploads"]
    assert uploads["before"] == {"name": "truoc.tif", "data": IMAGE, "length": len(IMAGE)}
    assert uploads["after"]["name"] == "ảnh sau.tif"  # X-File-Name mã hóa URL rồi giải mã đúng
    assert uploads["after"]["data"] == IMAGE[::-1]
    assert fake.jobs[job_id]["status"] == "queued"
    assert "66%" in err and "100%" in err  # tải theo khối 1 MiB trên tệp 1,5 MiB
    assert KEY not in out + err


def test_submit_without_optional_fields_sends_empty_params(fake, images, capsys):
    assert run("submit", *images) == 0
    assert fake.created == [{"job_type": "uav", "params": {}, "metadata": {}}]


def test_submit_wait_returns_zero_when_done(fake, images, capsys):
    code = run("submit", *images, "--wait", "--interval", "0.01")
    out, err = capsys.readouterr()
    assert code == 0
    assert out == next(iter(fake.jobs)) + "\n"
    assert "Hoàn thành (100%)" in err


def test_submit_wait_returns_one_when_failed(fake, images, capsys):
    fake.sequence = ["running", "failed"]
    code = run("submit", *images, "--wait", "--interval", "0.01")
    out, err = capsys.readouterr()
    assert code == 1
    assert out == next(iter(fake.jobs)) + "\n"
    assert FAIL_TEXT in err


def test_submit_missing_image_makes_no_request(fake, tmp_path, capsys):
    code = run("submit", tmp_path / "khong_co.tif", tmp_path / "cung_khong.tif")
    assert code == 1
    assert "Không thấy tệp ảnh" in capsys.readouterr().err
    assert fake.requests == []


def test_submit_upload_error_shows_server_text_and_job_id(fake, images, capsys):
    fake.upload_error = (400, "Không đọc được ảnh. Hãy dùng tệp GeoTIFF.")
    code = run("submit", *images)
    out, err = capsys.readouterr()
    (job_id,) = fake.jobs
    assert code == 1
    assert out == ""
    assert "Lỗi: Không đọc được ảnh. Hãy dùng tệp GeoTIFF." in err
    assert job_id in err


# ---- status, list, wait ----


def test_status_prints_label_progress_and_error(fake, capsys):
    running = fake.add_job("running", progress=0.42)
    failed = fake.add_job("failed", error=FAIL_TEXT)
    assert run("status", running) == 0
    assert capsys.readouterr().out == "Trạng thái: Đang tính\nTiến độ: 42%\n"
    assert run("status", failed) == 0
    out = capsys.readouterr().out
    assert "Trạng thái: Lỗi" in out and f"Lỗi: {FAIL_TEXT}" in out


def test_list_prints_table_and_sends_filters(fake, capsys):
    first = fake.add_job("done", name="Khu A")
    second = fake.add_job("running", name="Khu B")
    assert run("list", "--limit", "5", "--status", "done", "--mine") == 0
    lines = capsys.readouterr().out.splitlines()
    assert fake.queries == [{"limit": ["5"], "status": ["done"], "created_by": ["me"]}]
    assert lines[0].startswith("ID") and "Trạng thái" in lines[0]
    assert lines[1].split(None, 1)[0] == second and "Đang tính" in lines[1] and "Khu B" in lines[1]
    assert lines[2].split(None, 1)[0] == first and "Hoàn thành" in lines[2]
    assert "2026-11-09T07:30:00Z" in lines[1]


def test_list_empty(fake, capsys):
    assert run("list") == 0
    assert capsys.readouterr().out == "Không có việc nào.\n"
    assert fake.queries == [{"limit": ["50"]}]


def test_wait_done_failed_and_timeout(fake, capsys):
    done = fake.add_job("queued")
    fake.jobs[done]["sequence"] = ["queued", "running", "done"]
    assert run("wait", done, "--interval", "0.01") == 0
    err = capsys.readouterr().err
    assert err.index("Trong hàng đợi") < err.index("Đang tính") < err.index("Hoàn thành")

    failed = fake.add_job("queued")
    fake.jobs[failed]["sequence"] = ["running", "failed"]
    assert run("wait", failed, "--interval", "0.01") == 1
    assert FAIL_TEXT in capsys.readouterr().err

    stuck = fake.add_job("running")
    fake.jobs[stuck]["sequence"] = ["running"]
    assert run("wait", stuck, "--interval", "0.02", "--timeout", "0.2") == 1
    assert "Hết thời gian chờ" in capsys.readouterr().err


# ---- download ----


def test_download_default_file_in_chunks(fake, tmp_path, capsys):
    job_id = fake.add_job()
    out_dir = tmp_path / "ra"
    assert run("download", job_id, "--out", out_dir) == 0
    out, err = capsys.readouterr()
    assert out == f"{out_dir / 'ket_qua.zip'}\n"
    assert (out_dir / "ket_qua.zip").read_bytes() == ZIP
    assert [p.name for p in out_dir.iterdir()] == ["ket_qua.zip"]  # không để lại .part
    assert fake.requests == [("GET", f"/api/jobs/{job_id}/files/ket_qua.zip?download=1")]
    assert "100%" in err


def test_download_several_files(fake, tmp_path, capsys):
    job_id = fake.add_job()
    assert run("download", "--out", tmp_path, job_id, "bao_cao.json", "ket_qua.zip") == 0
    assert capsys.readouterr().out.splitlines() == [str(tmp_path / "bao_cao.json"), str(tmp_path / "ket_qua.zip")]
    assert (tmp_path / "bao_cao.json").read_bytes() == b'{"ok": true}'


@pytest.mark.parametrize("name", ["../thoat.zip", "con/thoat.zip", "..", ".", "C:thoat.zip", "..\\thoat.zip"])
def test_download_refuses_names_outside_directory(fake, tmp_path, capsys, name):
    job_id = fake.add_job()
    out_dir = tmp_path / "ra"
    assert run("download", "--out", out_dir, job_id, "ket_qua.zip", name) == 1
    assert "ngoài thư mục đích" in capsys.readouterr().err
    assert fake.requests == []  # từ chối trước khi gọi mạng
    assert not out_dir.exists()


def test_download_missing_file_shows_server_error(fake, tmp_path, capsys):
    job_id = fake.add_job()
    assert run("download", job_id, "bao_cao.pdf", "--out", tmp_path) == 1
    assert "Lỗi: Không có tệp này." in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []


# ---- delete ----


def test_delete_with_yes(fake, capsys):
    job_id = fake.add_job()
    assert run("delete", job_id, "--yes") == 0
    assert fake.jobs == {}
    assert job_id in capsys.readouterr().out


@pytest.mark.parametrize("answer, deleted", [("y", True), ("c", True), ("n", False), ("", False)])
def test_delete_asks_for_confirmation(fake, capsys, monkeypatch, answer, deleted):
    job_id = fake.add_job()
    monkeypatch.setattr("builtins.input", lambda *a: answer)
    assert run("delete", job_id) == (0 if deleted else 1)
    assert (job_id not in fake.jobs) is deleted
    assert "Không thể hoàn tác" in capsys.readouterr().err


def test_delete_without_terminal_cancels(fake, monkeypatch):
    job_id = fake.add_job()

    def eof(*args):
        raise EOFError

    monkeypatch.setattr("builtins.input", eof)
    assert run("delete", job_id) == 1
    assert job_id in fake.jobs


# ---- lỗi và cấu hình ----


def test_http_401_has_fixed_message_and_never_leaks_key(fake, capsys):
    job_id = fake.add_job()
    assert run("--key", "cds_saimatkhau", "status", job_id) == 1
    out, err = capsys.readouterr()
    assert err == "Lỗi: Khóa API không hợp lệ hoặc đã hết hạn.\n"
    assert "cds_saimatkhau" not in out + err


def test_server_error_text_is_shown(fake, capsys):
    assert run("status", uuid.uuid4()) == 1
    assert capsys.readouterr().err == "Lỗi: Không tìm thấy việc.\n"


def test_connection_refused_is_a_clear_error(monkeypatch, capsys):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    monkeypatch.setenv("CDS_API_KEY", KEY)
    assert run("--url", f"http://127.0.0.1:{port}", "list") == 1
    err = capsys.readouterr().err
    assert err.startswith(f"Lỗi: Không kết nối được tới http://127.0.0.1:{port}")
    assert "Traceback" not in err


def test_url_flag_overrides_env_and_trailing_slash_is_dropped(fake, monkeypatch, capsys):
    job_id = fake.add_job()
    real = os.environ["CDS_URL"]
    monkeypatch.setenv("CDS_URL", "http://127.0.0.1:1")
    assert run("--url", real + "/", "--key", KEY, "status", job_id) == 0
    assert "Trạng thái: Hoàn thành" in capsys.readouterr().out


def test_non_json_error_falls_back_to_http_status(fake, monkeypatch, capsys):
    monkeypatch.setattr(Handler, "route", lambda self, method: self.reply(502, raw=b"<html>Bad Gateway</html>"))
    assert run("list") == 1
    assert capsys.readouterr().err == "Lỗi: Máy chủ trả về lỗi HTTP 502.\n"


@pytest.mark.parametrize(
    "env, argv",
    [
        ({"CDS_URL": None}, ["list"]),
        ({"CDS_URL": "127.0.0.1:8765"}, ["list"]),
        ({"CDS_API_KEY": None}, ["list"]),
        ({"CDS_API_KEY": "cds_có\ndấu"}, ["list"]),
        ({}, []),
        ({}, ["status", "khong-phai-uuid"]),
        ({}, ["submit", "chi-mot-anh.tif"]),
        ({}, ["list", "--limit", "0"]),
        ({}, ["wait", str(uuid.uuid4()), "--interval", "-1"]),
        ({}, ["submit", "a.tif", "b.tif", "--min-area", "abc"]),
    ],
)
def test_bad_usage_exits_with_two(monkeypatch, capsys, env, argv):
    monkeypatch.setenv("CDS_URL", "http://127.0.0.1:8765")
    monkeypatch.setenv("CDS_API_KEY", KEY)
    for name, value in env.items():
        if value is None:
            monkeypatch.delenv(name)
        else:
            monkeypatch.setenv(name, value)
    with pytest.raises(SystemExit) as exc:
        run(*argv)
    assert exc.value.code == 2
    assert KEY not in capsys.readouterr().err
