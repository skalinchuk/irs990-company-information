"""Security utilities for API authentication."""

from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from app.core.config import settings

api_key_header = APIKeyHeader(name=settings.api_key_header, auto_error=False)


async def verify_api_key(api_key: str | None = Security(api_key_header)) -> str:
    """
    Verify API key for protected endpoints.

    This is a simple API key authentication approach suitable for internal services.
    The API key should be:
    - Stored securely (environment variable)
    - Rotated periodically
    - Different for each environment

    Future improvements:
    - JWT tokens for more granular permissions
    - OAuth2 for third-party integrations
    - Rate limiting per API key
    - API key scopes/permissions
    """
    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    if api_key != settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key",
        )

    return api_key
