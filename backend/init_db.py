
from sqlalchemy import inspect, text

from database import engine
from models import Base


def initialize_database() -> None:
    """Create the application tables for local development."""

    with engine.begin() as connection:
        connection.execute(text("CREATE SCHEMA IF NOT EXISTS app"))

    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)
    tables = inspector.get_table_names(schema="app")

    print("Database initialization successful.")
    print("Tables in app schema:")

    for table in sorted(tables):
        print(f"- {table}")


if __name__ == "__main__":
    initialize_database()
