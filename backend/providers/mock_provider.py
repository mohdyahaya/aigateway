
def generate_response(message: str, model: str = "opada-development-mock") -> dict:
    """Return a simulated response for local development."""

    cleaned_message = message.strip()

    if not cleaned_message:
        raise ValueError("Message cannot be empty.")

    return {
        "provider": "mock",
        "model": model,
        "simulated": True,
        "reply": (
            "This is a simulated response from Opada AI Gateway. "
            "Your message was received successfully: "
            f'"{cleaned_message}" '
            f"The selected model is {model}. "
            "No external AI provider was contacted."
        ),
    }
