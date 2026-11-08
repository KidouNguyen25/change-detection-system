import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

SCHEMA = Path(__file__).with_name("schema.sql")


def data_dir() -> Path:
    return Path(os.environ.get("CDS_DATA_DIR", "data"))


def job_dir(job_id) -> Path:
    return data_dir() / "jobs" / str(job_id)


def connect() -> psycopg.Connection:
    dsn = os.environ.get("CDS_DATABASE_URL", "postgresql://cds:cds@localhost:5432/cds")
    return psycopg.connect(dsn, row_factory=dict_row, connect_timeout=5)


def init_db() -> None:
    with connect() as conn:
        conn.execute(SCHEMA.read_text(encoding="utf-8"))
