
"""Server-side access to Opada-managed provider credentials.

Never return credentials from API routes, log them, or send
them to the frontend.
"""

import os

from providers.provider_registry import PROVIDER_CONFIG


class CredentialConfigurationError(Exception):
    """Raised when a provider credential is unavailable."""


def get_admin_api_key(provider_id: str) -> str:
    """Retrieve a configured admin key for internal backend use only."""

    config = PROVIDER_CONFIG.get(provider_id)

    if config is None:
        raise CredentialConfigurationError(
            f"Unsupported provider: {provider_id}"
        )

    api_key = os.getenv(config["env_key"], "").strip()

    if not api_key:
        raise CredentialConfigurationError(
            f"No administrator credential is configured for {provider_id}."
        )

    return api_key
