"""Config loader contract. Written before sampler/config.py."""

from pathlib import Path

import pytest

from sampler.config import ConfigError, load_config

ROOT = Path(__file__).resolve().parents[1]


def test_repo_defaults():
    cfg = load_config(ROOT / "configs.yaml")
    assert cfg.period_minutes == 30
    assert cfg.top_n == 5
    assert cfg.min_increase_mb == 100
    assert cfg.last_specified_period == 2
    assert cfg.web_port == 47831
    assert len(cfg.watch_paths) >= 1
    assert cfg.watch_paths[0].path.startswith("~") or cfg.watch_paths[0].path.startswith("/")
    assert cfg.watch_paths[0].expanded.startswith("/")


def test_missing_file(tmp_path: Path):
    with pytest.raises(ConfigError):
        load_config(tmp_path / "missing.yaml")


def _write(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "configs.yaml"
    path.write_text(body)
    return path


def test_period_zero(tmp_path: Path):
    path = _write(
        tmp_path,
        "period_minutes: 0\ntop_n: 5\nmin_increase_mb: 100\nlast_specified_period: 2\nweb_port: 47831\nwatch_paths:\n  - path: /tmp\n    category: x\n",
    )
    with pytest.raises(ConfigError):
        load_config(path)


def test_period_string(tmp_path: Path):
    path = _write(
        tmp_path,
        'period_minutes: "30"\ntop_n: 5\nmin_increase_mb: 100\nlast_specified_period: 2\nweb_port: 47831\nwatch_paths:\n  - path: /tmp\n    category: x\n',
    )
    with pytest.raises(ConfigError):
        load_config(path)


def test_empty_watch_paths(tmp_path: Path):
    path = _write(
        tmp_path,
        "period_minutes: 30\ntop_n: 5\nmin_increase_mb: 100\nlast_specified_period: 2\nweb_port: 47831\nwatch_paths: []\n",
    )
    with pytest.raises(ConfigError):
        load_config(path)


def test_min_increase_missing(tmp_path: Path):
    path = _write(
        tmp_path,
        "period_minutes: 30\ntop_n: 5\nlast_specified_period: 2\nweb_port: 47831\nwatch_paths:\n  - path: /tmp\n    category: x\n",
    )
    with pytest.raises(ConfigError):
        load_config(path)


def test_min_increase_negative(tmp_path: Path):
    path = _write(
        tmp_path,
        "period_minutes: 30\ntop_n: 5\nmin_increase_mb: -1\nlast_specified_period: 2\nweb_port: 47831\nwatch_paths:\n  - path: /tmp\n    category: x\n",
    )
    with pytest.raises(ConfigError):
        load_config(path)


def test_min_increase_bool(tmp_path: Path):
    path = _write(
        tmp_path,
        "period_minutes: 30\ntop_n: 5\nmin_increase_mb: true\nlast_specified_period: 2\nweb_port: 47831\nwatch_paths:\n  - path: /tmp\n    category: x\n",
    )
    with pytest.raises(ConfigError):
        load_config(path)


def test_min_increase_zero_is_kept(tmp_path: Path):
    path = _write(
        tmp_path,
        "period_minutes: 30\ntop_n: 5\nmin_increase_mb: 0\nlast_specified_period: 2\nweb_port: 47831\nwatch_paths:\n  - path: /tmp\n    category: x\n",
    )
    assert load_config(path).min_increase_mb == 0


def test_last_specified_period_missing(tmp_path: Path):
    path = _write(
        tmp_path,
        "period_minutes: 30\ntop_n: 5\nmin_increase_mb: 100\nweb_port: 47831\nwatch_paths:\n  - path: /tmp\n    category: x\n",
    )
    with pytest.raises(ConfigError):
        load_config(path)


def test_last_specified_period_zero(tmp_path: Path):
    path = _write(
        tmp_path,
        "period_minutes: 30\ntop_n: 5\nmin_increase_mb: 100\nlast_specified_period: 0\nweb_port: 47831\nwatch_paths:\n  - path: /tmp\n    category: x\n",
    )
    with pytest.raises(ConfigError):
        load_config(path)


def test_web_port_missing(tmp_path: Path):
    path = _write(
        tmp_path,
        "period_minutes: 30\ntop_n: 5\nmin_increase_mb: 100\nlast_specified_period: 2\nwatch_paths:\n  - path: /tmp\n    category: x\n",
    )
    with pytest.raises(ConfigError):
        load_config(path)


def test_web_port_zero(tmp_path: Path):
    path = _write(
        tmp_path,
        "period_minutes: 30\ntop_n: 5\nmin_increase_mb: 100\nlast_specified_period: 2\nweb_port: 0\nwatch_paths:\n  - path: /tmp\n    category: x\n",
    )
    with pytest.raises(ConfigError):
        load_config(path)


def test_web_port_too_high(tmp_path: Path):
    path = _write(
        tmp_path,
        "period_minutes: 30\ntop_n: 5\nmin_increase_mb: 100\nlast_specified_period: 2\nweb_port: 65536\nwatch_paths:\n  - path: /tmp\n    category: x\n",
    )
    with pytest.raises(ConfigError):
        load_config(path)
