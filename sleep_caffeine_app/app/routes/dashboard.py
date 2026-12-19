from datetime import datetime
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.db_api import get_sleep_stats
from app.dependencies import require_user
from app.models.caffeine_logs import CaffeineLogs
from app.models.sleep_logs import SleepLogs
from app.models.users import Users
from app.services.calculations import caffeine_at_bedtime, caffeine_status, calculate_sleep_debt
from app.templates import templates

router = APIRouter()

@router.get("/", response_class=HTMLResponse)
def dashboard_page(
    request: Request,
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
):
    sleep_logs = db.scalars(
        select(SleepLogs).where(SleepLogs.user_id == user.id).order_by(SleepLogs.sleep_end.desc())
    ).all()
    caffeine_logs = db.scalars(
        select(CaffeineLogs).where(CaffeineLogs.user_id == user.id).order_by(CaffeineLogs.consumed_at.desc())
    ).all()

    today = datetime.now().date()
    today_caffeine = [log for log in caffeine_logs if log.consumed_at.date() == today]
    today_total_mg = sum(log.caffeine_mg for log in today_caffeine)
    remaining_mg = caffeine_at_bedtime(today_caffeine, user.target_bedtime, today)
    caf_label, caf_class = caffeine_status(remaining_mg)
    debt = calculate_sleep_debt(sleep_logs, user.target_sleep_hours, today)
    stats = get_sleep_stats(db, user.id)

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "user": user,
            "debt": debt,
            "stats": stats,
            "today_total_mg": today_total_mg,
            "remaining_mg": remaining_mg,
            "caf_label": caf_label,
            "caf_class": caf_class,
            "today_caffeine": today_caffeine[:5],
            "recent_sleep": sleep_logs[:5],
        },
    )
