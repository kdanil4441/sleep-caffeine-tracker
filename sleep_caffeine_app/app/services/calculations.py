from datetime import date, datetime, time, timedelta
from typing import Iterable, Tuple

from app.config import CAFFEINE_HALF_LIFE_HOURS

def caffeine_remaining(dose_mg: float, hours_passed: float, half_life: float = CAFFEINE_HALF_LIFE_HOURS) -> float:
    if hours_passed <= 0:
        return float(dose_mg)
    return float(dose_mg) * (0.5 ** (hours_passed / half_life))

def caffeine_at_bedtime(logs: Iterable, target_bedtime: time, reference_date: date | None = None) -> float:
    ref_date = reference_date or datetime.now().date()
    bedtime_dt = datetime.combine(ref_date, target_bedtime)
    bedtime_dt = datetime.combine(ref_date, target_bedtime)
    if target_bedtime < time(12, 0):
        bedtime_dt += timedelta(days=1)
    total = 0.0
    for log in logs:
        if log.consumed_at.date() != ref_date:
            continue
        hours_passed = (bedtime_dt - log.consumed_at).total_seconds() / 3600
        if hours_passed >= 0:
            total += caffeine_remaining(log.caffeine_mg, hours_passed)
    return round(total, 1)

def caffeine_status(remaining_mg: float) -> Tuple[str, str]:
    if remaining_mg < 30:
        return ("Можно спокойно спать", "status-ok")
    if remaining_mg < 75:
        return ("Умеренный остаток — лучше без кофе", "status-warn")
    return ("Высокий остаток — может сбить засыпание", "status-danger")

def calculate_sleep_debt(
    sleep_logs: Iterable,
    target_sleep_hours: float,
    today: date | None = None,
    days: int = 7,
) -> dict:
    end_day = today or datetime.now().date()
    start_day = end_day - timedelta(days=days - 1)

    total_actual = 0.0
    logged_days = set()

    for log in sleep_logs:
        wake_date = log.sleep_end.date()
        if start_day <= wake_date <= end_day:
            duration = (log.sleep_end - log.sleep_start).total_seconds() / 3600
            if duration > 0:
                total_actual += duration
                logged_days.add(wake_date)

    days_count = len(logged_days)
    expected_for_logged = days_count * target_sleep_hours
    debt_hours = round(expected_for_logged - total_actual, 2) if days_count > 0 else 0.0

    if debt_hours <= 1.0:
        label, css = ("Баланс в норме", "status-ok")
    elif debt_hours <= 4.0:
        label, css = ("Лёгкий недосып", "status-warn")
    else:
        label, css = ("Критичный долг сна", "status-danger")

    return {
        "debt_hours": debt_hours,
        "total_actual_hours": round(total_actual, 2),
        "days_logged": days_count,
        "days_missing": days - days_count,
        "status_label": label,
        "status_class": css,
    }
