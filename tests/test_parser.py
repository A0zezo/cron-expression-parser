from datetime import datetime

import pytest

from cronparse import CronExpression


def dt(*args):
    return datetime(*args)


def test_every_minute():
    c = CronExpression("* * * * *")
    assert c.matches(dt(2026, 1, 1, 0, 0))
    assert c.matches(dt(2026, 7, 19, 13, 47))
    assert len(c.next_runs(3, dt(2026, 1, 1, 0, 0))) == 3


def test_steps_and_lists():
    c = CronExpression("*/15 9,17 * * *")
    assert c.minutes == {0, 15, 30, 45}
    assert c.hours == {9, 17}
    assert c.matches(dt(2026, 3, 2, 9, 30))
    assert not c.matches(dt(2026, 3, 2, 10, 30))
    assert not c.matches(dt(2026, 3, 2, 9, 31))


def test_ranges_with_steps_and_names():
    c = CronExpression("0 0-12/6 * * mon-fri")
    assert c.hours == {0, 6, 12}
    assert c.weekdays == {1, 2, 3, 4, 5}
    assert c.matches(dt(2026, 1, 2, 6, 0))          # Friday
    assert not c.matches(dt(2026, 1, 3, 6, 0))      # Saturday


def test_sunday_is_zero_and_seven():
    a = CronExpression("0 0 * * 0")
    b = CronExpression("0 0 * * 7")
    assert a.weekdays == b.weekdays == {0}
    assert a.next_run(dt(2026, 1, 1, 0, 0)) == dt(2026, 1, 4, 0, 0)   # Jan 1 2026 is a Thursday


def test_next_run_on_a_weekday_and_hour():
    c = CronExpression("0 9 * * 1")
    assert c.next_run(dt(2026, 1, 1, 0, 0)) == dt(2026, 1, 5, 9, 0)   # first Monday of 2026


def test_next_run_rolls_into_the_next_month():
    c = CronExpression("30 23 1 * *")
    assert c.next_run(dt(2026, 1, 15, 0, 0)) == dt(2026, 2, 1, 23, 30)


def test_next_run_is_strictly_after_the_given_time():
    c = CronExpression("0 * * * *")
    assert c.next_run(dt(2026, 5, 5, 10, 0)) == dt(2026, 5, 5, 11, 0)
    assert c.next_run(dt(2026, 5, 5, 10, 0, 30)) == dt(2026, 5, 5, 11, 0)


def test_restricted_day_of_month_and_weekday_use_or_semantics():
    c = CronExpression("0 0 13 * 5")            # the 13th, or any Friday
    assert c.next_run(dt(2026, 1, 1, 0, 0)) == dt(2026, 1, 2, 0, 0)   # Jan 2 2026 is a Friday
    assert c.matches(dt(2026, 2, 13, 0, 0))                          # the 13th, a Friday too
    assert c.matches(dt(2026, 3, 13, 0, 0))                          # the 13th, not a Friday
    assert not c.matches(dt(2026, 3, 12, 0, 0))


def test_star_day_of_month_with_restricted_weekday_uses_and_semantics():
    c = CronExpression("0 0 * * 5")
    assert c.matches(dt(2026, 1, 2, 0, 0))
    assert not c.matches(dt(2026, 1, 3, 0, 0))


def test_impossible_schedule_returns_none():
    assert CronExpression("0 0 31 2 *").next_run(dt(2026, 1, 1, 0, 0)) is None


def test_leap_day_is_found():
    assert CronExpression("0 0 29 2 *").next_run(dt(2026, 1, 1, 0, 0)) == dt(2028, 2, 29, 0, 0)


def test_next_runs_advances():
    runs = CronExpression("0 */6 * * *").next_runs(3, dt(2026, 1, 1, 0, 0))
    assert runs == [dt(2026, 1, 1, 6, 0), dt(2026, 1, 1, 12, 0), dt(2026, 1, 1, 18, 0)]


def test_parse_errors():
    for bad in ["* * * *", "* * * * * *", "60 * * * *", "* 24 * * *", "* * 0 * *",
                "* * * 13 *", "* * * * 8", "*/0 * * * *", "5-1 * * * *",
                "a * * * *", "1,,2 * * * *", "*/x * * * *"]:
        with pytest.raises(ValueError):
            CronExpression(bad)
    with pytest.raises(TypeError):
        CronExpression(None)
