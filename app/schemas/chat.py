from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: str = Field(default="gpt-4o")
    messages: list[ChatMessage]
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int = Field(default=4096, ge=1)
    stream: bool = False
    top_p: Optional[float] = Field(default=1.0, ge=0, le=1)
    stop: Optional[list[str]] = None


class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: list
    usage: dict


class UsageStats(BaseModel):
    total_requests: int
    total_tokens: int
    total_cost: float
    success_rate: float


class APIKeyCreate(BaseModel):
    name: str
    prefix: str = Field(default="sk-ai-gw", max_length=20)
    provider: Optional[str] = None
    allowed_models: Optional[list[str]] = None
    rate_limit_rpm: int = Field(default=60, ge=1)
    rate_limit_tpm: int = Field(default=100000, ge=1)


class APIKeyResponse(BaseModel):
    id: str
    key: str
    key_prefix: str
    name: str
    user_id: str
    provider: Optional[str] = None
    allowed_models: Optional[list[str]] = None
    is_active: bool
    rate_limit_rpm: int
    rate_limit_tpm: int
    created_at: datetime


class ProviderKeyCreate(BaseModel):
    provider: str
    api_key: str
    models: Optional[list[str]] = None


class ProviderKeyResponse(BaseModel):
    id: str
    provider: str
    is_active: bool
    created_at: datetime


class ModelConfigCreate(BaseModel):
    provider: str
    model_id: str
    model_name: str
    input_price_per_1m: float = 0.0
    output_price_per_1m: float = 0.0
    config: Optional[dict] = None


class ModelConfigResponse(BaseModel):
    id: str
    provider: str
    model_id: str
    model_name: str
    input_price_per_1m: float
    output_price_per_1m: float
    is_active: bool
    created_at: datetime
