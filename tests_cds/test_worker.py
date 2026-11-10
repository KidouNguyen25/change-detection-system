import logging
import queue
import uuid

from cds import algorithm, worker


def test_unexpected_child_error_includes_traceback(monkeypatch):
    def fail(*args):
        raise RuntimeError("lỗi nội bộ")

    monkeypatch.setattr(algorithm, "compute", fail)
    messages = queue.Queue()

    worker._child("truoc.tif", "sau.tif", "out", 50, messages)

    kind, message, traceback_text = messages.get_nowait()
    assert (kind, message) == ("error", worker.GENERIC_ERROR)
    assert "RuntimeError: lỗi nội bộ" in traceback_text


def test_run_logs_unexpected_child_traceback(tmp_path, monkeypatch, caplog):
    traceback_text = "Traceback (most recent call last):\nRuntimeError: lỗi nội bộ"

    class FakeQueue:
        def get(self, timeout):
            return "error", worker.GENERIC_ERROR, traceback_text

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

    monkeypatch.setattr(worker.multiprocessing, "get_context", lambda _: FakeContext())
    monkeypatch.setattr(worker, "_update", lambda *args: None)
    monkeypatch.setattr(worker, "job_dir", lambda _: tmp_path / "job")
    caplog.set_level(logging.ERROR, logger="cds.worker")

    worker._run({"id": uuid.uuid4(), "job_type": "uav", "params": {}})

    assert traceback_text in caplog.text


def _fake_context(message, alive=False):
    class FakeQueue:
        def get(self, timeout):
            return message

    class FakeProcess:
        def start(self):
            pass

        def is_alive(self):
            return alive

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


def test_run_removes_input_dir_after_done(tmp_path, monkeypatch):
    job_path = tmp_path / "job"
    (job_path / "in").mkdir(parents=True)
    (job_path / "in" / "before").write_bytes(b"x")
    monkeypatch.setattr(worker.multiprocessing, "get_context", lambda _: _fake_context(("done", {})))
    monkeypatch.setattr(worker, "_update", lambda *args: None)
    monkeypatch.setattr(worker, "job_dir", lambda _: job_path)

    worker._run({"id": uuid.uuid4(), "job_type": "uav", "params": {}})

    assert not (job_path / "in").exists()
    assert (job_path / "out").exists()


def test_run_keeps_input_dir_when_failed(tmp_path, monkeypatch):
    job_path = tmp_path / "job"
    (job_path / "in").mkdir(parents=True)
    monkeypatch.setattr(worker.multiprocessing, "get_context",
                        lambda _: _fake_context(("error", worker.GENERIC_ERROR)))
    monkeypatch.setattr(worker, "_update", lambda *args: None)
    monkeypatch.setattr(worker, "job_dir", lambda _: job_path)

    worker._run({"id": uuid.uuid4(), "job_type": "uav", "params": {}})

    assert (job_path / "in").exists()


def test_run_fails_job_after_timeout(tmp_path, monkeypatch):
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
    assert updates[-1][-1] == worker.TIMEOUT_ERROR


def test_so_o_toi_da_doc_tu_bien_moi_truong():
    import os
    import subprocess
    import sys

    code = "from cds.algorithm.thuat_toan import THAM_SO_MAC_DINH as P; print(P['so_o_toi_da'])"
    env = {**os.environ, "CDS_SO_O_TOI_DA": "4000000"}
    out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "4000000"
    env.pop("CDS_SO_O_TOI_DA")
    out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "16000000"
