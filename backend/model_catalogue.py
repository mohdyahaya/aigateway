
from providers.provider_registry import get_provider_status


# Access modes planned for the gateway.
ACCESS_MODES = ["opada_managed", "byok"]


PROVIDER_CATALOGUE = [
    {
        "id": "mock",
        "name": "Opada Development",
        "integration_status": "ready",
        "access_modes": ["development"],
    },
    {
        "id": "openai",
        "name": "OpenAI",
        "integration_status": "planned",
        "access_modes": ACCESS_MODES,
    },
    {
        "id": "anthropic",
        "name": "Anthropic (Claude)",
        "integration_status": "planned",
        "access_modes": ACCESS_MODES,
    },
    {
        "id": "google",
        "name": "Google Gemini",
        "integration_status": "planned",
        "access_modes": ACCESS_MODES,
    },
]


# Only simulated models are currently enabled.
MODEL_CATALOGUE = [
    {
        "id": "opada-development-mock",
        "provider": "mock",
        "name": "Opada Development Mock",
        "description": "Simulated responses for free local testing.",
        "simulated": True,
        "chat_enabled": True,
    },
    {
        "id": "opada-development-mock-v2",
        "provider": "mock",
        "name": "Opada Development Mock V2",
        "description": "Alternative simulated model for testing selection.",
        "simulated": True,
        "chat_enabled": True,
    },
]


def get_available_models() -> dict:
    """Return models currently enabled for chat."""

    available = {}

    for model in MODEL_CATALOGUE:
        if model["chat_enabled"]:
            available.setdefault(model["provider"], []).append(
                {
                    "id": model["id"],
                    "name": model["name"],
                    "description": model["description"],
                }
            )

    return available


def get_catalogue() -> dict:
    """Return public catalogue metadata without exposing secrets."""

    status_by_id = {
        provider["id"]: provider
        for provider in get_provider_status()
    }

    providers = []

    for provider in PROVIDER_CATALOGUE:
        provider_status = status_by_id.get(provider["id"], {})

        providers.append(
            {
                **provider,
                "admin_key_configured": provider_status.get(
                    "configured", False
                ),
            }
        )

    return {
        "providers": providers,
        "models": MODEL_CATALOGUE,
        "supported_access_modes": ACCESS_MODES,
    }
