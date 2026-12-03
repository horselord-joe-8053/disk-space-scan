"""Sampler command contract. Written before sampler/cli.py."""

import pytest

from sampler.cli import select_mode


def test_once_is_a_single_pass():
    assert select_mode(["once"]) == "once"


def test_no_args_is_the_loop():
    assert select_mode([]) == "forever"


def test_forever_is_the_loop():
    assert select_mode(["forever"]) == "forever"


def test_unknown_arg_is_rejected():
    with pytest.raises(SystemExit) as raised:
        select_mode(["twice"])
    assert raised.value.code != 0
