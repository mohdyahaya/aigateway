
import os
from dotenv import load_dotenv
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, SecretStr

from providers.mock_provider import generate_response

from providers.provider_registry import get_provider_status
from model_catalogue import get_available_models, get_catalogue
from database import check_database_connection
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import Depends, status
from pydantic import EmailStr
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func
from sqlalchemy.orm import Session

from database import SessionLocal
from models import CustomerAccount, ProviderConnection, UsageRecord

from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from typing import Literal
from security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)

from credential_vault import (
    CredentialVaultError,
    encrypt_api_key,
)

load_dotenv()

def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_customer(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db),
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    try:
        payload = decode_access_token(token)
        customer_id = int(payload["sub"])

        if customer_id <= 0:
            raise ValueError("Invalid customer ID")

    except (InvalidTokenError, ValueError, TypeError, KeyError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    customer = db.get(CustomerAccount, customer_id)

    if customer is None or not customer.is_active:
        raise HTTPException(
            status_code=401,
            detail="Customer account is unavailable.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return customer
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="Opada AI Gateway",
    description="A multi-model AI gateway built by Opada Technology.",
    version="0.2.0",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)

AVAILABLE_MODELS = get_available_models()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    provider: str = "mock"
    model: str = "opada-development-mock"

class GatewayChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    provider: Literal["mock", "openai", "anthropic", "google"] = "mock"
    model: str = "opada-development-mock"
    access_mode: Literal[
        "development",
        "opada_managed",
        "byok",
    ] = "development"

class RegistrationRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

class ProviderConnectionRequest(BaseModel):
    provider_id: str = Field(
        pattern="^(openai|anthropic|google)$"
    )

class CredentialRequest(BaseModel):
    api_key: SecretStr = Field(
        min_length=8,
        max_length=4096,
    )

@app.get("/")
def root():
    return {
        "message": "Welcome to Opada AI Gateway",
        "status": "running",
        "version": "0.2.0",
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Opada AI Gateway API",
    }

@app.get("/api/database/status")
def database_status(
    customer: CustomerAccount = Depends(get_current_customer),
):
    result = check_database_connection()
    connected = bool(result.get("connected", False))

    return {
        "connected": connected,
        "message": (
            "Database connectivity check completed."
            if connected
            else "Database connection unavailable."
        ),
    }


@app.get("/api/config/status")
def config_status(
    customer: CustomerAccount = Depends(get_current_customer),
):
    return {
        "message": "Configuration status is restricted to authenticated customers."
    }


@app.get("/api/providers/status")
def providers_status(
    customer: CustomerAccount = Depends(get_current_customer),
):
    return {
        "message": "Provider status is restricted to authenticated customers."
    }


@app.get("/api/models")
def list_models():
    return {
        "models": [
            {
                **model,
                "provider": provider,
                "simulated": True,
            }
            for provider, models in AVAILABLE_MODELS.items()
            for model in models
        ]
    }

@app.post("/api/chat")
def chat(
    request: ChatRequest,
    customer: CustomerAccount = Depends(get_current_customer),
):
    if request.provider not in AVAILABLE_MODELS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported provider. Available provider: mock.",
        )

    valid_model_ids = [
        model["id"] for model in AVAILABLE_MODELS[request.provider]
    ]

    if request.model not in valid_model_ids:
        raise HTTPException(
            status_code=400,
            detail="Model not found for the selected provider.",
        )

    try:
        return generate_response(request.message, request.model)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.get("/api/catalogue")
def model_catalogue(
    customer: CustomerAccount = Depends(get_current_customer),
):
    return {
        "message": "Model catalogue is restricted to authenticated customers."
    }

@app.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register_customer(
    request: RegistrationRequest,
    db: Session = Depends(get_db),
):
    email = str(request.email).strip().lower()

    existing_customer = (
        db.query(CustomerAccount)
        .filter(CustomerAccount.email == email)
        .first()
    )

    if existing_customer:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        )

    customer = CustomerAccount(
        email=email,
        password_hash=hash_password(request.password),
        is_active=True,
    )

    try:
        db.add(customer)
        db.commit()
        db.refresh(customer)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        )

    return {
        "message": "Customer account created successfully.",
        "customer": {
            "id": customer.id,
            "email": customer.email,
            "is_active": customer.is_active,
            "created_at": customer.created_at,
        },
    }

@app.post("/api/auth/login")
@limiter.limit("5/minute")
def login_customer(
    request: Request,
    login_data: LoginRequest,
    db: Session = Depends(get_db),
):
    email = str(login_data.email).strip().lower()

    customer = (
        db.query(CustomerAccount)
        .filter(CustomerAccount.email == email)
        .first()
    )

    if (
        customer is None
        or not verify_password(
            login_data.password,
            customer.password_hash,
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not customer.is_active:
        raise HTTPException(
            status_code=403,
            detail="This customer account is inactive.",
        )

    try:
        access_token = create_access_token(customer.id)
    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="Authentication is not configured.",
        )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": 1800,
    }

@app.get("/api/auth/me")
def get_my_account(
    customer: CustomerAccount = Depends(get_current_customer),
):
    return {
        "id": customer.id,
        "email": customer.email,
        "is_active": customer.is_active,
    }


@app.post("/api/connections", status_code=201)
def create_provider_connection(
    request: ProviderConnectionRequest,
    customer: CustomerAccount = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    """Register a customer's BYOK provider connection without storing a key."""

    existing = (
        db.query(ProviderConnection)
        .filter(
            ProviderConnection.customer_id == customer.id,
            ProviderConnection.provider_id == request.provider_id,
            ProviderConnection.access_mode == "byok",
        )
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="You already have a connection record for this provider.",
        )

    connection = ProviderConnection(
        customer_id=customer.id,
        provider_id=request.provider_id,
        access_mode="byok",
        is_enabled=False,
    )

    db.add(connection)
    db.commit()
    db.refresh(connection)

    return {
        "message": "Provider connection record created. "
                   "Credentials have not been added, and the connection is disabled.",
        "connection": {
            "id": connection.id,
            "provider_id": connection.provider_id,
            "access_mode": connection.access_mode,
            "is_enabled": connection.is_enabled,
            "credentials_configured": bool(connection.encrypted_api_key),
            "created_at": connection.created_at,
        },
    }


@app.get("/api/connections")
def list_provider_connections(
    customer: CustomerAccount = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    """List only the authenticated customer's BYOK connection records."""

    connections = (
        db.query(ProviderConnection)
        .filter(
            ProviderConnection.customer_id == customer.id,
            ProviderConnection.access_mode == "byok",
        )
        .order_by(ProviderConnection.id.desc())
        .all()
    )

    return {
        "connections": [
            {
                "id": connection.id,
                "provider_id": connection.provider_id,
                "access_mode": connection.access_mode,
                "is_enabled": connection.is_enabled,
                "credentials_configured": False,
                "created_at": connection.created_at,
            }
            for connection in connections
        ]
    }


@app.put("/api/connections/{connection_id}/credential")
def save_provider_credential(
    connection_id: int,
    request: CredentialRequest,
    customer: CustomerAccount = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    """Add or replace an encrypted BYOK credential."""

    connection = (
        db.query(ProviderConnection)
        .filter(
            ProviderConnection.id == connection_id,
            ProviderConnection.customer_id == customer.id,
            ProviderConnection.access_mode == "byok",
        )
        .first()
    )

    if connection is None:
        raise HTTPException(
            status_code=404,
            detail="Provider connection not found.",
        )

    api_key = request.api_key.get_secret_value()

    if not api_key.strip():
        raise HTTPException(
            status_code=422,
            detail="An API key cannot be empty.",
        )

    try:
        encrypted_key = encrypt_api_key(api_key)
    except CredentialVaultError:
        raise HTTPException(
            status_code=503,
            detail="Credential encryption is not configured correctly.",
        )

    # Store only the encrypted value; keep the connection disabled.
    connection.encrypted_api_key = encrypted_key
    connection.is_enabled = False

    db.commit()
    db.refresh(connection)

    return {
        "message": "Credential encrypted and saved successfully. "
                   "The connection remains disabled.",
        "connection": {
            "id": connection.id,
            "provider_id": connection.provider_id,
            "access_mode": connection.access_mode,
            "is_enabled": connection.is_enabled,
            "credentials_configured": True,
        },
    }


@app.get("/api/connections/{connection_id}/credential-status")
def get_provider_credential_status(
    connection_id: int,
    customer: CustomerAccount = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    """Check credential presence without revealing its contents."""

    connection = (
        db.query(ProviderConnection)
        .filter(
            ProviderConnection.id == connection_id,
            ProviderConnection.customer_id == customer.id,
            ProviderConnection.access_mode == "byok",
        )
        .first()
    )

    if connection is None:
        raise HTTPException(
            status_code=404,
            detail="Provider connection not found.",
        )

    return {
        "connection_id": connection.id,
        "provider_id": connection.provider_id,
        "credentials_configured": bool(connection.encrypted_api_key),
        "is_enabled": connection.is_enabled,
    }


@app.delete("/api/connections/{connection_id}/credential")
def delete_provider_credential(
    connection_id: int,
    customer: CustomerAccount = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    """Remove a stored credential from the customer's own connection."""

    connection = (
        db.query(ProviderConnection)
        .filter(
            ProviderConnection.id == connection_id,
            ProviderConnection.customer_id == customer.id,
            ProviderConnection.access_mode == "byok",
        )
        .first()
    )

    if connection is None:
        raise HTTPException(
            status_code=404,
            detail="Provider connection not found.",
        )

    connection.encrypted_api_key = None
    connection.is_enabled = False

    db.commit()

    return {
        "message": "Credential removed successfully.",
        "connection_id": connection.id,
        "credentials_configured": False,
        "is_enabled": False,
    }

@app.get("/api/usage/summary")
def usage_summary(
    current_customer=Depends(get_current_customer),
):
    """Return usage statistics for the authenticated customer."""

    db = SessionLocal()

    try:
        customer_filter = UsageRecord.customer_id == current_customer.id

        total_requests = (
            db.query(func.count(UsageRecord.id))
            .filter(customer_filter)
            .scalar()
        ) or 0

        successful_requests = (
            db.query(func.count(UsageRecord.id))
            .filter(
                customer_filter,
                UsageRecord.success.is_(True),
            )
            .scalar()
        ) or 0

        failed_requests = (
            db.query(func.count(UsageRecord.id))
            .filter(
                customer_filter,
                UsageRecord.success.is_(False),
            )
            .scalar()
        ) or 0

        recent_records = (
            db.query(UsageRecord)
            .filter(customer_filter)
            .order_by(UsageRecord.created_at.desc(), UsageRecord.id.desc())
            .limit(10)
            .all()
        )

        return {
            "customer_id": current_customer.id,
            "total_requests": total_requests,
            "successful_requests": successful_requests,
            "failed_requests": failed_requests,
            "recent_activity": [
                {
                    "id": record.id,
                    "provider": record.provider_id,
                    "model": record.model_id,
                    "success": record.success,
                    "status_code": record.status_code,
                    "simulated": record.simulated,
                    "created_at": (
                        record.created_at.isoformat()
                        if record.created_at
                        else None
                    ),
                }
                for record in recent_records
            ],
        }

    finally:
        db.close()

@app.post("/api/gateway/chat")
def gateway_chat(
    request: GatewayChatRequest,
    current_customer=Depends(get_current_customer),
):
    """Authenticated, mock-only gateway endpoint."""

    # Real provider integrations are not enabled yet.
    if request.provider != "mock":
        raise HTTPException(
            status_code=501,
            detail=(
                f"The {request.provider} integration is not enabled yet. "
                "Only mock development responses are currently supported."
            ),
        )

    # Mock requests must use the development access mode.
    if request.access_mode != "development":
        raise HTTPException(
            status_code=400,
            detail=(
                "The mock provider only supports "
                "the development access mode."
            ),
        )

    # Validate that the requested mock model exists.

    available_mock_models = AVAILABLE_MODELS.get("mock", [])

    if not any(
        model.get("id") == request.model
        for model in available_mock_models
    ):
        raise HTTPException(
            status_code=400,
            detail="The requested mock model is not available.",
        )

    # Generate a simulated response only.

    # Generate a simulated response only.
    response = generate_response(
        request.message,
        request.model,
    )

    # Record successful usage for the authenticated customer.
    db = SessionLocal()

    try:
        usage_record = UsageRecord(
            customer_id=current_customer.id,
            provider_id="mock",
            model_id=request.model,
            success=True,
            status_code=200,
            simulated=True,
        )

        db.add(usage_record)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to record request usage.",
        )
    finally:
        db.close()

    return {
        "success": True,
        "customer_id": current_customer.id,
        "provider": "mock",
        "model": request.model,
        "access_mode": "development",
        "simulated": True,
        "response": response,
    }
