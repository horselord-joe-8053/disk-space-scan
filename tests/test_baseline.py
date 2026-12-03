"""Baseline selection. Written before sampler/baseline.py."""

from datetime import datetime, timedelta, timezone

from sampler.baseline import select_baseline, select_previous

LATEST = datetime(2026, 12, 3, 17, 42, tzinfo=timezone.utc)


def test_ten_minutes_older_is_ignored_when_period_is_30():
    young = LATEST - timedelta(minutes=10)
    assert select_baseline([young], LATEST, period_minutes=30) is None


def test_thirty_minutes_older_is_chosen():
    old = LATEST - timedelta(minutes=30)
    young = LATEST - timedelta(minutes=10)
    assert select_baseline([young, old], LATEST, period_minutes=30) == old


def test_previous_scan_is_the_newest_older_stamp():
    older = LATEST - timedelta(minutes=40)
    previous = LATEST - timedelta(minutes=1)
    assert select_previous([older, previous, LATEST], LATEST) == previous


def test_one_day_old_is_ignored_for_a_two_day_window():
    one_day = LATEST - timedelta(days=1)
    assert select_baseline([one_day], LATEST, period_minutes=2 * 24 * 60) is None


def test_two_days_old_is_the_day_window():
    one_day = LATEST - timedelta(days=1)
    two_days = LATEST - timedelta(days=2)
    assert select_baseline([one_day, two_days], LATEST, period_minutes=2 * 24 * 60) == two_days
