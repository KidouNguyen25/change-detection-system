import pytest

from ndvi_change import errors


class FakeHttp(Exception):
    def __init__(self, msg, status):
        super().__init__(msg)
        self.status_code = status


@pytest.mark.parametrize("exc,kind", [
    (Exception("invalid_grant: Token has been expired or revoked"), errors.AUTH),
    (FakeHttp("nope", 401), errors.AUTH),
    (Exception("Quota exceeded for quota metric"), errors.QUOTA),
    (FakeHttp("slow down", 429), errors.QUOTA),
    (FakeHttp("Too many concurrent aggregations", 400), errors.QUOTA),
    (Exception("User memory capacity exceeded"), errors.MEMORY),
    (FakeHttp("Permission denied", 403), errors.PERMISSION),
    (FakeHttp("backend", 503), errors.TRANSIENT),
    (Exception("Connection reset by peer"), errors.TRANSIENT),
    (Exception("something else"), errors.OTHER),
])
def test_classify(exc, kind):
    assert errors.classify(exc) == kind


def test_friendly_message_has_original():
    msg = errors.friendly_message(FakeHttp("boom", 429), "Tải tile 3/9")
    assert "Tải tile 3/9" in msg and "boom" in msg and "quota" in msg.lower()


def test_retry_succeeds_after_transient():
    calls = []

    def f():
        calls.append(1)
        if len(calls) < 3:
            raise FakeHttp("x", 503)
        return "ok"

    assert errors.retry_call(f, sleep=lambda s: None) == "ok"
    assert len(calls) == 3


def test_retry_no_retry_on_auth():
    calls = []

    def f():
        calls.append(1)
        raise FakeHttp("x", 401)

    with pytest.raises(FakeHttp):
        errors.retry_call(f, sleep=lambda s: None)
    assert len(calls) == 1


def test_retry_gives_up():
    def f():
        raise FakeHttp("x", 429)

    with pytest.raises(FakeHttp):
        errors.retry_call(f, attempts=2, sleep=lambda s: None)
