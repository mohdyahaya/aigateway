
"""Credential access rules for Opada AI Gateway.

This module defines access modes only. It does not store keys,
authenticate users, or make provider requests.
"""

from typing import Literal


AccessMode = Literal["opada_managed", "byok"]


class CredentialPolicyError(Exception):
    """Raised when a credential access request is invalid."""


def validate_access_mode(access_mode: str) -> AccessMode:
    """Accept only explicitly supported credential access modes."""

    if access_mode not in ("opada_managed", "byok"):
        raise CredentialPolicyError(
            "Unsupported credential access mode."
        )

    return access_mode  # type: ignore[return-value]


def resolve_credential_owner(
    access_mode: str,
    authenticated_customer_id: str | None = None,
) -> dict:
    """Describe the credential owner without retrieving any secret."""

    mode = validate_access_mode(access_mode)

    if mode == "opada_managed":
        return {
            "access_mode": mode,
            "credential_owner": "opada",
            "customer_id": None,
        }

    if not authenticated_customer_id:
        raise CredentialPolicyError(
            "Customer authentication is required for BYOK access."
        )

    return {
        "access_mode": mode,
        "credential_owner": "customer",
        "customer_id": authenticated_customer_id,
    }
