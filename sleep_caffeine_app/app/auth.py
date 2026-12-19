import hashlib
import hmac
import secrets
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, Request
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import SESSION_COOKIE_NAME, SESSION_DAYS
from app.database import get_db
from app.models.sessions import Sessions
from app.models.users import Users

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${dk.hex()}"

def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return hmac.compare_digest(dk.hex(), expected_hex)

def check_credentials(db: Session, email: str, password: str) -> Optional[Users]:
    user = db.scalar(select(Users).where(Users.email == email))
    if user is None or not verify_password(password, user.password):
        return None
    return user

def login_user(db: Session, response: Response, user: Users) -> None:
    session_id = secrets.token_hex(16)
    expires_at = datetime.utcnow() + timedelta(days=SESSION_DAYS)
    db.add(Sessions(session_id=session_id, user_id=user.id, expires_at=expires_at))
    db.commit()
    response.set_cookie(
        SESSION_COOKIE_NAME,
        session_id,
        httponly=True,
        samesite="lax",
        max_age=SESSION_DAYS * 86400,
    )

def get_current_user(request: Request, db: Session = Depends(get_db)) -> Optional[Users]:
    session_id = request.cookies.get(SESSION_COOKIE_NAME)
    if not session_id:
        return None
    session = db.scalar(
        select(Sessions).where(
            Sessions.session_id == session_id,
            Sessions.expires_at > datetime.utcnow(),
        )
    )
    return session.user if session else None

def logout_user(db: Session, response: Response, request: Request) -> None:
    session_id = request.cookies.get(SESSION_COOKIE_NAME)
    if session_id:
        session = db.scalar(select(Sessions).where(Sessions.session_id == session_id))
        if session is not None:
            db.delete(session)
            db.commit()
    response.delete_cookie(SESSION_COOKIE_NAME)
