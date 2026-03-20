import pytest
from app.services.proxy import ProxyService
from app.core.config import PROVIDER_MODEL_MAPPING, PROVIDER_ENDPOINTS


class TestProxyServiceProviderExtraction:
    def test_extract_openai_gpt_models(self):
        service = ProxyService(None)
        provider, model = service._extract_provider("gpt-4o")
        assert provider == "openai"
        assert model == "gpt-4o"

    def test_extract_openai_o1_models(self):
        service = ProxyService(None)
        provider, model = service._extract_provider("o1-preview")
        assert provider == "openai"
        assert model == "o1-preview"

    def test_extract_anthropic_models(self):
        service = ProxyService(None)
        provider, model = service._extract_provider("claude-3-5-sonnet-20241022")
        assert provider == "anthropic"
        assert model == "claude-3-5-sonnet-20241022"

    def test_extract_google_models(self):
        service = ProxyService(None)
        provider, model = service._extract_provider("gemini-1.5-pro")
        assert provider == "google"
        assert model == "gemini-1.5-pro"

    def test_extract_default_to_openai(self):
        service = ProxyService(None)
        provider, model = service._extract_provider("unknown-model")
        assert provider == "openai"


class TestProviderConfig:
    def test_provider_endpoints_exist(self):
        assert "openai" in PROVIDER_ENDPOINTS
        assert "anthropic" in PROVIDER_ENDPOINTS
        assert "google" in PROVIDER_ENDPOINTS

    def test_provider_endpoints_are_urls(self):
        assert PROVIDER_ENDPOINTS["openai"].startswith("https://")
        assert PROVIDER_ENDPOINTS["anthropic"].startswith("https://")

    def test_provider_model_mapping(self):
        assert "openai" in PROVIDER_MODEL_MAPPING
        assert "anthropic" in PROVIDER_MODEL_MAPPING
        assert "google" in PROVIDER_MODEL_MAPPING
        assert "gpt-4o" in PROVIDER_MODEL_MAPPING["openai"]
        assert "claude-3-5-sonnet-20241022" in PROVIDER_MODEL_MAPPING["anthropic"]
