
"""Encryption utilities for provider credentials."""

import os

from cryptography.fernet import Fernet, InvalidToken


class CredentialVaultError(Exception):
    """Raised when credential encryption or decryption fails."""


def _get_fernet() -> Fernet:
    """Load the private encryption key from the backend environment."""

    key = os.getenv("CREDENTIAL_ENCRYPTION_KEY", "").strip()

    if not key:
        raise CredentialVaultError(
            "Credential encryption is not configured."
        )

    try:
        return Fernet(key.encode("utf-8"))
    except (ValueError, TypeError):
        raise CredentialVaultError(
            "The credential encryption key is invalid."
        )


def encrypt_api_key(api_key: str) -> str:
    """Encrypt a provider API key before database storage."""

    if not api_key or not api_key.strip():
        raise ValueError("An API key is required.")

    encrypted = _get_fernet().encrypt(
        api_key.encode("utf-8")
    )

    return encrypted.decode("utf-8")


def decrypt_api_key(encrypted_api_key: str) -> str:
    """Decrypt a stored API key for internal backend use only."""

    try:
        decrypted = _get_fernet().decrypt(
            encrypted_api_key.encode("utf-8")
        )
        return decrypted.decode("utf-8")
    except (InvalidToken, UnicodeDecodeError, ValueError):
        raise CredentialVaultError(
            "The stored credential could not be decrypted."
        )
