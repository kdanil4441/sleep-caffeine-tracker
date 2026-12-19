from datetime import datetime
from typing import Optional
from sqlalchemy import DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.drinks import Drinks
from app.models.users import Users

class CaffeineLogs(Base):
    __tablename__ = "caffeine_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    drink_id: Mapped[Optional[int]] = mapped_column(ForeignKey("drinks.id", ondelete="SET NULL"), default=None)
    consumed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    caffeine_mg: Mapped[int] = mapped_column()
    note: Mapped[Optional[str]] = mapped_column(Text, default="")

    user: Mapped[Users] = relationship()
    drink: Mapped[Optional[Drinks]] = relationship()
