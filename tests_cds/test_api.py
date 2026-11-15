import json
import urllib.parse
import uuid
from datetime import date

import psycopg
import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient

from cds import app as cds_app
from cds.app import create_app
from cds.db import connect, init_db

PASSWORD = "mat-khau-thu"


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


def make_user(admin=False):
    name = "t" + uuid.uuid4().hex[:10]
    with connect() as conn:
        conn.execute(
            "INSERT INTO users (username, password_hash, display_name, role) VALUES (%s, %s, %s, %s)",
            (name, PasswordHasher().hash(PASSWORD), name, "admin" if admin else "user"),
        )
    return name


def login(client, name, password=PASSWORD):
    return client.post("/api/auth/login", json={"username": name, "password": password})


def test_login_fail(client):
    r = login(client, make_user(), "sai")
    assert r.status_code == 401
    assert r.json()["error"]
    assert client.get("/api/auth/me").status_code == 401


def test_login_ok(client):
    name = make_user()
    r = login(client, name)
    assert r.status_code == 200
    assert r.json()["username"] == name
    assert "httponly" in r.headers["set-cookie"].lower()
    assert client.get("/api/auth/me").json()["role"] == "user"
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401


def test_create_job(client):
    login(client, make_user())
    r = client.post("/api/jobs", json={"job_type": "uav", "name": "Khu A"})
    assert r.status_code == 201
    body = r.json()
    assert body["job"]["status"] == "waiting_images"
    assert body["submit_url"].endswith("/submit")
    assert client.post("/api/jobs/" + body["job"]["job_id"] + "/submit").status_code == 400
    assert client.post("/api/jobs", json={"job_type": "sentinel2"}).status_code == 400
    assert client.get("/api/jobs?created_by=me").json()["total"] >= 1


def test_create_sentinel2_job_selects_pair_from_target_date(client, monkeypatch):
    username = make_user()
    login(client, username)
    aoi = {
        "type": "Polygon",
        "coordinates": [[[106.5, 20.5], [106.6, 20.5], [106.6, 20.6], [106.5, 20.6], [106.5, 20.5]]],
    }
    pair = {
        "target_date": "2026-11-11",
        "cloud_threshold_used": 25.0,
        "before": {"scene_id": "previous_scene", "date": "2025-11-06", "tide_level_m": 0.1},
        "after": {"scene_id": "current_scene", "date": "2026-11-05", "tide_level_m": 0.2},
        "tide_delta_m": 0.1,
        "tide_source": "Open-Meteo Marine",
        "warnings": [],
    }
    calls = []

    def select_pair(target_date, geometry, user_id, cloud_threshold, compare_date=None):
        calls.append((target_date.isoformat(), geometry, str(user_id), cloud_threshold, compare_date))
        return pair

    monkeypatch.setattr(cds_app, "_select_sentinel2_pair", select_pair)

    response = client.post(
        "/api/jobs",
        json={
            "job_type": "sentinel2",
            "name": "Mangrove change",
            "params": {"target_date": "2026-11-11", "aoi": aoi, "cloud_threshold": 25},
        },
    )

    assert response.status_code == 201
    job = response.json()["job"]
    assert job["params"]["before_date"] == "2025-11-06"
    assert job["params"]["after_date"] == "2026-11-05"
    assert job["params"]["before_scene_id"] == "previous_scene"
    assert job["params"]["after_scene_id"] == "current_scene"
    assert job["params"]["target_date"] == "2026-11-11"
    assert job["params"]["cloud_threshold"] == 25
    assert job["params"]["scene_pair"] == pair
    assert calls == [("2026-11-11", aoi, job["created_by"]["id"], 25, None)]
    submitted = client.post(f"/api/jobs/{job['job_id']}/submit")
    assert submitted.status_code == 200
    assert submitted.json()["job"]["status"] == "queued"


def test_create_sentinel2_job_with_compare_date(client, monkeypatch):
    username = make_user()
    login(client, username)
    aoi = {
        "type": "Polygon",
        "coordinates": [[[106.5, 20.5], [106.6, 20.5], [106.6, 20.6], [106.5, 20.6], [106.5, 20.5]]],
    }
    pair = {
        "target_date": "2026-10-16",
        "compare_date": "2025-11-25",
        "cloud_threshold_used": 20.0,
        "before": {"scene_id": "custom_prev_scene", "date": "2025-11-25", "tide_level_m": 0.3},
        "after": {"scene_id": "current_scene", "date": "2026-10-16", "tide_level_m": 0.35},
        "tide_delta_m": 0.05,
        "tide_source": "Open-Meteo Marine",
        "warnings": [],
    }
    calls = []

    def select_pair(target_date, geometry, user_id, cloud_threshold=20.0, compare_date=None):
        calls.append((target_date.isoformat(), geometry, str(user_id), cloud_threshold, compare_date))
        return pair

    monkeypatch.setattr(cds_app, "_select_sentinel2_pair", select_pair)

    response = client.post(
        "/api/jobs",
        json={
            "job_type": "sentinel2",
            "name": "Compare date job",
            "params": {
                "target_date": "2026-10-16",
                "compare_date": "2025-11-25",
                "aoi": aoi,
            },
        },
    )

    assert response.status_code == 201
    job = response.json()["job"]
    assert job["params"]["before_date"] == "2025-11-25"
    assert job["params"]["after_date"] == "2026-10-16"
    assert job["params"]["target_date"] == "2026-10-16"
    assert job["params"]["compare_date"] == "2025-11-25"
    assert job["params"]["scene_pair"] == pair
    assert calls[0][4] == date(2025, 11, 25)


def test_create_sentinel2_job_rejects_compare_date_on_or_after_target(client):
    login(client, make_user())
    aoi = {
        "type": "Polygon",
        "coordinates": [[[106.5, 20.5], [106.6, 20.5], [106.6, 20.6], [106.5, 20.6], [106.5, 20.5]]],
    }

    res_equal = client.post(
        "/api/jobs",
        json={
            "job_type": "sentinel2",
            "params": {"target_date": "2026-10-16", "compare_date": "2026-10-16", "aoi": aoi},
        },
    )
    assert res_equal.status_code == 400
    assert res_equal.json()["error"] == "Ngày so sánh phải trước ngày mục tiêu."

    res_after = client.post(
        "/api/jobs",
        json={
            "job_type": "sentinel2",
            "params": {"target_date": "2026-10-16", "compare_date": "2026-10-17", "aoi": aoi},
        },
    )
    assert res_after.status_code == 400
    assert res_after.json()["error"] == "Ngày so sánh phải trước ngày mục tiêu."


def test_create_sentinel2_job_rejects_out_of_range_cloud_threshold(client):
    login(client, make_user())
    aoi = {
        "type": "Polygon",
        "coordinates": [[[106.5, 20.5], [106.6, 20.5], [106.6, 20.6], [106.5, 20.6], [106.5, 20.5]]],
    }

    response = client.post(
        "/api/jobs",
        json={
            "job_type": "sentinel2",
            "params": {"target_date": "2026-11-11", "aoi": aoi, "cloud_threshold": 100.1},
        },
    )

    assert response.status_code == 400


def test_sentinel2_pair_api_uses_default_and_custom_cloud_threshold(client, monkeypatch):
    login(client, make_user())
    aoi = {
        "type": "Polygon",
        "coordinates": [[[106.5, 20.5], [106.6, 20.5], [106.6, 20.6], [106.5, 20.6], [106.5, 20.5]]],
    }
    calls = []

    def select_pair(target_date, geometry, user_id, cloud_threshold, compare_date=None):
        calls.append((target_date.isoformat(), geometry, str(user_id), cloud_threshold, compare_date))
        return {"cloud_threshold_used": cloud_threshold, "before": {}, "after": {}}

    monkeypatch.setattr(cds_app, "_select_sentinel2_pair", select_pair)

    default_response = client.get(
        "/api/sentinel2/pair",
        params={"date": "2026-11-11", "aoi": json.dumps(aoi)},
    )
    custom_response = client.get(
        "/api/sentinel2/pair",
        params={"date": "2026-11-11", "aoi": json.dumps(aoi), "cloud_threshold": 32.5},
    )
    compare_response = client.get(
        "/api/sentinel2/pair",
        params={"date": "2026-11-11", "compare_date": "2025-10-15", "aoi": json.dumps(aoi)},
    )
    invalid_response = client.get(
        "/api/sentinel2/pair",
        params={"date": "2026-11-11", "aoi": json.dumps(aoi), "cloud_threshold": 100.1},
    )
    invalid_compare = client.get(
        "/api/sentinel2/pair",
        params={"date": "2026-11-11", "compare_date": "2026-11-11", "aoi": json.dumps(aoi)},
    )

    assert default_response.status_code == 200
    assert default_response.json()["cloud_threshold_used"] == 20.0
    assert custom_response.status_code == 200
    assert custom_response.json()["cloud_threshold_used"] == 32.5
    assert compare_response.status_code == 200
    assert invalid_response.status_code == 400
    assert invalid_compare.status_code == 400
    assert invalid_compare.json()["error"] == "Ngày so sánh phải trước ngày mục tiêu."
    assert [call[3] for call in calls[:2]] == [20.0, 32.5]
    assert calls[2][4] == date(2025, 10, 15)


def test_delete_permission(client):
    login(client, make_user())
    job_id = client.post("/api/jobs", json={"job_type": "uav"}).json()["job"]["job_id"]
    login(client, make_user())
    assert client.get(f"/api/jobs/{job_id}").status_code == 200
    assert client.delete(f"/api/jobs/{job_id}").status_code == 403
    login(client, make_user(admin=True))
    assert client.delete(f"/api/jobs/{job_id}").status_code == 204
    assert client.get(f"/api/jobs/{job_id}").status_code == 404


def test_delete_archives_then_purges_after_7_days(client):
    from cds.db import job_dir, purge_archived

    login(client, make_user())
    job_id = client.post("/api/jobs", json={"job_type": "uav"}).json()["job"]["job_id"]
    (job_dir(job_id) / "out").mkdir(parents=True)
    (job_dir(job_id) / "out" / "x.txt").write_text("giu lai")
    assert client.delete(f"/api/jobs/{job_id}").status_code == 204
    # Owner can still access their archived job
    assert client.get(f"/api/jobs/{job_id}").status_code == 200
    # But job is hidden from list
    assert job_id not in [j["job_id"] for j in client.get("/api/jobs").json()["items"]]
    assert (job_dir(job_id) / "out" / "x.txt").exists()
    purge_archived()
    assert (job_dir(job_id) / "out" / "x.txt").exists()
    with connect() as conn:
        conn.execute("UPDATE jobs SET archived_at = now() - interval '8 days' WHERE id = %s", (job_id,))
    purge_archived()
    assert not job_dir(job_id).exists()


def test_job_save_unsave_and_expiration(client):
    owner = make_user()
    other = make_user()
    login(client, owner)
    job_id = client.post("/api/jobs", json={"job_type": "uav"}).json()["job"]["job_id"]

    # Ban đầu chưa hoàn thành: chưa lưu và chưa có hạn xóa
    res = client.get(f"/api/jobs/{job_id}").json()
    assert res["saved"] is False
    assert res["expires_at"] is None

    # Không thể lưu việc chưa hoàn thành
    assert client.post(f"/api/jobs/{job_id}/save").status_code == 400

    # Giả lập việc đã hoàn thành
    with connect() as conn:
        conn.execute("UPDATE jobs SET status = 'done', finished_at = now() WHERE id = %s", (job_id,))

    # Việc đã hoàn thành chưa lưu: hạn xóa là 7 ngày sau finished_at
    res = client.get(f"/api/jobs/{job_id}").json()
    assert res["saved"] is False
    assert res["expires_at"] is not None

    # Người khác không có quyền lưu
    login(client, other)
    assert client.post(f"/api/jobs/{job_id}/save").status_code == 403
    assert client.delete(f"/api/jobs/{job_id}/save").status_code == 403

    # Chủ việc lưu thành công: hạn xóa chuyển thành 30 ngày
    login(client, owner)
    save_res = client.post(f"/api/jobs/{job_id}/save")
    assert save_res.status_code == 200
    save_data = save_res.json()
    assert save_data["saved"] is True
    assert save_data["saved_at"] is not None
    assert save_data["expires_at"] is not None

    # Kiểm tra list_jobs trả về đúng trạng thái đã lưu
    items = client.get("/api/jobs").json()["items"]
    matched = [j for j in items if j["job_id"] == job_id]
    assert len(matched) == 1
    assert matched[0]["saved"] is True
    assert matched[0]["expires_at"] == save_data["expires_at"]

    # Chủ việc bỏ lưu thành công: chuyển về hạn 7 ngày sau finished_at
    unsave_res = client.delete(f"/api/jobs/{job_id}/save")
    assert unsave_res.status_code == 200
    unsave_data = unsave_res.json()
    assert unsave_data["saved"] is False
    assert unsave_data["saved_at"] is None
    assert unsave_data["expires_at"] == res["expires_at"]


def test_purge_saved_and_unsaved_jobs(client):
    from cds.db import job_dir, purge

    owner = make_user()
    login(client, owner)

    # Job 1: Hoàn thành 8 ngày trước, chưa lưu -> Phải bị xóa
    j1 = client.post("/api/jobs", json={"job_type": "uav"}).json()["job"]["job_id"]
    (job_dir(j1) / "out").mkdir(parents=True)
    (job_dir(j1) / "out" / "file1.txt").write_text("j1")
    with connect() as conn:
        conn.execute("UPDATE jobs SET status = 'done', finished_at = now() - interval '8 days' WHERE id = %s", (j1,))

    # Job 2: Hoàn thành 8 ngày trước, nhưng đã lưu 2 ngày trước -> KHÔNG bị xóa
    j2 = client.post("/api/jobs", json={"job_type": "uav"}).json()["job"]["job_id"]
    (job_dir(j2) / "out").mkdir(parents=True)
    (job_dir(j2) / "out" / "file2.txt").write_text("j2")
    with connect() as conn:
        conn.execute(
            "UPDATE jobs SET status = 'done', finished_at = now() - interval '8 days', saved_at = now() - interval '2 days' WHERE id = %s",
            (j2,),
        )

    # Job 3: Đã lưu 31 ngày trước -> Phải bị xóa
    j3 = client.post("/api/jobs", json={"job_type": "uav"}).json()["job"]["job_id"]
    (job_dir(j3) / "out").mkdir(parents=True)
    (job_dir(j3) / "out" / "file3.txt").write_text("j3")
    with connect() as conn:
        conn.execute(
            "UPDATE jobs SET status = 'done', finished_at = now() - interval '40 days', saved_at = now() - interval '31 days' WHERE id = %s",
            (j3,),
        )

    # Chạy purge
    purge()

    # Xác nhận kết quả trên đĩa và CSDL
    assert not job_dir(j1).exists()
    assert (job_dir(j2) / "out" / "file2.txt").exists()
    assert not job_dir(j3).exists()

    with connect() as conn:
        remaining = [r["id"] for r in conn.execute("SELECT id FROM jobs").fetchall()]
    assert uuid.UUID(j1) not in remaining
    assert uuid.UUID(j2) in remaining
    assert uuid.UUID(j3) not in remaining


def test_low_disk_blocks_new_jobs_and_uploads(client, monkeypatch):
    login(client, make_user())
    job_id = client.post("/api/jobs", json={"job_type": "uav"}).json()["job"]["job_id"]
    monkeypatch.setattr(cds_app, "free_bytes", lambda: 2 * 1024**3)
    r = client.post("/api/jobs", json={"job_type": "uav"})
    assert r.status_code == 507
    assert "3 GB" in r.json()["error"]
    assert (
        client.put(f"/api/jobs/{job_id}/images/before", content=b"x", headers={"x-file-name": "a.tif"}).status_code
        == 507
    )
    assert client.get("/api/health").json()["storage"]["low"] is True


def _png(color):
    import cv2
    import numpy as np

    ok, buf = cv2.imencode(".png", np.full((60, 80, 3), color, np.uint8))
    return buf.tobytes()


def _put(client, job_id, role, data, file_name, image_name=None):
    h = {"X-File-Name": urllib.parse.quote(file_name)}
    if image_name:
        h["X-Image-Name"] = urllib.parse.quote(image_name)
    return client.put(f"/api/jobs/{job_id}/images/{role}", content=data, headers=h)


def test_flycam_upload_and_run(client, tmp_path):
    from cds import worker

    login(client, make_user())
    r = client.post("/api/jobs", json={"job_type": "flycam", "params": {"min_pixels": 50}})
    assert r.status_code == 201
    job_id = r.json()["job"]["job_id"]
    assert r.json()["upload_urls"] == {}
    assert client.post(f"/api/jobs/{job_id}/submit").status_code == 400  # chưa có ảnh
    assert _put(client, job_id, "0", _png((110, 130, 150)), "x.png").status_code == 404
    assert _put(client, job_id, "101", _png((110, 130, 150)), "x.png").status_code == 404
    assert _put(client, job_id, "1", b"khong phai anh", "x.png").status_code == 400
    assert _put(client, job_id, "1", _png((110, 130, 150)), "dat_trong.png").status_code == 200
    assert _put(client, job_id, "2", _png((70, 150, 70)), "rung.png", "Rừng đước").status_code == 200
    j = client.get(f"/api/jobs/{job_id}").json()
    assert j["params"]["images"]["1"]["name"] == "dat_trong"  # không đặt tên thì lấy tên tệp
    assert j["params"]["images"]["2"]["name"] == "Rừng đước"
    assert client.post(f"/api/jobs/{job_id}/submit").json()["job"]["status"] == "queued"

    with connect() as conn:
        job = conn.execute("SELECT id, job_type, params FROM jobs WHERE id = %s", (job_id,)).fetchone()
    worker._run(job)
    done = client.get(f"/api/jobs/{job_id}").json()
    assert done["status"] == "done"
    assert done["areas"] is None
    assert [i["name"] for i in done["result"]["images"]] == ["dat_trong", "Rừng đước"]
    assert {
        "dat_trong.png",
        "dat_trong.json",
        "Rung_duoc.png",
        "Rung_duoc.json",
        "thong_ke.json",
        "flycam_khung_bao.csv",
        "flycam_khung_bao.shp",
        "flycam_khung_bao.zip",
    } <= set(done["files"])
    f = client.get(f"/api/jobs/{job_id}/files/Rung_duoc.json")
    assert f.status_code == 200 and f.json()["name"] == "Rừng đước"
    csv_resp = client.get(f"/api/jobs/{job_id}/files/flycam_khung_bao.csv?download=1")
    assert csv_resp.status_code == 200
    assert 'filename="flycam_khung_bao.csv"' in csv_resp.headers.get("content-disposition", "")
    assert client.get(f"/api/jobs/{job_id}/files/..%2Fx.json").status_code in (400, 404)
    assert client.get(f"/api/jobs/{job_id}/files/bao_cao.json").status_code == 404


def test_web_files_are_revalidated(client):
    for path in ("/", "/app.js"):
        r = client.get(path)
        assert r.status_code == 200
        assert r.headers["cache-control"] == "no-cache"
