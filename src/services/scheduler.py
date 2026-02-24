"""2週間タスクの該当日判定"""

from datetime import date


def is_biweekly_day(base_date: date, target_date: date) -> bool:
    """基準日から数えて、対象日が2週間周期に該当するか判定する"""
    delta = (target_date - base_date).days
    return delta >= 0 and delta % 14 == 0
