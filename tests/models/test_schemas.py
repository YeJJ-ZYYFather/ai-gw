import pytest
from datetime import datetime
from pydantic import ValidationError
from app.schemas.chat import (
    ChatMessage,
    ChatCompletionRequest,
    APIKeyCreate,
    ProviderKeyCreate,
    ModelConfigCreate,
)


class TestChatSchemas:
    def test_chat_message_valid(self):
        msg = ChatMessage(role="user", content="Hello")
        assert msg.role == "user"
        assert msg.content == "Hello"

    def test_chat_completion_request_defaults(self):
        req = ChatCompletionRequest(
            messages=[ChatMessage(role="user", content="Hello")]
        )
        assert req.model == "gpt-4o"
        assert req.temperature == 0.7
        assert req.max_tokens == 4096
        assert req.stream is False

    def test_chat_completion_request_custom_values(self):
        req = ChatCompletionRequest(
            model="gpt-4-turbo",
            messages=[ChatMessage(role="user", content="Hello")],
            temperature=0.9,
            max_tokens=1000,
            stream=True,
        )
        assert req.model == "gpt-4-turbo"
        assert req.temperature == 0.9
        assert req.max_tokens == 1000
        assert req.stream is True

    def test_chat_completion_request_temperature_bounds(self):
        with pytest.raises(ValidationError):
            ChatCompletionRequest(
                messages=[ChatMessage(role="user", content="Hello")],
                temperature=3.0,
            )

        with pytest.raises(ValidationError):
            ChatCompletionRequest(
                messages=[ChatMessage(role="user", content="Hello")],
                temperature=-1.0,
            )


class TestAPIKeySchemas:
    def test_api_key_create_defaults(self):
        key = APIKeyCreate(name="Test Key")
        assert key.name == "Test Key"
        assert key.prefix == "sk-ai-gw"
        assert key.rate_limit_rpm == 60
        assert key.rate_limit_tpm == 100000

    def test_api_key_create_custom(self):
        key = APIKeyCreate(
            name="Custom Key",
            prefix="sk-custom",
            provider="openai",
            allowed_models=["gpt-4o"],
            rate_limit_rpm=100,
            rate_limit_tpm=200000,
        )
        assert key.prefix == "sk-custom"
        assert key.provider == "openai"
        assert key.allowed_models == ["gpt-4o"]
        assert key.rate_limit_rpm == 100

    def test_api_key_prefix_max_length(self):
        with pytest.raises(ValidationError):
            APIKeyCreate(name="Test", prefix="sk-too-long-prefix-12345")


class TestProviderKeySchemas:
    def test_provider_key_create(self):
        key = ProviderKeyCreate(
            provider="openai",
            api_key="sk-test-key",
        )
        assert key.provider == "openai"
        assert key.api_key == "sk-test-key"

    def test_provider_key_with_models(self):
        key = ProviderKeyCreate(
            provider="anthropic",
            api_key="sk-ant-key",
            models=["claude-3-5-sonnet-20241022"],
        )
        assert key.models == ["claude-3-5-sonnet-20241022"]


class TestModelConfigSchemas:
    def test_model_config_create(self):
        config = ModelConfigCreate(
            provider="openai",
            model_id="gpt-4o",
            model_name="GPT-4o",
        )
        assert config.provider == "openai"
        assert config.model_id == "gpt-4o"
        assert config.input_price_per_1m == 0.0

    def test_model_config_with_pricing(self):
        config = ModelConfigCreate(
            provider="openai",
            model_id="gpt-4o",
            model_name="GPT-4o",
            input_price_per_1m=2.5,
            output_price_per_1m=10.0,
        )
        assert config.input_price_per_1m == 2.5
        assert config.output_price_per_1m == 10.0
