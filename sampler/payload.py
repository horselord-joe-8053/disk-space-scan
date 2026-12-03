"""Shape the ranking JSON the page reads. No disk and no database."""


def build_payload(
    period_minutes: int,
    top_n: int,
    min_increase_mb: int,
    last_specified_period: int,
    window_start: str | None,
    window_end: str | None,
    items: list[dict],
    period_window_start: str | None,
    period_items: list[dict],
    largest: list[dict],
) -> dict:
    def gains(rows: list[dict]) -> list[dict]:
        return [
            {
                "path": item["path"],
                "category": item["category"],
                "bytes_gained": int(item["bytes_gained"]),
            }
            for item in rows[:top_n]
        ]

    return {
        "period_minutes": int(period_minutes),
        "top_n": int(top_n),
        "min_increase_mb": int(min_increase_mb),
        "last_specified_period": int(last_specified_period),
        "window_start": window_start,
        "window_end": window_end,
        "items": gains(items),
        "period_window_start": period_window_start,
        "period_items": gains(period_items),
        "largest": [
            {
                "path": row["path"],
                "category": row["category"],
                "bytes": int(row["bytes"]),
            }
            for row in largest[:top_n]
        ],
    }
