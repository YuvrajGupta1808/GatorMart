import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "ABC123")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    DB_CONFIG = {
        "host": os.getenv("DATABASE_HOST"),
        "user": os.getenv("DATABASE_USER"),
        "password": os.getenv("DATABASE_PASSWORD"),
        "database": os.getenv("DATABASE_DB"),
        "port": int(os.getenv("DATABASE_PORT", 3306)),
    }