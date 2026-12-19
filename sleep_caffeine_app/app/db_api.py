from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.sleep_logs import SleepLogs

def get_sleep_by_id(db: Session, log_id: int, user_id: int | None = None) -> SleepLogs | None:
    stmt = select(SleepLogs).where(SleepLogs.id == log_id)
    if user_id is not None:
        stmt = stmt.where(SleepLogs.user_id == user_id)
    return db.scalar(stmt)

def get_sleep_stats(db: Session, user_id: int) -> list[dict]:
    stats = []
    for label, col in (
        ("Качество сна", SleepLogs.quality),
        ("Энергия днём", SleepLogs.energy_day),
    ):
        row = db.execute(
            select(func.avg(col), func.max(col), func.min(col)).where(SleepLogs.user_id == user_id)
        ).one()
        stats.append({"metric": label, "avg": row[0], "max": row[1], "min": row[2]})
    return stats

def update_sleep_by_id(db: Session, log: SleepLogs, data: dict, updated_by_id: int) -> None:
    log.sleep_start = data["sleep_start"]
    log.sleep_end = data["sleep_end"]
    log.quality = data["quality"]
    log.energy_day = data["energy_day"]
    log.note = data["note"]
    log.updated_by_id = updated_by_id
    db.commit()
