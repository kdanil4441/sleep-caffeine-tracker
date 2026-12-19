from datetime import datetime
from typing import Optional
from sqlalchemy import DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.users import Users

class SleepLogs(Base):
    __tablename__ = "sleep_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    sleep_start: Mapped[datetime] = mapped_column(DateTime)
    sleep_end: Mapped[datetime] = mapped_column(DateTime)
    quality: Mapped[int] = mapped_column()
    energy_day: Mapped[int] = mapped_column()
    note: Mapped[Optional[str]] = mapped_column(Text, default="")

    updated_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), default=None)
    user: Mapped[Users] = relationship(foreign_keys=[user_id])
    updated_by: Mapped[Optional[Users]] = relationship(foreign_keys=[updated_by_id])
