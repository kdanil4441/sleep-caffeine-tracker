from datetime import time
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import check_credentials, hash_password, login_user, logout_user
from app.database import get_db
from app.models.users import Users
from app.schemas import LoginSchema, RegisterSchema
from app.templates import templates

router = APIRouter()

@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request, error: str | None = None):
    return templates.TemplateResponse(request=request, name="auth/login.html", context={"error": error, "user": None})

@router.post("/api/login", response_class=RedirectResponse)
def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    try:
        data = LoginSchema(email=email, password=password)
    except ValidationError:
        return RedirectResponse("/login?error=wrong", status_code=302)

    user = check_credentials(db, data.email, data.password)
    if user is None:
        return RedirectResponse("/login?error=wrong", status_code=302)

    response = RedirectResponse("/", status_code=302)
    login_user(db, response, user)
    return response

@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request, error: str | None = None):
    return templates.TemplateResponse(
        request=request,
        name="auth/register.html",
        context={"error": error, "user": None},
    )

@router.post("/register", response_class=RedirectResponse)
def register_submit(
    email: str = Form(...),
    username: str = Form(...),
    password: str = Form(...),
    target_sleep_hours: float = Form(8.0),
    target_bedtime: str = Form("23:30"),
    db: Session = Depends(get_db),
):
    try:
        hour, minute = map(int, target_bedtime.split(":"))
        data = RegisterSchema(
            email=email,
            username=username,
            password=password,
            target_sleep_hours=target_sleep_hours,
            target_bedtime=time(hour, minute),
        )
    except (ValueError, ValidationError):
        return RedirectResponse("/register?error=validation", status_code=302)

    if db.scalar(select(Users).where(Users.email == data.email)) is not None:
        return RedirectResponse("/register?error=exists", status_code=302)

    user = Users(
        email=data.email,
        username=data.username,
        password=hash_password(data.password),
        role="user",
        target_sleep_hours=data.target_sleep_hours,
        target_bedtime=data.target_bedtime,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    response = RedirectResponse("/", status_code=302)
    login_user(db, response, user)
    return response

@router.post("/api/logout", response_class=RedirectResponse)
def logout_submit(request: Request, db: Session = Depends(get_db)):
    response = RedirectResponse("/login", status_code=302)
    logout_user(db, response, request)
    return response
