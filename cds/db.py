import os
import shutil
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

SCHEMA = Path(__file__).with_name("schema.sql")


def data_dir() -> Path:
    return Path(os.environ.get("CDS_DATA_DIR", "data"))


def job_dir(job_id) -> Path:
    return data_dir() / "jobs" / str(job_id)


MIN_FREE_BYTES = 3 * 1024**3
ARCHIVE_DAYS = 7
UNSAVED_DAYS = 7
SAVED_DAYS = 30


def free_bytes() -> int:
    d = data_dir()
    d.mkdir(parents=True, exist_ok=True)
    return shutil.disk_usage(d).free


def purge() -> int:
    """Xóa vĩnh viễn việc hết hạn hoặc đã lưu trữ quá hạn (cả CSDL lẫn tệp).

    - Việc đã lưu trữ: quá ARCHIVE_DAYS (7) ngày kể từ archived_at.
    - Việc chưa lưu: quá UNSAVED_DAYS (7) ngày kể từ finished_at.
    - Việc đã lưu: quá SAVED_DAYS (30) ngày kể từ saved_at.
    """
    with connect() as conn:
        rows = conn.execute(
            """
            DELETE FROM jobs
            WHERE (archived_at IS NOT NULL AND archived_at < now() - make_interval(days => %s))
               OR (finished_at IS NOT NULL AND saved_at IS NULL AND finished_at < now() - make_interval(days => %s))
               OR (saved_at IS NOT NULL AND saved_at < now() - make_interval(days => %s))
            RETURNING id
            """,
            (ARCHIVE_DAYS, UNSAVED_DAYS, SAVED_DAYS),
        ).fetchall()
    for r in rows:
        shutil.rmtree(job_dir(r["id"]), ignore_errors=True)
    return len(rows)


purge_archived = purge


def connect() -> psycopg.Connection:
    dsn = os.environ.get("CDS_DATABASE_URL", "postgresql://cds:cds@localhost:5432/cds")
    return psycopg.connect(dsn, row_factory=dict_row, connect_timeout=5)


def init_db() -> str:
    with connect() as conn:
        conn.execute(SCHEMA.read_text(encoding="utf-8"))
        info = conn.info
        host = info.host or "localhost"
        port = f":{info.port}" if info.port else ""
        return f"{host}{port}/{info.dbname}"
