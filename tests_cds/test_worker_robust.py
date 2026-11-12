import importlib.util
import logging
import os
from pathlib import Path
import queue
import subprocess
import sys
import uuid

from cds import algorithm, worker


def _context_for(message):
    class FakeQueue:
        def get(self, timeout):
            return message

    class FakeProcess:
        def start(self):
            pass

        def is_alive(self):
            return False

        def join(self, timeout):
            pass

        def kill(self):
            pass

    class FakeContext:
        def Queue(self):
            return FakeQueue()

        def Process(self, target, args):
            return FakeProcess()

    return FakeContext()


def test_worker_configures_rasterio_data_paths(monkeypatch):
    spec = importlib.util.find_spec("rasterio")
    assert spec is not None and spec.origin is not None
    package_dir = Path(spec.origin).resolve().parent

    for name in ("PROJ_LIB", "PROJ_DATA", "GDAL_DATA"):
        monkeypatch.setenv(name, "C:\\invalid\\proj-data")

    worker._configure_rasterio_paths()

    assert Path(os.environ["PROJ_LIB"]).resolve() == package_dir / "proj_data"
    assert Path(os.environ["PROJ_DATA"]).resolve() == package_dir / "proj_data"
    assert Path(os.environ["GDAL_DATA"]).resolve() == package_dir / "gdal_data"


def test_unexpected_child_error_is_logged_with_traceback(tmp_path, monkeypatch, caplog):
    def fail(*args):
        raise RuntimeError("lỗi nội bộ")

    monkeypatch.setattr(algorithm, "compute", fail)
    child_queue = queue.Queue()
    worker._child("truoc.tif", "sau.tif", "out", 50, child_queue)
    child_error = child_queue.get_nowait()

    monkeypatch.setattr(worker.multiprocessing, "get_context", lambda _: _context_for(child_error))
    monkeypatch.setattr(worker, "_update", lambda *args: None)
    monkeypatch.setattr(worker, "job_dir", lambda _: tmp_path / "job")
    caplog.set_level(logging.ERROR, logger="cds.worker")

    worker._run({"id": uuid.uuid4(), "job_type": "uav", "params": {}})

    assert "RuntimeError: lỗi nội bộ" in caplog.text
    assert "Traceback (most recent call last)" in caplog.text


def test_run_removes_input_dir_after_done(tmp_path, monkeypatch):
    job_path = tmp_path / "job"
    (job_path / "in").mkdir(parents=True)
    (job_path / "in" / "before").write_bytes(b"x")
    monkeypatch.setattr(worker.multiprocessing, "get_context", lambda _: _context_for(("done", {})))
    monkeypatch.setattr(worker, "_update", lambda *args: None)
    monkeypatch.setattr(worker, "job_dir", lambda _: job_path)

    worker._run({"id": uuid.uuid4(), "job_type": "uav", "params": {}})

    assert not (job_path / "in").exists()


def test_run_marks_job_failed_after_timeout(tmp_path, monkeypatch):
    stopped = []

    class FakeQueue:
        def get(self, timeout):
            raise queue.Empty

    class FakeProcess:
        def start(self):
            pass

        def is_alive(self):
            return not stopped

        def terminate(self):
            stopped.append(True)

        def join(self, timeout):
            pass

        def kill(self):
            pass

    class FakeContext:
        def Queue(self):
            return FakeQueue()

        def Process(self, target, args):
            return FakeProcess()

    updates = []
    monkeypatch.setattr(worker.multiprocessing, "get_context", lambda _: FakeContext())
    monkeypatch.setattr(worker, "_update", lambda *args: updates.append(args))
    monkeypatch.setattr(worker, "job_dir", lambda _: tmp_path / "job")
    monkeypatch.setattr(worker, "JOB_TIMEOUT_SECONDS", -1)

    worker._run({"id": uuid.uuid4(), "job_type": "uav", "params": {}})

    assert stopped
    assert "status = 'failed'" in updates[-1][1]
    assert updates[-1][-1] == worker.TIMEOUT_ERROR


def test_algorithm_reads_so_o_toi_da_from_environment():
    env = os.environ.copy()
    env["CDS_SO_O_TOI_DA"] = "4000000"
    code = "from cds.algorithm.thuat_toan import THAM_SO_MAC_DINH; print(THAM_SO_MAC_DINH['so_o_toi_da'])"

    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        check=True,
        env=env,
        text=True,
    )

    assert result.stdout.strip() == "4000000"
