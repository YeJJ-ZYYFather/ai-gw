from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime
import uuid


class APIKey(SQLModel, table=True):
    __tablename__ = "api_keys"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    key: str = Field(index=True, unique=True)
    key_prefix: str = Field(default="sk-ai-gw")
    name: str
    user_id: str = Field(index=True)
    provider: Optional[str] = None
    allowed_models: Optional[str] = None
    is_active: bool = Field(default=True)
    rate_limit_rpm: int = Field(default=60)
    rate_limit_tpm: int = Field(default=100000)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_used_at: Optional[datetime] = None
    revoked_at: Optional[datetime] = None


class ProviderKey(SQLModel, table=True):
    __tablename__ = "provider_keys"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    user_id: str = Field(index=True)
    provider: str = Field(index=True)
    api_key_encrypted: str
    models: Optional[str] = None
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class UsageRecord(SQLModel, table=True):
    __tablename__ = "usage_records"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    api_key_id: str = Field(index=True)
    user_id: str = Field(index=True)
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    request_count: int = 1
    success_count: int = 0
    failure_count: int = 0
    cost: float = 0.0
    latency_ms: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class ModelConfig(SQLModel, table=True):
    __tablename__ = "model_configs"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    provider: str = Field(index=True)
    model_id: str
    model_name: str
    input_price_per_1m: float = 0.0
    output_price_per_1m: float = 0.0
    is_active: bool = Field(default=True)
    config: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
