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
