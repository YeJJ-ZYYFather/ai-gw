from fastapi import Header, HTTPException, Depends
from typing import Optional
from app.models.database import APIKey
from app.services.manager import APIKeyService


async def get_current_api_key(
    authorization: Optional[str] = Header(None),
    session = None,
) -> APIKey:
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header missing")

    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=401, detail="Invalid authorization header format")

    raw_key = parts[1]
    api_key_service = APIKeyService(session)
    api_key = await api_key_service.validate_key(raw_key)

    if not api_key:
        raise HTTPException(status_code=401, detail="Invalid or expired API key")

    return api_key


async def get_current_user_id(
    api_key: APIKey = Depends(get_current_api_key),
) -> str:
    return api_key.user_id
