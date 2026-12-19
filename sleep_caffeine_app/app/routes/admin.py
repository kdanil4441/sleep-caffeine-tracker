from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_role
from app.models.caffeine_logs import CaffeineLogs
from app.models.drinks import Drinks
from app.models.sleep_logs import SleepLogs
from app.models.users import Users
from app.schemas import DrinkCreate
from app.templates import templates

router = APIRouter(prefix="/admin")

@router.get("/drinks", response_class=HTMLResponse)
def admin_drinks_page(
    request: Request,
    msg: str | None = None,
    error: str | None = None,
    db: Session = Depends(get_db),
    user: Users = Depends(require_role("admin")),
):
    drinks = db.scalars(select(Drinks).order_by(Drinks.category, Drinks.name)).all()
    stats = {
        "users_count": db.scalar(select(func.count()).select_from(Users)) or 0,
        "sleep_logs_count": db.scalar(select(func.count()).select_from(SleepLogs)) or 0,
        "caffeine_logs_count": db.scalar(select(func.count()).select_from(CaffeineLogs)) or 0,
    }
    return templates.TemplateResponse(
        request=request,
        name="admin/drinks.html",
        context={"user": user, "drinks": drinks, "stats": stats, "msg": msg, "error": error},
    )

@router.post("/drinks/new", response_class=RedirectResponse)
def admin_add_drink(
    name: str = Form(...),
    category: str = Form(...),
    default_caffeine_mg: int = Form(...),
    volume_ml: int = Form(...),
    db: Session = Depends(get_db),
    user: Users = Depends(require_role("admin")),
):
    try:
        data = DrinkCreate(
            name=name,
            category=category,
            default_caffeine_mg=default_caffeine_mg,
            volume_ml=volume_ml,
        )
    except ValidationError:
        return RedirectResponse("/admin/drinks?error=validation", status_code=302)

    if db.scalar(select(Drinks).where(Drinks.name == data.name)) is not None:
        return RedirectResponse("/admin/drinks?error=exists", status_code=302)

    db.add(Drinks(**data.model_dump()))
    db.commit()
    return RedirectResponse("/admin/drinks?msg=added", status_code=302)

@router.post("/drinks/{drink_id}/delete", response_class=RedirectResponse)
def admin_delete_drink(
    drink_id: int,
    db: Session = Depends(get_db),
    user: Users = Depends(require_role("admin")),
):
    drink = db.scalar(select(Drinks).where(Drinks.id == drink_id))
    if drink is not None:
        db.delete(drink)
        db.commit()
    return RedirectResponse("/admin/drinks?msg=deleted", status_code=302)
