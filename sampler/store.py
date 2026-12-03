"""Postgres connection for the snapshot store.

Default URL uses host port 15432 on the existing fru-postgres container.
"""

import os
from pathlib import Path

import psycopg

SCHEMA_PATH = Path(__file__).with_name("schema.sql")
DEFAULT_URL = "postgresql://postgres:postgres@127.0.0.1:15432/space_monitor"


def database_url() -> str:
    return os.environ.get("DATABASE_URL", DEFAULT_URL)


def apply_schema(conn) -> None:
    script = SCHEMA_PATH.read_text()
    for chunk in script.split(";"):
        lines = [line for line in chunk.splitlines() if not line.strip().startswith("--")]
        sql = "\n".join(lines).strip()
        if sql:
            conn.execute(sql)


def ensure_database() -> None:
    """Create the space_monitor database on the existing server if needed."""
    url = database_url()
    dbname = url.rstrip("/").rsplit("/", 1)[-1]
    if not dbname.replace("_", "").isalnum():
        raise ValueError(f"unsafe database name: {dbname}")
    admin = url.rsplit("/", 1)[0] + "/postgres"
    with psycopg.connect(admin, autocommit=True) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (dbname,),
        ).fetchone()
        if exists is None:
            conn.execute(f'CREATE DATABASE "{dbname}"')
