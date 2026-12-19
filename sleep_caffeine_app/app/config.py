import os

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/sleep_caffeine",
)
SESSION_COOKIE_NAME = "session_id"
SESSION_DAYS = 7
CAFFEINE_HALF_LIFE_HOURS = 5.0
MAX_UPLOAD_BYTES = 2 * 1024 * 1024
