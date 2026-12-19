from datetime import datetime
from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.db_api import get_sleep_by_id, update_sleep_by_id
from app.dependencies import require_role, require_user
from app.models.sleep_logs import SleepLogs
from app.models.users import Users
from app.schemas import SleepLogCreate
from app.templates import templates

router = APIRouter(prefix="/sleep")

def _parse_dt(val: str) -> datetime:
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(val.strip(), fmt)
        except ValueError:
            continue
    raise ValueError("Неверный формат даты/времени.")

@router.get("/", response_class=HTMLResponse)
def sleep_list(
    request: Request,
    msg: str | None = None,
    error: str | None = None,
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
):
    logs = db.scalars(
        select(SleepLogs).where(SleepLogs.user_id == user.id).order_by(SleepLogs.sleep_end.desc())
    ).all()
    return templates.TemplateResponse(
        request=request,
        name="sleep/list.html",
        context={"user": user, "logs": logs, "msg": msg, "error": error},
    )

@router.get("/new", response_class=HTMLResponse)
def sleep_new_page(request: Request, user: Users = Depends(require_user)):
    return templates.TemplateResponse(
        request=request,
        name="sleep/form.html",
        context={"user": user, "log": None, "error": None, "action": "/sleep/new"},
    )

@router.post("/new", response_class=RedirectResponse)
def sleep_create(
    request: Request,
    sleep_start: str = Form(...),
    sleep_end: str = Form(...),
    quality: int = Form(ge=1, le=5),
    energy_day: int = Form(ge=1, le=5),
    note: str = Form(""),
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
):
    try:
        data = SleepLogCreate(
            sleep_start=_parse_dt(sleep_start),
            sleep_end=_parse_dt(sleep_end),
            quality=quality,
            energy_day=energy_day,
            note=note,
        )
    except (ValueError, ValidationError):
        return RedirectResponse("/sleep/?error=validation", status_code=302)

    db.add(SleepLogs(user_id=user.id, updated_by_id=user.id, **data.model_dump()))
    db.commit()
    return RedirectResponse("/sleep/?msg=created", status_code=302)

@router.get("/{log_id}", response_class=HTMLResponse)
def sleep_detail(
    log_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
):
    log = get_sleep_by_id(db, log_id, user.id)
    if log is None:
        raise HTTPException(status_code=404, detail="Sleep log not found")
    duration = round((log.sleep_end - log.sleep_start).total_seconds() / 3600, 2)
    return templates.TemplateResponse(
        request=request,
        name="sleep/detail.html",
        context={"user": user, "log": log, "duration": duration},
    )

@router.get("/{log_id}/edit", response_class=HTMLResponse)
def sleep_edit_page(
    log_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: Users = Depends(require_role("moderator")),
):
    log = get_sleep_by_id(db, log_id)
    if log is None:
        raise HTTPException(status_code=404, detail="Sleep log not found")
    return templates.TemplateResponse(
        request=request,
        name="sleep/form.html",
        context={"user": user, "log": log, "error": None, "action": f"/sleep/{log.id}/edit"},
    )

@router.post("/{log_id}/edit", response_class=RedirectResponse)
def sleep_edit_submit(
    log_id: int,
    sleep_start: str = Form(...),
    sleep_end: str = Form(...),
    quality: int = Form(ge=1, le=5),
    energy_day: int = Form(ge=1, le=5),
    note: str = Form(""),
    db: Session = Depends(get_db),
    user: Users = Depends(require_role("moderator")),
):
    log = get_sleep_by_id(db, log_id)
    if log is None:
        raise HTTPException(status_code=404, detail="Sleep log not found")
    try:
        data = SleepLogCreate(
            sleep_start=_parse_dt(sleep_start),
            sleep_end=_parse_dt(sleep_end),
            quality=quality,
            energy_day=energy_day,
            note=note,
        )
    except (ValueError, ValidationError):
        return RedirectResponse(f"/sleep/{log_id}/edit?error=validation", status_code=302)

    update_sleep_by_id(db, log, data.model_dump(), updated_by_id=user.id)
    return RedirectResponse(f"/sleep/{log_id}/edit?msg=saved", status_code=302)

@router.post("/{log_id}/delete", response_class=RedirectResponse)
def sleep_delete(
    log_id: int,
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
):
    log = get_sleep_by_id(db, log_id, user.id)
    if log is None:
        raise HTTPException(status_code=404, detail="Sleep log not found")
    db.delete(log)
    db.commit()
    return RedirectResponse("/sleep/?msg=deleted", status_code=302)

