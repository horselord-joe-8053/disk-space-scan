"""Ranker contract. Written before sampler/ranker.py."""

from sampler.ranker import rank

MB = 1024 * 1024


def _row(path, category, blocks_mb):
    return {"path": path, "category": category, "bytes": blocks_mb * MB}


def test_evidence_order():
    baseline = [
        _row("~/Library/Application Support/Cursor", "Cursor data", 0),
        _row("~/projects/languages", "Project files", 0),
        _row("~/anaconda3", "Python distribution", 0),
        _row("~/.cache/puppeteer", "Browser binaries", 0),
        _row("/Applications", "Installed apps", 0),
        _row("~/.ollama/models", "Local model weights", 16 * 1024),
    ]
    latest = [
        _row("~/Library/Application Support/Cursor", "Cursor data", 9),
        _row("~/projects/languages", "Project files", 5),
        _row("~/anaconda3", "Python distribution", 4),
        _row("~/.cache/puppeteer", "Browser binaries", 4),
        _row("/Applications", "Installed apps", 4),
        _row("~/.ollama/models", "Local model weights", 0),
    ]
    result = rank(latest, baseline, top_n=5)
    assert [item["path"] for item in result["items"]] == [
        "~/Library/Application Support/Cursor",
        "~/projects/languages",
        "/Applications",
        "~/.cache/puppeteer",
        "~/anaconda3",
    ]
    assert result["items"][0]["bytes_gained"] == 9 * MB


def test_two_positive_gains_returns_two_rows():
    baseline = [_row("/a", "x", 1), _row("/b", "x", 1), _row("/c", "x", 5)]
    latest = [_row("/a", "x", 3), _row("/b", "x", 4), _row("/c", "x", 4)]
    result = rank(latest, baseline, top_n=5)
    assert [item["path"] for item in result["items"]] == ["/b", "/a"]


def test_min_increase_drops_cursor_keeps_vm():
    gib = 1024 * MB
    baseline = [
        _row("/System/Volumes/VM", "Memory swapped to disk", 0),
        _row("~/Library/Application Support/Cursor", "Cursor data", 0),
    ]
    latest = [
        _row("/System/Volumes/VM", "Memory swapped to disk", 1024),
        _row("~/Library/Application Support/Cursor", "Cursor data", 18),
    ]
    assert latest[0]["bytes"] - baseline[0]["bytes"] == gib
    result = rank(latest, baseline, top_n=5, min_increase_bytes=100 * MB)
    assert [item["path"] for item in result["items"]] == ["/System/Volumes/VM"]
    assert result["items"][0]["bytes_gained"] == gib


def test_gain_equal_to_minimum_is_kept():
    baseline = [_row("/a", "x", 0)]
    latest = [_row("/a", "x", 100)]
    result = rank(latest, baseline, top_n=5, min_increase_bytes=100 * MB)
    assert result["items"][0]["bytes_gained"] == 100 * MB


def test_missing_baseline_keeps_largest():
    latest = [_row("/big", "Project files", 10), _row("/small", "Caches", 1)]
    result = rank(latest, None, top_n=5)
    assert result["items"] == []
    assert [row["path"] for row in result["largest"]] == ["/big", "/small"]
    assert result["largest"][0]["bytes"] == 10 * MB
