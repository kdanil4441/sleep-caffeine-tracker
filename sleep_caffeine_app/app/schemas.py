from datetime import datetime, time
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

class RegisterSchema(BaseModel):
    email: EmailStr
    username: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=6, max_length=128)
    target_sleep_hours: float = Field(default=8.0, ge=4.0, le=12.0)
    target_bedtime: time = Field(default=time(23, 30))

class LoginSchema(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)

class SleepLogCreate(BaseModel):
    sleep_start: datetime
    sleep_end: datetime
    quality: int = Field(ge=1, le=5)
    energy_day: int = Field(ge=1, le=5)
    note: Optional[str] = Field(default="", max_length=500)

    @model_validator(mode="after")
    def validate_dates(self):
        if self.sleep_end <= self.sleep_start:
            raise ValueError("Время подъёма должно быть позже времени засыпания.")
        duration_hours = (self.sleep_end - self.sleep_start).total_seconds() / 3600
        if duration_hours > 24:
            raise ValueError("Длительность сна не может превышать 24 часа.")
        return self

class CaffeineLogCreate(BaseModel):
    drink_id: Optional[int] = None
    consumed_at: datetime
    caffeine_mg: int = Field(gt=0, le=1000)
    note: Optional[str] = Field(default="", max_length=300)

class DrinkCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    category: str = Field(min_length=2, max_length=50)
    default_caffeine_mg: int = Field(gt=0, le=1000)
    volume_ml: int = Field(gt=0, le=2000)

    @field_validator("category")
    @classmethod
    def check_category(cls, v: str) -> str:
        allowed = {"кофе", "чай", "энергетик", "газировка", "другое"}
        val = v.strip().lower()
        if val not in allowed:
            raise ValueError(f"Категория должна быть одной из: {', '.join(sorted(allowed))}")
        return val
