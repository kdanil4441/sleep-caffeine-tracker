from datetime import datetime, time, timedelta
from sqlalchemy import func, select

from app.auth import hash_password
from app.database import Base, SessionLocal, engine
from app.models import CaffeineLogs, Drinks, SleepLogs, Users

DEFAULT_DRINKS = [
    ("Эспрессо", "кофе", 80, 30),
    ("Американо", "кофе", 100, 200),
    ("Капучино", "кофе", 85, 250),
    ("Энергетик (банка 0.5)", "энергетик", 150, 500),
    ("Зелёный чай", "чай", 35, 250),
]

def init_db() -> None:
    Base.metadata.create_all(engine)

    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(Users)) == 0:
            db.add_all(
                [
                    Users(
                        email="admin@example.com",
                        username="admin",
                        password=hash_password("admin123"),
                        role="admin",
                        target_sleep_hours=8.0,
                        target_bedtime=time(23, 30),
                    ),
                    Users(
                        email="mod@example.com",
                        username="moderator",
                        password=hash_password("mod123"),
                        role="moderator",
                        target_sleep_hours=8.0,
                        target_bedtime=time(23, 30),
                    ),
                    Users(
                        email="user@example.com",
                        username="user",
                        password=hash_password("user123"),
                        role="user",
                        target_sleep_hours=8.0,
                        target_bedtime=time(23, 30),
                    ),
                ]
            )
            db.commit()

        if db.scalar(select(func.count()).select_from(Drinks)) == 0:
            db.add_all(
                [
                    Drinks(name=n, category=c, default_caffeine_mg=mg, volume_ml=vol)
                    for n, c, mg, vol in DEFAULT_DRINKS
                ]
            )
            db.commit()

        student = db.scalar(select(Users).where(Users.email == "user@example.com"))
        if student and db.scalar(select(func.count()).select_from(SleepLogs).where(SleepLogs.user_id == student.id)) == 0:
            now = datetime.now().replace(minute=0, second=0, microsecond=0)
            for days_ago, hours, q, e, note in [
                (1, 6.5, 3, 3, "Поздно делал лабу"),
                (2, 7.0, 4, 4, "Нормальный сон"),
                (3, 8.0, 5, 5, "Отлично выспался"),
                (4, 5.5, 2, 2, "Недосып"),
            ]:
                wake = now - timedelta(days=days_ago)
                wake = wake.replace(hour=7, minute=30)
                start = wake - timedelta(hours=hours)
                db.add(
                    SleepLogs(
                        user_id=student.id,
                        sleep_start=start,
                        sleep_end=wake,
                        quality=q,
                        energy_day=e,
                        note=note,
                    )
                )
            db.commit()

        if student and db.scalar(select(func.count()).select_from(CaffeineLogs).where(CaffeineLogs.user_id == student.id)) == 0:
            espresso = db.scalar(select(Drinks).where(Drinks.name == "Эспрессо"))
            db.add(
                CaffeineLogs(
                    user_id=student.id,
                    drink_id=espresso.id if espresso else None,
                    consumed_at=datetime.now().replace(hour=9, minute=30),
                    caffeine_mg=80,
                    note="Утренний кофе",
                )
            )
            db.commit()

if __name__ == "__main__":
    init_db()
    print("База инициализирована.")
