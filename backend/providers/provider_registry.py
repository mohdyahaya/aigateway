
import os


PROVIDER_CONFIG = {
    "openai": {
        "name": "OpenAI",
        "env_key": "OPENAI_API_KEY",
        "models_ready": False,
    },
    "anthropic": {
        "name": "Anthropic (Claude)",
        "env_key": "ANTHROPIC_API_KEY",
        "models_ready": False,
    },
    "google": {
        "name": "Google Gemini",
        "env_key": "GOOGLE_API_KEY",
        "models_ready": False,
    },
}


def get_provider_status() -> list[dict]:
    """Return provider configuration status without exposing secrets."""

    providers = []

    for provider_id, config in PROVIDER_CONFIG.items():
        api_key = os.getenv(config["env_key"], "").strip()

        providers.append(
            {
                "id": provider_id,
                "name": config["name"],
                "configured": bool(api_key),
                "models_ready": config["models_ready"],
            }
        )

    return providers
