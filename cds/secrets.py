"""Encryption and per-user access for Earth Engine service-account credentials."""

import base64
import hashlib
import json
import os
from typing import Any
from uuid import UUID

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


class SecretStoreUnavailable(RuntimeError):
    """The master key is missing or stored ciphertext cannot be decrypted."""


class UnreadableSecretError(SecretStoreUnavailable):
    """Stored secret cannot be decrypted or read with the current key."""


UNREADABLE_EE_KEY_MESSAGE = "Khóa Earth Engine đã lưu không còn đọc được. Vào Hồ sơ và tải lại tệp JSON khóa."


def _master_key() -> bytes:
    try:
        key = os.environ.get("CDS_SECRETS_KEY", "").encode("ascii")
        raw = base64.b64decode(key, altchars=b"-_", validate=True)
        if len(raw) != 32:
            raise ValueError
        Fernet(key)
    except (ValueError, TypeError, UnicodeError):
        raise SecretStoreUnavailable("Kho mã hóa bí mật chưa được cấu hình.") from None
    return raw


def has_master_key() -> bool:
    try:
        _master_key()
    except SecretStoreUnavailable:
        return False
    return True


def _fernet_for_user(user_id: UUID | str) -> Fernet:
    derived_key = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=b"cds-user-secrets-v1",
        info=b"earth-engine:" + str(user_id).encode("ascii"),
    ).derive(_master_key())
    return Fernet(base64.urlsafe_b64encode(derived_key))


def encrypt_secret(plaintext: str, user_id: UUID | str) -> str:
    return _fernet_for_user(user_id).encrypt(plaintext.encode("utf-8")).decode("ascii")


def decrypt_secret(ciphertext: str, user_id: UUID | str) -> str:
    try:
        return _fernet_for_user(user_id).decrypt(ciphertext.encode("ascii")).decode("utf-8")
    except SecretStoreUnavailable:
        raise
    except (InvalidToken, UnicodeError, ValueError):
        raise UnreadableSecretError(UNREADABLE_EE_KEY_MESSAGE) from None


def generate_key_fingerprint(service_account_info: dict[str, Any]) -> str:
    identifier = (
        f"{service_account_info['client_email']}:{service_account_info['project_id']}:"
        f"{service_account_info['private_key_id']}"
    )
    return hashlib.sha256(identifier.encode("utf-8")).hexdigest()[:16]


def validate_service_account_json(json_str: str) -> dict[str, Any]:
    try:
        data = json.loads(json_str)
    except (json.JSONDecodeError, TypeError):
        raise ValueError("JSON không hợp lệ.") from None

    required_fields = ("type", "project_id", "private_key_id", "private_key", "client_email")
    if not isinstance(data, dict) or any(
        not isinstance(data.get(field), str) or not data[field] for field in required_fields
    ):
        raise ValueError("JSON thiếu trường service account bắt buộc.")
    if data["type"] != "service_account":
        raise ValueError("JSON không phải service account.")
    if not data["private_key"].startswith("-----BEGIN PRIVATE KEY-----") or not data["private_key"].strip().endswith(
        "-----END PRIVATE KEY-----"
    ):
        raise ValueError("private_key không đúng định dạng PEM.")
    return data


def get_user_ee_credentials(user_id: UUID | str) -> tuple[dict[str, Any], str] | None:
    from .db import connect

    with connect() as conn:
        row = conn.execute(
            """SELECT ciphertext, ee_project FROM user_secrets
               WHERE user_id = %s AND kind = 'earth_engine'""",
            (user_id,),
        ).fetchone()
    if row is None:
        return None

    try:
        plaintext = decrypt_secret(row["ciphertext"], user_id)
        service_account_info = validate_service_account_json(plaintext)
    except UnreadableSecretError:
        raise
    except ValueError:
        raise UnreadableSecretError(UNREADABLE_EE_KEY_MESSAGE) from None
    except SecretStoreUnavailable:
        raise
    return service_account_info, row["ee_project"]
