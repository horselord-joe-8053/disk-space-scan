"""Schema contract. Written before sampler/schema.sql."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "sampler" / "schema.sql"


def test_schema_has_samples_and_rankings():
    text = SCHEMA.read_text().lower()
    assert "create table" in text and "path_samples" in text
    assert "rankings" in text
    assert "unique" in text
    assert "sampled_at" in text and "path" in text
    assert "min_increase_mb" in text
    assert "add column if not exists" in text
    assert "period_items" in text
    assert "period_window_start" in text
    assert "last_specified_period" in text
    assert text.count("add column if not exists") >= 4
