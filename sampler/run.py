"""One sample pass and the period loop.

Reads configs.yaml at the start of every pass, measures paths, and writes
the ranking for the Next.js page to read.

PASS_LOCK_KEY is a Postgres advisory lock. The period loop and the rescan
button share it so only one pass measures at a time.
"""

import time
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from psycopg.types.json import Json

from sampler.baseline import select_baseline, select_previous
from sampler.config import load_config
from sampler.measure import diskutil_text, du_bytes, parse_apfs_capacity
from sampler.payload import build_payload
from sampler.ranker import rank
from sampler.store import apply_schema, database_url, ensure_database

APFS_CATEGORY = {
    "apfs:system": "Operating system",
    "apfs:preboot": "Firmware and cryptexes",
}

PASS_LOCK_KEY = 9159001


def _measure(config) -> list[dict]:
    rows = []
    for watch in config.watch_paths:
        nbytes = du_bytes(watch.expanded)
        if nbytes is None:
            continue
        rows.append({"path": watch.path, "category": watch.category, "bytes": nbytes})
    for key, nbytes in parse_apfs_capacity(diskutil_text()).items():
        rows.append({"path": key, "category": APFS_CATEGORY[key], "bytes": nbytes})
    return rows


def _fetch_stamps(conn) -> list[datetime]:
    rows = conn.execute("SELECT DISTINCT sampled_at FROM path_samples").fetchall()
    return [row[0] for row in rows]


def _fetch_batch(conn, sampled_at: datetime) -> list[dict]:
    rows = conn.execute(
        "SELECT path, category, bytes FROM path_samples WHERE sampled_at = %s",
        (sampled_at,),
    ).fetchall()
    return [{"path": path, "category": category, "bytes": int(nbytes)} for path, category, nbytes in rows]


def run_once(config_path: Path, now: datetime | None = None) -> dict:
    config = load_config(config_path)
    sampled_at = now or datetime.now(timezone.utc)
    ensure_database()
    with psycopg.connect(database_url()) as conn:
        conn.execute("SELECT pg_advisory_lock(%s)", (PASS_LOCK_KEY,))
        try:
            rows = _measure(config)
            apply_schema(conn)
            stamps = _fetch_stamps(conn)
            previous_at = select_previous(stamps, sampled_at)
            previous = _fetch_batch(conn, previous_at) if previous_at else None
            period_at = select_baseline(
                stamps,
                sampled_at,
                config.last_specified_period * 24 * 60,
            )
            period_baseline = _fetch_batch(conn, period_at) if period_at else None
            min_bytes = config.min_increase_mb * 1024 * 1024
            since_scan = rank(rows, previous, config.top_n, min_increase_bytes=min_bytes)
            over_period = rank(rows, period_baseline, config.top_n, min_increase_bytes=min_bytes)
            payload = build_payload(
                period_minutes=config.period_minutes,
                top_n=config.top_n,
                min_increase_mb=config.min_increase_mb,
                last_specified_period=config.last_specified_period,
                window_start=previous_at.isoformat() if previous_at else None,
                window_end=sampled_at.isoformat(),
                items=since_scan["items"],
                period_window_start=period_at.isoformat() if period_at else None,
                period_items=over_period["items"],
                largest=since_scan["largest"],
            )
            with conn.transaction():
                for row in rows:
                    conn.execute(
                        """
                        INSERT INTO path_samples (sampled_at, path, category, bytes)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (sampled_at, row["path"], row["category"], row["bytes"]),
                    )
                conn.execute(
                    """
                    INSERT INTO rankings (
                        sampled_at, period_minutes, top_n, window_start, window_end,
                        items, largest, min_increase_mb, period_window_start,
                        period_items, last_specified_period
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        sampled_at,
                        config.period_minutes,
                        config.top_n,
                        previous_at,
                        sampled_at,
                        Json(since_scan["items"]),
                        Json(since_scan["largest"]),
                        config.min_increase_mb,
                        period_at,
                        Json(over_period["items"]),
                        config.last_specified_period,
                    ),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.execute("SELECT pg_advisory_unlock(%s)", (PASS_LOCK_KEY,))
    return payload


def run_forever(config_path: Path) -> None:
    print(f"sampler watching {config_path}", flush=True)
    while True:
        config = load_config(config_path)
        run_once(config_path)
        time.sleep(config.period_minutes * 60)
