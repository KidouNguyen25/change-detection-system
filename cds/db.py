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


def free_bytes() -> int:
    d = data_dir()
    d.mkdir(parents=True, exist_ok=True)
    return shutil.disk_usage(d).free


def purge_archived() -> int:
    """Xóa vĩnh viễn việc đã lưu trữ quá ARCHIVE_DAYS ngày (cả CSDL lẫn tệp)."""
    with connect() as conn:
        rows = conn.execute(
            "DELETE FROM jobs WHERE archived_at < now() - make_interval(days => %s) RETURNING id", (ARCHIVE_DAYS,)
        ).fetchall()
    for r in rows:
        shutil.rmtree(job_dir(r["id"]), ignore_errors=True)
    return len(rows)


def connect() -> psycopg.Connection:
    dsn = os.environ.get("CDS_DATABASE_URL", "postgresql://cds:cds@localhost:5432/cds")
    return psycopg.connect(dsn, row_factory=dict_row, connect_timeout=5)


def init_db() -> None:
    with connect() as conn:
        conn.execute(SCHEMA.read_text(encoding="utf-8"))
