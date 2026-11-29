import os
from dotenv import load_dotenv

# Load environment variables from .env file if available
load_dotenv()


class Config:
    # MySQL connection settings
    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DB = os.getenv("MYSQL_DB", "STUDENT_MANAGEMENT_DB")

    # Flask session security
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")
