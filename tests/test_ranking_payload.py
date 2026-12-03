"""Ranking payload contract. Written before sampler/payload.py."""

from sampler.payload import build_payload


def test_payload_bytes_are_ints_and_lists_respect_top_n():
    payload = build_payload(
        period_minutes=30,
        top_n=1,
        min_increase_mb=100,
        last_specified_period=2,
        window_start=None,
        window_end="2026-12-03T17:42:00+11:00",
        items=[
            {"path": "/a", "category": "x", "bytes_gained": 3},
            {"path": "/b", "category": "x", "bytes_gained": 1},
        ],
        period_window_start="2026-12-01T17:42:00+11:00",
        period_items=[
            {"path": "/a", "category": "x", "bytes_gained": 9},
            {"path": "/b", "category": "x", "bytes_gained": 4},
        ],
        largest=[
            {"path": "/a", "category": "x", "bytes": 10},
            {"path": "/b", "category": "x", "bytes": 2},
        ],
    )
    assert set(payload) >= {
        "period_minutes",
        "top_n",
        "min_increase_mb",
        "window_start",
        "window_end",
        "items",
        "period_window_start",
        "period_items",
        "last_specified_period",
        "largest",
    }
    assert payload["min_increase_mb"] == 100
    assert payload["last_specified_period"] == 2
    assert isinstance(payload["last_specified_period"], int)
    assert payload["window_start"] is None
    assert len(payload["items"]) == 1
    assert len(payload["period_items"]) == 1
    assert isinstance(payload["period_items"][0]["bytes_gained"], int)
    assert len(payload["largest"]) == 1
    assert isinstance(payload["items"][0]["bytes_gained"], int)
    assert isinstance(payload["largest"][0]["bytes"], int)
    assert "largest" in payload
