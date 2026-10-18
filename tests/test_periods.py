from datetime import date

import pytest

from ndvi_change.periods import compute_periods, period_label, shift_years


def test_regular_date():
    old, new = compute_periods(date(2026, 10, 17))
    assert new == (date(2025, 10, 18), date(2026, 10, 18))
    assert old == (date(2024, 10, 18), date(2025, 10, 18))
    assert period_label(new) == "20251018_20261017"


def test_periods_are_contiguous():
    old, new = compute_periods(date(2025, 6, 30))
    assert old[1] == new[0]


def test_leap_day():
    assert shift_years(date(2028, 2, 29), -1) == date(2027, 2, 28)
    old, new = compute_periods(date(2028, 2, 28))
    assert new == (date(2027, 2, 28), date(2028, 2, 29))
    assert old == (date(2026, 2, 28), date(2027, 2, 28))


def test_too_early():
    with pytest.raises(ValueError):
        compute_periods(date(2019, 1, 1))
