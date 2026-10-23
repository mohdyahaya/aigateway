
import os


class OpenAIConfigurationError(Exception):
    """Raised when OpenAI configuration is missing."""


def check_openai_configuration() -> dict:
    """Check whether an OpenAI API key is configured.

    Never return the API key itself.
    This function does not contact OpenAI.
    """
    api_key = os.getenv("OPENAI_API_KEY", "").strip()

    if not api_key:
        raise OpenAIConfigurationError(
            "OpenAI API key is not configured."
        )

    return {
        "configured": True,
        "provider": "openai",
        "message": "OpenAI configuration is present. No API request was made.",
    }
