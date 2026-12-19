from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import MAX_UPLOAD_BYTES
from app.database import get_db
from app.dependencies import require_role
from app.etl import UPLOAD_DIR, list_sources, resolve_source, run_etl
from app.models.etl_run import EtlRun
from app.models.users import Users
from app.templates import templates

router = APIRouter(prefix="/etl")

@router.get("", response_class=HTMLResponse)
def etl_page(
    request: Request,
    db: Session = Depends(get_db),
    user: Users = Depends(require_role("admin")),
    msg: str | None = None,
    error: str | None = None,
    run_id: int | None = None,
):
    runs = db.scalars(select(EtlRun).order_by(EtlRun.id.desc()).limit(20)).all()
    return templates.TemplateResponse(
        request=request,
        name="etl.html",
        context={
            "user": user,
            "runs": runs,
            "msg": msg,
            "error": error,
            "last_run_id": run_id,
            "sources": list_sources(),
        },
    )

@router.post("/upload", response_class=RedirectResponse)
def upload_csv(file: UploadFile, user: Users = Depends(require_role("admin"))):
    if not file.filename:
        return RedirectResponse("/etl?error=nofile", status_code=302)
    if not file.filename.lower().endswith(".csv"):
        return RedirectResponse("/etl?error=notcsv", status_code=302)

    payload = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(payload) > MAX_UPLOAD_BYTES:
        return RedirectResponse("/etl?error=big", status_code=302)

    safe_name = Path(file.filename).name
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    (UPLOAD_DIR / f"{stamp}_{safe_name}").write_bytes(payload)
    return RedirectResponse("/etl?msg=uploaded", status_code=302)

@router.post("/run", response_class=RedirectResponse)
def etl_run_submit(
    source: str = Form("sample"),
    db: Session = Depends(get_db),
    user: Users = Depends(require_role("admin")),
):
    run = run_etl(db, resolve_source(source), user.id)
    return RedirectResponse(f"/etl?msg={run.status}&run_id={run.id}", status_code=302)
