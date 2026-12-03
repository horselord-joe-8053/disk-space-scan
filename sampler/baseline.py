"""Pick the baseline sample for an increase window."""

from datetime import datetime, timedelta


def select_baseline(sampled_ats: list[datetime], latest: datetime, period_minutes: int):
    """Return the newest timestamp at least period_minutes before latest."""
    cutoff = latest - timedelta(minutes=period_minutes)
    eligible = [stamp for stamp in sampled_ats if stamp <= cutoff]
    if not eligible:
        return None
    return max(eligible)


def select_previous(sampled_ats: list[datetime], latest: datetime):
    """Return the newest timestamp strictly before latest."""
    older = [stamp for stamp in sampled_ats if stamp < latest]
    if not older:
        return None
    return max(older)
