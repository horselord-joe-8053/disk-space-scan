"""Rank byte gains and absolute sizes. Pure: no disk and no database."""


def _largest(latest: list[dict], top_n: int) -> list[dict]:
    ordered = sorted(latest, key=lambda row: (-row["bytes"], row["path"]))
    return [
        {"path": row["path"], "category": row["category"], "bytes": int(row["bytes"])}
        for row in ordered[:top_n]
    ]


def rank(
    latest: list[dict],
    baseline: list[dict] | None,
    top_n: int,
    min_increase_bytes: int = 0,
) -> dict:
    largest = _largest(latest, top_n)
    if not baseline:
        return {"items": [], "largest": largest}
    then = {row["path"]: row for row in baseline}
    gains = []
    for row in latest:
        previous = then.get(row["path"])
        if previous is None:
            continue
        gained = int(row["bytes"]) - int(previous["bytes"])
        if gained <= 0 or gained < min_increase_bytes:
            continue
        gains.append(
            {
                "path": row["path"],
                "category": row["category"],
                "bytes_gained": gained,
            }
        )
    gains.sort(key=lambda item: (-item["bytes_gained"], item["path"]))
    return {"items": gains[:top_n], "largest": largest}
