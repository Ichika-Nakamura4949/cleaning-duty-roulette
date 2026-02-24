"""2週間タスクスケジューラのテスト"""

from datetime import date

from src.services.scheduler import is_biweekly_day


def test_same_day_is_biweekly():
    """基準日当日は該当日"""
    base = date(2026, 2, 24)
    assert is_biweekly_day(base, date(2026, 2, 24)) is True


def test_14_days_later():
    """基準日から14日後は該当日"""
    base = date(2026, 2, 24)
    assert is_biweekly_day(base, date(2026, 3, 10)) is True


def test_28_days_later():
    """基準日から28日後は該当日"""
    base = date(2026, 2, 24)
    assert is_biweekly_day(base, date(2026, 3, 24)) is True


def test_7_days_later_not_biweekly():
    """基準日から7日後は該当日ではない"""
    base = date(2026, 2, 24)
    assert is_biweekly_day(base, date(2026, 3, 3)) is False


def test_1_day_later_not_biweekly():
    """基準日から1日後は該当日ではない"""
    base = date(2026, 2, 24)
    assert is_biweekly_day(base, date(2026, 2, 25)) is False


def test_before_base_date():
    """基準日より前は該当日ではない"""
    base = date(2026, 2, 24)
    assert is_biweekly_day(base, date(2026, 2, 10)) is False
