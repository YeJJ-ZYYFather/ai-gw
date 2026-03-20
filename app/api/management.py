from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.schemas.chat import APIKeyCreate, APIKeyResponse, ProviderKeyCreate, ProviderKeyResponse, ModelConfigCreate, ModelConfigResponse
from app.services.manager import APIKeyService, ProviderKeyService, UsageService, ModelConfigService
from app.core.dependencies import get_current_user_id, get_current_api_key
from app.models.database import APIKey
from typing import Optional

router = APIRouter(prefix="/api/v1", tags=["management"])


def get_session(request: Request) -> AsyncSession:
    return request.app.state.session


@router.post("/keys", response_model=dict)
async def create_api_key(
    body: APIKeyCreate,
    user_id: str = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    api_key_service = APIKeyService(session)
    import json
    allowed_models = body.allowed_models

    api_key, raw_key = await api_key_service.create_api_key(
        user_id=user_id,
        name=body.name,
        prefix=body.prefix,
        provider=body.provider,
        allowed_models=allowed_models,
        rate_limit_rpm=body.rate_limit_rpm,
        rate_limit_tpm=body.rate_limit_tpm,
    )

    return {
        "id": api_key.id,
        "key": raw_key,
        "name": api_key.name,
        "created_at": api_key.created_at.isoformat(),
    }


@router.get("/keys", response_model=list[dict])
async def list_api_keys(
    user_id: str = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    api_key_service = APIKeyService(session)
    keys = await api_key_service.list_user_keys(user_id)
    return [
        {
            "id": k.id,
            "name": k.name,
            "key_prefix": k.key_prefix,
            "provider": k.provider,
            "is_active": k.is_active,
            "rate_limit_rpm": k.rate_limit_rpm,
            "rate_limit_tpm": k.rate_limit_tpm,
            "created_at": k.created_at.isoformat(),
            "last_used_at": k.last_used_at.isoformat() if k.last_used_at else None,
        }
        for k in keys
    ]


@router.delete("/keys/{key_id}")
async def revoke_api_key(
    key_id: str,
    user_id: str = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    api_key_service = APIKeyService(session)
    api_key = await api_key_service.get_api_key_by_id(key_id)

    if not api_key or api_key.user_id != user_id:
        raise HTTPException(status_code=404, detail="API key not found")

    await api_key_service.revoke_key(key_id)
    return {"message": "API key revoked successfully"}


@router.post("/provider-keys", response_model=dict)
async def create_provider_key(
    body: ProviderKeyCreate,
    user_id: str = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    provider_key_service = ProviderKeyService(session)
    provider_key = await provider_key_service.create_provider_key(
        user_id=user_id,
        provider=body.provider,
        api_key=body.api_key,
        models=body.models,
    )
    return {
        "id": provider_key.id,
        "provider": provider_key.provider,
        "is_active": provider_key.is_active,
        "created_at": provider_key.created_at.isoformat(),
    }


@router.get("/provider-keys", response_model=list[dict])
async def list_provider_keys(
    user_id: str = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    provider_key_service = ProviderKeyService(session)
    keys = await provider_key_service.list_user_provider_keys(user_id)
    return [
        {
            "id": k.id,
            "provider": k.provider,
            "is_active": k.is_active,
            "created_at": k.created_at.isoformat(),
        }
        for k in keys
    ]


@router.post("/models", response_model=dict)
async def create_model_config(
    body: ModelConfigCreate,
    user_id: str = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    model_service = ModelConfigService(session)
    model_config = await model_service.create_model_config(
        provider=body.provider,
        model_id=body.model_id,
        model_name=body.model_name,
        input_price_per_1m=body.input_price_per_1m,
        output_price_per_1m=body.output_price_per_1m,
        config=body.config,
    )
    return {
        "id": model_config.id,
        "provider": model_config.provider,
        "model_id": model_config.model_id,
        "model_name": model_config.model_name,
        "input_price_per_1m": model_config.input_price_per_1m,
        "output_price_per_1m": model_config.output_price_per_1m,
        "is_active": model_config.is_active,
        "created_at": model_config.created_at.isoformat(),
    }


@router.get("/models", response_model=list[dict])
async def list_models(
    provider: Optional[str] = None,
    user_id: str = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    model_service = ModelConfigService(session)
    models = await model_service.list_models(provider=provider)
    return [
        {
            "id": m.id,
            "provider": m.provider,
            "model_id": m.model_id,
            "model_name": m.model_name,
            "input_price_per_1m": m.input_price_per_1m,
            "output_price_per_1m": m.output_price_per_1m,
            "is_active": m.is_active,
            "created_at": m.created_at.isoformat(),
        }
        for m in models
    ]


@router.get("/usage")
async def get_usage_stats(
    days: int = 7,
    user_id: str = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    usage_service = UsageService(session)
    stats = await usage_service.get_usage_stats(user_id, days)
    return stats
