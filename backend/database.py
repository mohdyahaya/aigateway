
import os

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

# Load private settings from backend/.env.
load_dotenv()

required_settings = [
    "DATABASE_USER",
    "DATABASE_PASSWORD",
    "DATABASE_HOST",
    "DATABASE_PORT",
    "DATABASE_NAME",
]

missing_settings = [
    name for name in required_settings
    if not os.getenv(name, "").strip()
]

if missing_settings:
    raise RuntimeError(
        "Missing database settings: "
        + ", ".join(missing_settings)
    )

database_url = URL.create(
    drivername="postgresql+psycopg",
    username=os.environ["DATABASE_USER"],
    password=os.environ["DATABASE_PASSWORD"],
    host=os.environ["DATABASE_HOST"],
    port=int(os.environ["DATABASE_PORT"]),
    database=os.environ["DATABASE_NAME"],
)

engine = create_engine(
    database_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=5,
)

from sqlalchemy.orm import sessionmaker

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

def check_database_connection() -> dict:
    """Test PostgreSQL connectivity without revealing credentials."""

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "connected": True,
            "database": os.environ["DATABASE_NAME"],
            "message": "Database connection successful.",
        }

    except SQLAlchemyError:
        return {
            "connected": False,
            "message": (
                "Database connection failed. "
                "Check the private settings and PostgreSQL service."
            ),
        }
