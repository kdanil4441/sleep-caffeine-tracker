from datetime import datetime
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_user
from app.models.caffeine_logs import CaffeineLogs
from app.models.drinks import Drinks
from app.models.users import Users
from app.schemas import CaffeineLogCreate
from app.services.calculations import caffeine_at_bedtime, caffeine_status
from app.templates import templates

router = APIRouter()

class QuickCaffeineRequest(BaseModel):
    drink_id: int | None = None
    caffeine_mg: int = Field(gt=0, le=1000)
    note: str = Field(default="Быстрое добавление", max_length=200)

@router.get("/caffeine", response_class=HTMLResponse)
def caffeine_list(
    request: Request,
    msg: str | None = None,
    error: str | None = None,
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
):
    logs = db.scalars(
        select(CaffeineLogs).where(CaffeineLogs.user_id == user.id).order_by(CaffeineLogs.consumed_at.desc())
    ).all()
    drinks = db.scalars(select(Drinks).order_by(Drinks.name)).all()
    return templates.TemplateResponse(
        request=request,
        name="caffeine/list.html",
        context={"user": user, "logs": logs, "drinks": drinks, "msg": msg, "error": error},
    )

@router.post("/caffeine/new", response_class=RedirectResponse)
def caffeine_create(
    drink_id: str = Form(""),
    consumed_at: str = Form(...),
    caffeine_mg: int = Form(...),
    note: str = Form(""),
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
):
    try:
        dt = datetime.strptime(consumed_at.strip(), "%Y-%m-%dT%H:%M")
        parsed_drink_id = int(drink_id) if drink_id.strip() else None
        data = CaffeineLogCreate(drink_id=parsed_drink_id, consumed_at=dt, caffeine_mg=caffeine_mg, note=note)
    except (ValueError, ValidationError):
        return RedirectResponse("/caffeine?error=validation", status_code=302)

    db.add(CaffeineLogs(user_id=user.id, **data.model_dump()))
    db.commit()
    return RedirectResponse("/caffeine?msg=added", status_code=302)

@router.post("/caffeine/{log_id}/delete", response_class=RedirectResponse)
def caffeine_delete(
    log_id: int,
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
):
    log = db.scalar(select(CaffeineLogs).where(CaffeineLogs.id == log_id, CaffeineLogs.user_id == user.id))
    if log is not None:
        db.delete(log)
        db.commit()
    return RedirectResponse("/caffeine?msg=deleted", status_code=302)

@router.post("/api/caffeine/quick")
def quick_add_caffeine(
    payload: QuickCaffeineRequest,
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
):
    now = datetime.now()
    db.add(
        CaffeineLogs(
            user_id=user.id,
            drink_id=payload.drink_id,
            consumed_at=now,
            caffeine_mg=payload.caffeine_mg,
            note=payload.note,
        )
    )
    db.commit()

    today = now.date()
    today_logs = [
        log
        for log in db.scalars(select(CaffeineLogs).where(CaffeineLogs.user_id == user.id)).all()
        if log.consumed_at.date() == today
    ]
    total_today = sum(log.caffeine_mg for log in today_logs)
    remaining_mg = caffeine_at_bedtime(today_logs, user.target_bedtime, today)
    label, css_class = caffeine_status(remaining_mg)

    return JSONResponse(
        {
            "today_total_mg": total_today,
            "remaining_mg": remaining_mg,
            "status_label": label,
            "status_class": css_class,
            "added_time": now.strftime("%H:%M"),
            "added_mg": payload.caffeine_mg,
            "note": payload.note,
        }
    )
