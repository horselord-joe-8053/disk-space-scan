"""Launcher port contract. Written before the port helpers in app.py."""

from app import listen_ports, web_command


def test_dev_command_uses_the_configured_port():
    assert web_command(47831) == ["npm", "run", "dev", "--", "-p", "47831"]


def test_missing_recorded_port_still_stops_the_old_default():
    assert listen_ports(47831, None) == [47831, 3000]


def test_recorded_port_is_kept_when_the_config_changes():
    assert listen_ports(47831, 3000) == [47831, 3000]
    assert listen_ports(47831, 47831) == [47831]
