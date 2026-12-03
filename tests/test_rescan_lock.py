"""The period loop and a rescan must share one advisory lock."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "sampler" / "run.py"


def test_run_once_locks_and_unlocks_the_same_key():
    text = RUN.read_text()
    assert "pg_advisory_lock" in text
    assert "pg_advisory_unlock" in text
    keys = re.findall(r"PASS_LOCK_KEY\s*=\s*(\d+)", text)
    assert keys == ["9159001"]
    assert text.count("PASS_LOCK_KEY") >= 3
