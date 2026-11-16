import importlib.util
import json
import logging
import multiprocessing
import os
import queue
import shutil
import threading
import time
import traceback
from pathlib import Path

from psycopg.types.json import Jsonb

from .db import connect, job_dir, purge_archived

GENERIC_ERROR = "Không xử lý được ảnh. Vui lòng kiểm tra lại dữ liệu."
TIMEOUT_ERROR = "Việc chạy quá thời gian cho phép (120 phút)."
JOB_TIMEOUT_SECONDS = 120 * 60

log = logging.getLogger("cds.worker")


def _configure_rasterio_paths():
    spec = importlib.util.find_spec("rasterio")
    if spec is None or spec.origin is None:
        return

    package_dir = Path(spec.origin).resolve().parent
    data_dirs = {
        "PROJ_LIB": package_dir / "proj_data",
        "PROJ_DATA": package_dir / "proj_data",
        "GDAL_DATA": package_dir / "gdal_data",
    }
    for name, path in data_dirs.items():
        if not path.is_dir():
            continue
        current = os.environ.get(name)
        try:
            current_path = Path(current).resolve() if current else None
        except OSError:
            current_path = None
        if current_path != path:
            os.environ[name] = str(path)


def _child(before, after, out_dir, min_area_m2, q):
    # Chạy trong tiến trình con để lỗi nặng không làm sập máy chủ.
    _configure_rasterio_paths()
    try:
        from cds.algorithm import DataError, compute
    except Exception:
        q.put(("error", GENERIC_ERROR, traceback.format_exc()))
        return

    def progress(percent, step=""):
        q.put(("progress", float(percent) / 100, str(step)))

    try:
        result = compute(before, after, out_dir, min_area_m2, progress)
        q.put(("done", result))
    except DataError as e:
        q.put(("error", str(e)))
    except Exception:
        q.put(("error", GENERIC_ERROR, traceback.format_exc()))


def _child_flycam(images, out_dir, min_pixels, q):
    try:
        from cds.flycam import DataError, analyze_many
    except Exception:
        q.put(("error", GENERIC_ERROR, traceback.format_exc()))
        return

    def progress(percent, step=""):
        q.put(("progress", float(percent) / 100, str(step)))

    try:
        q.put(("done", analyze_many(images, out_dir, min_pixels, progress)))
    except DataError as e:
        q.put(("error", str(e)))
    except Exception:
        q.put(("error", GENERIC_ERROR, traceback.format_exc()))


def _child_sentinel2(params, out_dir, q, credentials_info=None, project=None):
    try:
        from cds.sentinel2.errors import EARTH_ENGINE_NOT_CONFIGURED_MESSAGE, EarthEngineNotConfigured
        from cds.sentinel2.pipeline import run_sentinel2
    except Exception as exc:
        log.error("Sentinel-2 worker import failed (%s): %s", type(exc).__name__, exc)
        q.put(("error", GENERIC_ERROR, traceback.format_exc()))
        return

    def progress(percent, step=""):
        q.put(("progress", float(percent) / 100, str(step)))

    try:
        if credentials_info is None:
            q.put(("done", run_sentinel2(params, out_dir, progress)))
            return
        q.put(
            (
                "done",
                run_sentinel2(
                    params,
                    out_dir,
                    progress,
                    credentials_info=credentials_info,
                    project=project,
                ),
            )
        )
    except EarthEngineNotConfigured as exc:
        log.warning("Sentinel-2 worker failed (%s): %s", type(exc).__name__, exc)
        q.put(("error", EARTH_ENGINE_NOT_CONFIGURED_MESSAGE, traceback.format_exc()))
    except Exception as exc:
        log.error("Sentinel-2 worker failed (%s): %s", type(exc).__name__, exc)
        q.put(("error", GENERIC_ERROR, traceback.format_exc()))


def _json_default(o):
    return o.item() if hasattr(o, "item") else str(o)


def _claim():
    with connect() as conn:
        return conn.execute(
            """UPDATE jobs SET status = 'running', started_at = now(), attempts = attempts + 1,
                      progress = 0, step = 'Đang bắt đầu', message = ''
               WHERE id = (SELECT id FROM jobs WHERE status = 'queued' AND archived_at IS NULL
                           ORDER BY queued_at FOR UPDATE SKIP LOCKED LIMIT 1)
               RETURNING id, job_type, params, created_by"""
        ).fetchone()


def _update(job_id, sql, *args):
    with connect() as conn:
        conn.execute(sql, (*args, job_id))


def _run(job):
    job_id = job["id"]
    d = job_dir(job_id)
    out_dir = d / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    params = job["params"] or {}

    ctx = multiprocessing.get_context("spawn")
    q = ctx.Queue()
    if job["job_type"] == "flycam":
        images = [
            (v["name"], str(d / "in" / k))
            for k, v in sorted(params.get("images", {}).items(), key=lambda kv: int(kv[0]))
        ]
        proc = ctx.Process(target=_child_flycam, args=(images, str(out_dir), params.get("min_pixels", 100), q))
    elif job["job_type"] == "sentinel2":
        credentials_info, project = None, None
        if job.get("created_by"):
            from .secrets import SecretStoreUnavailable, get_user_ee_credentials

            try:
                configured_credentials = get_user_ee_credentials(job["created_by"])
            except SecretStoreUnavailable as exc:
                log.error("Cannot load stored Earth Engine credentials (%s).", type(exc).__name__)
                _update(
                    job_id,
                    "UPDATE jobs SET status = 'failed', message = %s, finished_at = now() WHERE id = %s",
                    "Không thể đọc thông tin Earth Engine đã lưu.",
                )
                return
            if configured_credentials:
                credentials_info, project = configured_credentials
        proc = ctx.Process(
            target=_child_sentinel2,
            args=(params, str(out_dir), q, credentials_info, project),
        )
    elif job["job_type"] == "uav":
        proc = ctx.Process(
            target=_child,
            args=(str(d / "in" / "before"), str(d / "in" / "after"), str(out_dir), params.get("min_area_m2", 50), q),
        )
    else:
        _update(
            job_id,
            "UPDATE jobs SET status = 'failed', message = %s, finished_at = now() WHERE id = %s",
            "Loại việc không được hỗ trợ.",
        )
        return
    proc.start()
    deadline = time.monotonic() + JOB_TIMEOUT_SECONDS
    outcome = None
    while outcome is None:
        try:
            msg = q.get(timeout=1)
        except queue.Empty:
            if not proc.is_alive():
                outcome = ("error", GENERIC_ERROR)
            elif time.monotonic() > deadline:
                log.error("Việc %s chạy quá %d giây, dừng tiến trình tính", job_id, JOB_TIMEOUT_SECONDS)
                proc.terminate()
                outcome = ("error", TIMEOUT_ERROR)
            continue

        if msg[0] == "progress":
            _update(job_id, "UPDATE jobs SET progress = %s, step = %s WHERE id = %s", min(max(msg[1], 0), 1), msg[2])
        else:
            if msg[0] == "error" and len(msg) > 2:
                log.error("Lỗi ngoài dự kiến khi xử lý việc %s:\n%s", job_id, msg[2])
            outcome = msg

    proc.join(10)
    if proc.is_alive():
        proc.kill()

    if outcome[0] == "done":
        _update(
            job_id,
            """UPDATE jobs SET status = 'done', progress = 1, step = 'Hoàn thành',
                          result = %s, finished_at = now() WHERE id = %s""",
            Jsonb(outcome[1], dumps=lambda o: json.dumps(o, default=_json_default)),
        )
        shutil.rmtree(d / "in", ignore_errors=True)  # REQ-DATA-3: xóa ảnh gốc sau khi tính xong
    else:
        _update(
            job_id, "UPDATE jobs SET status = 'failed', message = %s, finished_at = now() WHERE id = %s", outcome[1]
        )


def _loop(stop: threading.Event):
    last_purge = float("-inf")
    while not stop.is_set():
        try:
            if time.monotonic() - last_purge > 3600:
                last_purge = time.monotonic()
                purge_archived()
            job = _claim()
            if job is None:
                stop.wait(2)
                continue
            try:
                _run(job)
            except Exception as exc:
                log.error("Lỗi khi xử lý việc %s (%s): %s", job["id"], type(exc).__name__, exc)
                _update(
                    job["id"],
                    "UPDATE jobs SET status = 'failed', message = %s, finished_at = now() WHERE id = %s",
                    GENERIC_ERROR,
                )
        except Exception:
            log.exception("Worker gặp lỗi khi lấy việc")
            stop.wait(5)


def start(stop: threading.Event) -> threading.Thread:
    with connect() as conn:
        conn.execute("UPDATE jobs SET status = 'queued' WHERE status = 'running'")
    t = threading.Thread(target=_loop, args=(stop,), daemon=True, name="cds-worker")
    t.start()
    return t
