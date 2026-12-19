from datetime import time
from sqlalchemy import Float, String, Time
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

class Users(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(100))
    password: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="user")
    target_sleep_hours: Mapped[float] = mapped_column(Float, default=8.0)
    target_bedtime: Mapped[time] = mapped_column(Time, default=time(23, 30))
