import csv
from datetime import datetime
from pathlib import Path

import pandas as pd
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.database import BASE_DIR
from app.models.etl_run import EtlRun
from app.models.sleep_logs import SleepLogs
from app.schemas import SleepLogCreate

UPLOAD_DIR = BASE_DIR / "app" / "data" / "uploads"
SAMPLE_CSV = BASE_DIR / "sample_sleep.csv"

def _parse_dt(value: str) -> datetime:
    value = value.strip()
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(f"Неверный формат даты: {value}")

def transform_rows(rows: list[dict]) -> tuple[pd.DataFrame, int]:
    if not rows:
        return pd.DataFrame(columns=["sleep_start", "sleep_end", "quality", "energy_day", "note"]), 0

    df = pd.DataFrame(rows).copy()
    valid, rejected = [], 0
    for row in df.to_dict(orient="records"):
        try:
            item = SleepLogCreate(
                sleep_start=_parse_dt(str(row.get("sleep_start", ""))),
                sleep_end=_parse_dt(str(row.get("sleep_end", ""))),
                quality=int(str(row.get("quality", "")).strip()),
                energy_day=int(str(row.get("energy_day", "")).strip()),
                note=str(row.get("note") or "").strip(),
            )
            valid.append(item.model_dump())
        except (ValueError, TypeError, ValidationError):
            rejected += 1

    if not valid:
        return pd.DataFrame(columns=["sleep_start", "sleep_end", "quality", "energy_day", "note"]), rejected
    return pd.DataFrame(valid).reset_index(drop=True), rejected

def run_etl(db: Session, path: Path, user_id: int) -> EtlRun:
    run = EtlRun(mode="etl", source_filename=path.name, started_by_id=user_id, status="running")
    db.add(run)
    db.commit()
    try:
        with path.open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        clean, rejected = transform_rows(rows)
        objs = [
            SleepLogs(
                user_id=user_id,
                sleep_start=row.sleep_start,
                sleep_end=row.sleep_end,
                quality=int(row.quality),
                energy_day=int(row.energy_day),
                note=row.note,
            )
            for row in clean.itertuples()
        ]
        db.add_all(objs)
        db.commit()
        run.status = "ok"
        run.rows_extracted = len(rows)
        run.rows_loaded = len(objs)
        run.rows_rejected = rejected
        run.finished_at = datetime.now()
        db.commit()
    except Exception as exc:
        db.rollback()
        run.status = "failed"
        run.error = str(exc)
        run.finished_at = datetime.now()
        db.commit()
    return run

def list_sources() -> list[str]:
    sources = ["sample"]
    if UPLOAD_DIR.exists():
        sources += sorted(p.name for p in UPLOAD_DIR.iterdir() if p.is_file())
    return sources

def resolve_source(name: str) -> Path:
    if name and name != "sample":
        candidate = UPLOAD_DIR / Path(name).name
        if candidate.exists():
            return candidate
    return SAMPLE_CSV
