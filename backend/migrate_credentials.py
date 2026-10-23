
from sqlalchemy import inspect, text

from database import engine


def migrate_credentials() -> None:
    """Add the nullable encrypted credential field if missing."""

    with engine.begin() as connection:
        connection.execute(
            text(
                """
                ALTER TABLE app.provider_connections
                ADD COLUMN IF NOT EXISTS encrypted_api_key TEXT NULL
                """
            )
        )

    columns = {
        column["name"]
        for column in inspect(engine).get_columns(
            "provider_connections",
            schema="app",
        )
    }

    if "encrypted_api_key" not in columns:
        raise RuntimeError(
            "Migration failed: encrypted_api_key was not found."
        )

    print("Credential schema migration successful.")
    print("Encrypted credential column is ready.")


if __name__ == "__main__":
    migrate_credentials()
