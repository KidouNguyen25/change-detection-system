"""Phan loai loi Earth Engine thanh thong bao de hieu cho nguoi dung.

Khong import ee hay QGIS nen test duoc doc lap.
"""

import time

AUTH = "auth"
QUOTA = "quota"
MEMORY = "memory"
TRANSIENT = "transient"
PERMISSION = "permission"
OTHER = "other"

MESSAGES = {
    AUTH: (
        "Token đăng nhập Earth Engine đã hết hạn hoặc không hợp lệ.\n"
        "Cách xử lý: chạy lại 'earthengine authenticate' để lấy token mới "
        "(hoặc chạy lại install.bat), rồi chạy lại công cụ. "
        "Nếu dùng Service Account key, kiểm tra file key còn hiệu lực, chưa bị xoá/vô hiệu hoá."
    ),
    QUOTA: (
        "Đã hết hạn mức (quota) Earth Engine hoặc bị giới hạn số request.\n"
        "Cách xử lý: đợi vài phút rồi chạy lại; giảm vùng nghiên cứu hoặc tăng độ phân giải (m); "
        "kiểm tra hạn mức của project tại Google Cloud Console → Earth Engine quota."
    ),
    MEMORY: (
        "Earth Engine hết bộ nhớ khi tính vùng này.\n"
        "Cách xử lý: chia vùng nghiên cứu nhỏ hơn, tăng độ phân giải (m) hoặc giảm bán kính làm mượt."
    ),
    PERMISSION: (
        "Tài khoản/project không có quyền dùng Earth Engine.\n"
        "Cách xử lý: kiểm tra project đã đăng ký Earth Engine và đã bật Earth Engine API; "
        "service account cần vai trò 'Earth Engine Resource Viewer' trở lên."
    ),
    TRANSIENT: "Earth Engine tạm thời không phản hồi (lỗi mạng hoặc máy chủ quá tải).",
}

_PATTERNS = (
    (AUTH, ("invalid_grant", "refresh", "token has been expired", "token expired", "invalid credentials",
            "authenticate", "credentials", "unauthenticated", "invalid_client", "reauth")),
    (QUOTA, ("quota", "too many requests", "rate limit", "rate_limit", "resource_exhausted",
             "too many concurrent", "limit exceeded")),
    (MEMORY, ("memory capacity exceeded", "user memory limit", "out of memory")),
    (PERMISSION, ("permission denied", "not signed up", "not registered", "access denied",
                  "has not been used in project", "api has not been enabled")),
    (TRANSIENT, ("timed out", "timeout", "deadline", "connection", "temporarily", "unavailable",
                 "internal error", "backend error", "try again", "reset by peer", "bad gateway")),
)

_STATUS = {401: AUTH, 429: QUOTA, 403: PERMISSION, 408: TRANSIENT, 500: TRANSIENT, 502: TRANSIENT,
           503: TRANSIENT, 504: TRANSIENT}


def _status_code(exc):
    for attr in ("status_code", "code"):
        value = getattr(exc, attr, None)
        if isinstance(value, int):
            return value
    resp = getattr(exc, "resp", None)
    status = getattr(resp, "status", None)
    return status if isinstance(status, int) else None


def classify(exc):
    """Tra ve mot trong AUTH, QUOTA, MEMORY, PERMISSION, TRANSIENT, OTHER."""
    text = "{} {}".format(type(exc).__name__, exc).lower()
    # Memory/quota text beats a generic HTTP status (EE returns 400 for memory).
    for kind, words in _PATTERNS:
        if kind in (MEMORY, QUOTA) and any(w in text for w in words):
            return kind
    status = _status_code(exc)
    if status in _STATUS:
        kind = _STATUS[status]
        # 403 is also used for quota; text already checked above.
        return kind
    for kind, words in _PATTERNS:
        if any(w in text for w in words):
            return kind
    return OTHER


def is_retryable(exc):
    return classify(exc) in (QUOTA, TRANSIENT)


def friendly_message(exc, context=""):
    """Thong bao tieng Viet kem loi goc."""
    kind = classify(exc)
    head = MESSAGES.get(kind, "Lỗi Earth Engine.")
    prefix = context + ": " if context else ""
    return "{}{}\n\nChi tiết lỗi gốc: {}".format(prefix, head, exc)


def retry_call(func, attempts=4, base_delay=2.0, is_canceled=None, on_retry=None, sleep=time.sleep):
    """Goi func(); thu lai voi backoff luy thua khi loi quota/tam thoi.

    Loi khac (dac biet la AUTH) duoc nem ngay de khong phi thoi gian.
    """
    for attempt in range(1, attempts + 1):
        try:
            return func()
        except Exception as exc:  # noqa: BLE001 - phan loai ben duoi
            if attempt >= attempts or not is_retryable(exc):
                raise
            delay = base_delay * (2 ** (attempt - 1))
            if on_retry:
                on_retry(attempt, delay, exc)
            waited = 0.0
            while waited < delay:
                if is_canceled and is_canceled():
                    raise
                step = min(1.0, delay - waited)
                sleep(step)
                waited += step
