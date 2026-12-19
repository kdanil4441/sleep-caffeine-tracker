from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.config import SESSION_COOKIE_NAME
from app.routes.admin import router as admin_router
from app.routes.auth import router as auth_router
from app.routes.caffeine import router as caffeine_router
from app.routes.dashboard import router as dashboard_router
from app.routes.etl import router as etl_router
from app.routes.sleep import router as sleep_router
from app.seed import init_db
from app.templates import templates

app = FastAPI(title="Sleep & Caffeine Tracker")
app.mount("/static", StaticFiles(directory="static"), name="static")

init_db()

app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(sleep_router)
app.include_router(caffeine_router)
app.include_router(etl_router)
app.include_router(admin_router)

@app.exception_handler(401)
def not_logged_in(request: Request, exc: HTTPException):
    response = RedirectResponse("/login", status_code=302)
    response.delete_cookie(SESSION_COOKIE_NAME)
    return response

@app.exception_handler(403)
def forbidden(request: Request, exc: HTTPException):
    needed_role = exc.detail.get("needed_role") if isinstance(exc.detail, dict) else "admin"
    return templates.TemplateResponse(
        request=request,
        name="errors/403.html",
        context={"needed_role": needed_role, "user": None},
        status_code=403,
    )
