from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.database import APIKey, ProviderKey, UsageRecord, ModelConfig
from app.core.security import generate_api_key, encrypt_api_key, decrypt_api_key
from typing import Optional
import json


class APIKeyService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_api_key(
        self,
        user_id: str,
        name: str,
        prefix: str = "sk-ai-gw",
        provider: Optional[str] = None,
        allowed_models: Optional[list[str]] = None,
        rate_limit_rpm: int = 60,
        rate_limit_tpm: int = 100000,
    ) -> tuple[APIKey, str]:
        raw_key = generate_api_key(prefix)
        encrypted_key = encrypt_api_key(raw_key)

        api_key = APIKey(
            key=encrypted_key,
            key_prefix=prefix,
            name=name,
            user_id=user_id,
            provider=provider,
            allowed_models=json.dumps(allowed_models) if allowed_models else None,
            rate_limit_rpm=rate_limit_rpm,
            rate_limit_tpm=rate_limit_tpm,
        )
        self.session.add(api_key)
        await self.session.commit()
        await self.session.refresh(api_key)
        return api_key, raw_key

    async def get_api_key_by_raw(self, raw_key: str) -> Optional[APIKey]:
        encrypted_key = encrypt_api_key(raw_key)
        statement = select(APIKey).where(APIKey.key == encrypted_key, APIKey.is_active == True)
        result = await self.session.exec(statement)
        return result.first()

    async def get_api_key_by_id(self, key_id: str) -> Optional[APIKey]:
        statement = select(APIKey).where(APIKey.id == key_id)
        result = await self.session.exec(statement)
        return result.first()

    async def list_user_keys(self, user_id: str) -> list[APIKey]:
        statement = select(APIKey).where(APIKey.user_id == user_id)
        result = await self.session.exec(statement)
        return list(result.all())

    async def revoke_key(self, key_id: str) -> bool:
        api_key = await self.get_api_key_by_id(key_id)
        if api_key:
            api_key.is_active = False
            await self.session.commit()
            return True
        return False

    async def validate_key(self, raw_key: str) -> Optional[APIKey]:
        api_key = await self.get_api_key_by_raw(raw_key)
        if api_key and api_key.is_active:
            return api_key
        return None


class ProviderKeyService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_provider_key(
        self,
        user_id: str,
        provider: str,
        api_key: str,
        models: Optional[list[str]] = None,
    ) -> ProviderKey:
        encrypted_key = encrypt_api_key(api_key)
        provider_key = ProviderKey(
            user_id=user_id,
            provider=provider,
            api_key_encrypted=encrypted_key,
            models=json.dumps(models) if models else None,
        )
        self.session.add(provider_key)
        await self.session.commit()
        await self.session.refresh(provider_key)
        return provider_key

    async def get_provider_key(self, user_id: str, provider: str) -> Optional[ProviderKey]:
        statement = select(ProviderKey).where(
            ProviderKey.user_id == user_id,
            ProviderKey.provider == provider,
            ProviderKey.is_active == True,
        )
        result = await self.session.exec(statement)
        return result.first()

    async def get_decrypted_key(self, user_id: str, provider: str) -> Optional[str]:
        provider_key = await self.get_provider_key(user_id, provider)
        if provider_key:
            return decrypt_api_key(provider_key.api_key_encrypted)
        return None

    async def list_user_provider_keys(self, user_id: str) -> list[ProviderKey]:
        statement = select(ProviderKey).where(
            ProviderKey.user_id == user_id,
            ProviderKey.is_active == True,
        )
        result = await self.session.exec(statement)
        return list(result.all())


class UsageService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def record_usage(
        self,
        api_key_id: str,
        user_id: str,
        provider: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        success: bool,
        latency_ms: int,
        cost: float = 0.0,
    ) -> UsageRecord:
        record = UsageRecord(
            api_key_id=api_key_id,
            user_id=user_id,
            provider=provider,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            request_count=1,
            success_count=1 if success else 0,
            failure_count=0 if success else 1,
            cost=cost,
            latency_ms=latency_ms,
        )
        self.session.add(record)
        await self.session.commit()
        await self.session.refresh(record)
        return record

    async def get_usage_stats(self, user_id: str, days: int = 7) -> dict:
        from datetime import datetime, timedelta

        start_date = datetime.utcnow() - timedelta(days=days)
        statement = select(UsageRecord).where(
            UsageRecord.user_id == user_id,
            UsageRecord.created_at >= start_date,
        )
        result = await self.session.exec(statement)
        records = list(result.all())

        total_requests = sum(r.request_count for r in records)
        total_input_tokens = sum(r.input_tokens for r in records)
        total_output_tokens = sum(r.output_tokens for r in records)
        total_cost = sum(r.cost for r in records)
        success_count = sum(r.success_count for r in records)
        total_requests_count = sum(r.request_count for r in records)

        return {
            "total_requests": total_requests,
            "total_input_tokens": total_input_tokens,
            "total_output_tokens": total_output_tokens,
            "total_tokens": total_input_tokens + total_output_tokens,
            "total_cost": total_cost,
            "success_rate": (success_count / total_requests_count * 100) if total_requests_count > 0 else 0,
        }


class ModelConfigService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_model_config(
        self,
        provider: str,
        model_id: str,
        model_name: str,
        input_price_per_1m: float = 0.0,
        output_price_per_1m: float = 0.0,
        config: Optional[dict] = None,
    ) -> ModelConfig:
        model_config = ModelConfig(
            provider=provider,
            model_id=model_id,
            model_name=model_name,
            input_price_per_1m=input_price_per_1m,
            output_price_per_1m=output_price_per_1m,
            config=json.dumps(config) if config else None,
        )
        self.session.add(model_config)
        await self.session.commit()
        await self.session.refresh(model_config)
        return model_config

    async def get_model_config(self, provider: str, model_id: str) -> Optional[ModelConfig]:
        statement = select(ModelConfig).where(
            ModelConfig.provider == provider,
            ModelConfig.model_id == model_id,
            ModelConfig.is_active == True,
        )
        result = await self.session.exec(statement)
        return result.first()

    async def list_models(self, provider: Optional[str] = None) -> list[ModelConfig]:
        if provider:
            statement = select(ModelConfig).where(
                ModelConfig.provider == provider,
                ModelConfig.is_active == True,
            )
        else:
            statement = select(ModelConfig).where(ModelConfig.is_active == True)
        result = await self.session.exec(statement)
        return list(result.all())

    async def calculate_cost(self, provider: str, model_id: str, input_tokens: int, output_tokens: int) -> float:
        model_config = await self.get_model_config(provider, model_id)
        if not model_config:
            return 0.0
        input_cost = (input_tokens / 1_000_000) * model_config.input_price_per_1m
        output_cost = (output_tokens / 1_000_000) * model_config.output_price_per_1m
        return input_cost + output_cost
