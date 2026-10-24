
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

# Make the backend modules importable when pytest runs from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import main


@pytest.fixture
def client():
    """Create a test client without connecting to a real customer account."""
    main.app.dependency_overrides[main.get_current_customer] = (
        lambda: SimpleNamespace(id=999999)
    )

    with TestClient(main.app) as test_client:
        yield test_client

    main.app.dependency_overrides.clear()


def test_health_endpoint(client):
    response = client.get("/api/health")

    assert response.status_code == 200


def test_gateway_requires_authentication():
    with TestClient(main.app) as test_client:
        response = test_client.post(
            "/api/gateway/chat",
            json={
                "provider": "mock",
                "model": "opada-development-mock",
                "access_mode": "development",
                "message": "Hello Opada",
            },
        )

    assert response.status_code == 401


def test_disabled_provider_is_rejected(client, monkeypatch):
    def unexpected_provider_call(*args, **kwargs):
        pytest.fail("A disabled provider must never be called.")

    monkeypatch.setattr(main, "generate_response", unexpected_provider_call)

    response = client.post(
        "/api/gateway/chat",
        json={
            "provider": "openai",
            "model": "some-model",
            "access_mode": "development",
            "message": "Test request",
        },
    )

    assert response.status_code == 501
    assert "not enabled yet" in response.json()["detail"]


def test_mock_requires_development_mode(client, monkeypatch):
    def unexpected_provider_call(*args, **kwargs):
        pytest.fail("Invalid access mode must be rejected before generation.")

    monkeypatch.setattr(main, "generate_response", unexpected_provider_call)

    response = client.post(
        "/api/gateway/chat",
        json={
            "provider": "mock",
            "model": "opada-development-mock",
            "access_mode": "production",
            "message": "Test request",
        },
    )

    assert response.status_code == 422


def test_unknown_mock_model_is_rejected(client, monkeypatch):
    def unexpected_provider_call(*args, **kwargs):
        pytest.fail("An unknown model must be rejected before generation.")

    monkeypatch.setattr(main, "generate_response", unexpected_provider_call)

    response = client.post(
        "/api/gateway/chat",
        json={
            "provider": "mock",
            "model": "model-that-does-not-exist",
            "access_mode": "development",
            "message": "Test request",
        },
    )

    assert response.status_code == 400
    assert "not available" in response.json()["detail"]


def test_mock_chat_succeeds_without_real_database(client, monkeypatch):
    fake_db = MagicMock()
    monkeypatch.setattr(main, "SessionLocal", lambda: fake_db)

    monkeypatch.setattr(
        main,
        "generate_response",
        lambda message, model: (
            "SIMULATED TEST RESPONSE: " + message
        ),
    )

    response = client.post(
        "/api/gateway/chat",
        json={
            "provider": "mock",
            "model": "opada-development-mock",
            "access_mode": "development",
            "message": "Hello Opada",
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert data["success"] is True
    assert data["provider"] == "mock"
    assert data["model"] == "opada-development-mock"
    assert data["access_mode"] == "development"
    assert data["simulated"] is True
    assert "SIMULATED TEST RESPONSE" in data["response"]

    # Confirm usage was written to the fake session, not the real database.
    fake_db.add.assert_called_once()
    saved_record = fake_db.add.call_args.args[0]
    assert saved_record.customer_id == 999999
    assert saved_record.provider_id == "mock"
    assert saved_record.simulated is True
    fake_db.commit.assert_called_once()
    fake_db.close.assert_called_once()

def test_customer_cannot_view_another_customers_credential_status(
    client, monkeypatch
):
    fake_db = MagicMock()
    fake_db.query.return_value.filter.return_value.first.return_value = None
    monkeypatch.setattr(main, "SessionLocal", lambda: fake_db)

    response = client.get(
        "/api/connections/12345/credential-status"
    )

    assert response.status_code == 404
    fake_db.close.assert_called_once()


def test_customer_cannot_replace_another_customers_credential(
    client, monkeypatch
):
    fake_db = MagicMock()
    fake_db.query.return_value.filter.return_value.first.return_value = None
    monkeypatch.setattr(main, "SessionLocal", lambda: fake_db)

    def unexpected_encryption(_api_key):
        raise AssertionError(
            "Encryption must not run for an unowned connection."
        )

    monkeypatch.setattr(
        main, "encrypt_api_key", unexpected_encryption
    )

    response = client.put(
        "/api/connections/12345/credential",
        json={"api_key": "test-only-not-a-real-key"},
    )

    assert response.status_code == 404
    fake_db.commit.assert_not_called()
    fake_db.close.assert_called_once()


def test_customer_cannot_delete_another_customers_credential(
    client, monkeypatch
):
    fake_db = MagicMock()
    fake_db.query.return_value.filter.return_value.first.return_value = None
    monkeypatch.setattr(main, "SessionLocal", lambda: fake_db)

    response = client.delete(
        "/api/connections/12345/credential"
    )

    assert response.status_code == 404
    fake_db.commit.assert_not_called()
    fake_db.close.assert_called_once()