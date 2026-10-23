
import os
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash


password_hasher = PasswordHash.recommended()

JWT_ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    """Return a secure hash of a customer's password."""
    return password_hasher.hash(password)


def verify_password(
    password: str,
    password_hash: str,
) -> bool:
    """Check a password against its stored hash."""
    return password_hasher.verify(password, password_hash)


def create_access_token(
    customer_id: int,
    expires_minutes: int = 30,
) -> str:
    """Create a signed JWT for an authenticated customer."""
    secret = os.getenv("JWT_SECRET_KEY", "").strip()

    if not secret:
        raise RuntimeError(
            "JWT_SECRET_KEY is missing from the backend environment."
        )

    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(customer_id),
        "iat": now,
        "exp": now + timedelta(minutes=expires_minutes),
    }

    return jwt.encode(
        payload,
        secret,
        algorithm=JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> dict:
    """Verify a JWT and return its validated claims."""
    secret = os.getenv("JWT_SECRET_KEY", "").strip()

    if not secret:
        raise RuntimeError(
            "JWT_SECRET_KEY is missing from the backend environment."
        )

    return jwt.decode(
        token,
        secret,
        algorithms=[JWT_ALGORITHM],
        options={"require": ["sub", "iat", "exp"]},
    )
