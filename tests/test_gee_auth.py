import json

import pytest

ee = pytest.importorskip("ee")

from ndvi_change.gee_core import read_service_account  # noqa: E402


def _write(tmp_path, data):
    path = tmp_path / "key.json"
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return str(path)


def test_read_service_account(tmp_path):
    path = _write(tmp_path, {"type": "service_account", "client_email": "a@p.iam.gserviceaccount.com",
                             "project_id": "my-proj", "private_key": "x"})
    assert read_service_account(path) == ("a@p.iam.gserviceaccount.com", "my-proj")


@pytest.mark.parametrize("data", ["not json", {"type": "authorized_user", "client_id": "x"},
                                  {"type": "service_account"}])
def test_read_service_account_invalid(tmp_path, data):
    with pytest.raises(ValueError):
        read_service_account(_write(tmp_path, data))
