"""Load configs.yaml. This module is the only reader of that file."""

from dataclasses import dataclass
from pathlib import Path

import yaml


class ConfigError(Exception):
    """configs.yaml is missing or does not match the contract."""


@dataclass(frozen=True)
class WatchPath:
    path: str
    expanded: str
    category: str


@dataclass(frozen=True)
class Config:
    period_minutes: int
    top_n: int
    min_increase_mb: int
    last_specified_period: int
    web_port: int
    watch_paths: tuple[WatchPath, ...]


def _require_int(value, name: str, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(f"{name} must be an integer")
    if value < minimum:
        raise ConfigError(f"{name} must be >= {minimum}")
    return value


def _require_port(value) -> int:
    port = _require_int(value, "web_port", 1)
    if port > 65535:
        raise ConfigError("web_port must be <= 65535")
    return port


def load_config(path: Path) -> Config:
    path = Path(path)
    if not path.is_file():
        raise ConfigError(f"missing config: {path}")
    data = yaml.safe_load(path.read_text())
    if not isinstance(data, dict):
        raise ConfigError("config must be a mapping")
    period = _require_int(data.get("period_minutes"), "period_minutes", 1)
    top_n = _require_int(data.get("top_n"), "top_n", 1)
    min_increase_mb = _require_int(data.get("min_increase_mb"), "min_increase_mb", 0)
    last_specified_period = _require_int(data.get("last_specified_period"), "last_specified_period", 1)
    web_port = _require_port(data.get("web_port"))
    raw_paths = data.get("watch_paths")
    if not isinstance(raw_paths, list) or len(raw_paths) == 0:
        raise ConfigError("watch_paths must be a non-empty list")
    watches = []
    for item in raw_paths:
        if not isinstance(item, dict) or not item.get("path") or not item.get("category"):
            raise ConfigError("each watch path needs path and category")
        display = str(item["path"])
        watches.append(
            WatchPath(
                path=display,
                expanded=str(Path(display).expanduser()),
                category=str(item["category"]),
            )
        )
    return Config(
        period_minutes=period,
        top_n=top_n,
        min_increase_mb=min_increase_mb,
        last_specified_period=last_specified_period,
        web_port=web_port,
        watch_paths=tuple(watches),
    )
