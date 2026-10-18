"""Two consecutive 12-month windows that end on a user-chosen date."""

from datetime import date, timedelta

# First image date of COPERNICUS/S2_SR_HARMONIZED.
S2_SR_HARMONIZED_START = date(2017, 3, 28)


def shift_years(d, years):
    """Move d by whole years. 29 Feb falls back to 28 Feb."""
    try:
        return d.replace(year=d.year + years)
    except ValueError:
        return d.replace(year=d.year + years, day=28)


def compute_periods(end_date):
    """Return ((old_start, old_end), (new_start, new_end)).

    Intervals are half-open [start, end), the same as ee.Filter.date.
    The new period ends the day after end_date, so images taken on
    end_date are included.
    """
    end = end_date + timedelta(days=1)
    mid = shift_years(end, -1)
    start = shift_years(end, -2)
    if start < S2_SR_HARMONIZED_START:
        raise ValueError(
            "Ngày {} quá sớm: kỳ cũ bắt đầu {} trước khi có Sentinel-2 SR ({}).".format(
                end_date.isoformat(), start.isoformat(), S2_SR_HARMONIZED_START.isoformat()
            )
        )
    return (start, mid), (mid, end)


def period_label(period):
    """Readable inclusive label, e.g. 20241018_20251017."""
    start, end = period
    last = end - timedelta(days=1)
    return "{:%Y%m%d}_{:%Y%m%d}".format(start, last)
