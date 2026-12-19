from datetime import date, datetime, time
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.dependencies import ROLE_LEVELS, require_role, require_user
from app.etl import transform_rows
from app.schemas import SleepLogCreate
from app.services.calculations import caffeine_at_bedtime, caffeine_remaining, calculate_sleep_debt

def test_caffeine_half_life():
    assert caffeine_remaining(100, 0, half_life=5.0) == pytest.approx(100.0)
    assert caffeine_remaining(100, 5, half_life=5.0) == pytest.approx(50.0)
    assert caffeine_remaining(100, 10, half_life=5.0) == pytest.approx(25.0)

def test_caffeine_at_bedtime():
    today = date(2026, 12, 18)
    logs = [
        SimpleNamespace(consumed_at=datetime(2026, 12, 18, 13, 30), caffeine_mg=100),
        SimpleNamespace(consumed_at=datetime(2026, 12, 18, 18, 30), caffeine_mg=80),
        SimpleNamespace(consumed_at=datetime(2026, 12, 17, 18, 30), caffeine_mg=200),
    ]
    assert caffeine_at_bedtime(logs, time(23, 30), reference_date=today) == pytest.approx(65.0)

def test_sleep_debt_across_midnight():
    today = date(2026, 12, 18)
    logs = [
        SimpleNamespace(sleep_start=datetime(2026, 12, 17, 23, 30), sleep_end=datetime(2026, 12, 18, 6, 30)),
        SimpleNamespace(sleep_start=datetime(2026, 12, 16, 23, 0), sleep_end=datetime(2026, 12, 17, 5, 0)),
    ]
    res = calculate_sleep_debt(logs, target_sleep_hours=8.0, today=today, days=7)
    assert res["days_logged"] == 2
    assert res["debt_hours"] == pytest.approx(3.0)

def test_sleep_schema_validation():
    with pytest.raises(ValidationError):
        SleepLogCreate(
            sleep_start=datetime(2026, 12, 18, 8, 0),
            sleep_end=datetime(2026, 12, 18, 7, 0),
            quality=4,
            energy_day=4,
        )

def test_etl_transform_rows_filters_invalid():
    rows = [
        {"sleep_start": "2026-12-16 23:00", "sleep_end": "2026-12-17 07:00", "quality": "4", "energy_day": "4", "note": "ok"},
        {"sleep_start": "2026-12-17 09:00", "sleep_end": "2026-12-17 07:00", "quality": "4", "energy_day": "4", "note": "bad"},
        {"sleep_start": "2026-12-17 23:00", "sleep_end": "2026-12-18 07:00", "quality": "9", "energy_day": "4", "note": "bad_q"},
    ]
    clean, rejected = transform_rows(rows)
    assert len(clean) == 1
    assert rejected == 2

def test_require_user_and_role_levels():
    with pytest.raises(HTTPException) as exc_401:
        require_user(user=None)
    assert exc_401.value.status_code == 401

    checker = require_role("admin")
    with pytest.raises(HTTPException) as exc_403:
        checker(user=SimpleNamespace(role="moderator"))
    assert exc_403.value.status_code == 403
    assert exc_403.value.detail["needed_role"] == "admin"
    assert ROLE_LEVELS["admin"] > ROLE_LEVELS["moderator"] > ROLE_LEVELS["user"]
