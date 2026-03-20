import httpx
import json
import time
from typing import AsyncGenerator
from app.schemas.chat import ChatCompletionRequest
from app.models.database import APIKey
from app.services.manager import ProviderKeyService, UsageService, ModelConfigService
from app.core.rate_limiter import RateLimiter
from app.core.config import PROVIDER_ENDPOINTS

TIMEOUT = 60.0


class ProxyService:
    def __init__(self, session):
        self.session = session
        self.provider_key_service = ProviderKeyService(session)
        self.usage_service = UsageService(session)
        self.model_config_service = ModelConfigService(session)
        self.rate_limiter = RateLimiter()

    def _extract_provider(self, model: str) -> tuple[str, str]:
        if model.startswith("gpt-") or model.startswith("o1") or model.startswith("o3"):
            return "openai", model
        elif model.startswith("claude-"):
            return "anthropic", model
        elif model.startswith("gemini-"):
            return "google", model
        return "openai", model

    async def _get_provider_credentials(self, user_id: str, provider: str) -> dict:
        api_key = await self.provider_key_service.get_decrypted_key(user_id, provider)
        if not api_key:
            raise ValueError(f"No API key found for provider {provider}")
        return {"api_key": api_key}

    async def _check_rate_limit(self, api_key: APIKey) -> bool:
        if not self.rate_limiter.check(api_key.id, api_key.rate_limit_rpm, api_key.rate_limit_tpm):
            return False
        return True

    async def chat_completions(self, body: ChatCompletionRequest, api_key: APIKey) -> dict:
        if not await self._check_rate_limit(api_key):
            raise httpx.HTTPStatusError(
                "Rate limit exceeded",
                request=httpx.Request("POST", "/v1/chat/completions"),
                response=httpx.Response(429),
            )

        provider, model = self._extract_provider(body.model)
        credentials = await self._get_provider_credentials(api_key.user_id, provider)

        start_time = time.time()
        error = None
        result = None

        try:
            if provider == "openai":
                result = await self._call_openai(body, credentials["api_key"])
            elif provider == "anthropic":
                result = await self._call_anthropic(body, credentials["api_key"])
            else:
                raise ValueError(f"Unsupported provider: {provider}")
        except Exception as e:
            error = e

        latency_ms = int((time.time() - start_time) * 1000)

        input_tokens = result.get("usage", {}).get("prompt_tokens", 0) if result else 0
        output_tokens = result.get("usage", {}).get("completion_tokens", 0) if result else 0

        cost = await self.model_config_service.calculate_cost(
            provider, model, input_tokens, output_tokens
        )

        await self.usage_service.record_usage(
            api_key_id=api_key.id,
            user_id=api_key.user_id,
            provider=provider,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            success=error is None,
            latency_ms=latency_ms,
            cost=cost,
        )

        if error:
            raise error

        return result

    async def _call_openai(self, body: ChatCompletionRequest, api_key: str) -> dict:
        endpoint = PROVIDER_ENDPOINTS["openai"]
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": body.model,
            "messages": [m.model_dump() for m in body.messages],
            "temperature": body.temperature,
            "max_tokens": body.max_tokens,
            "stream": body.stream,
        }
        if body.top_p:
            payload["top_p"] = body.top_p
        if body.stop:
            payload["stop"] = body.stop

        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.post(
                f"{endpoint}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            return response.json()

    async def _call_anthropic(self, body: ChatCompletionRequest, api_key: str) -> dict:
        endpoint = PROVIDER_ENDPOINTS["anthropic"]
        headers = {
            "x-api-key": api_key,
            "Content-Type": "application/json",
            "anthropic-version": "2023-06-01",
        }

        system_message = ""
        messages = []
        for msg in body.messages:
            if msg.role == "system":
                system_message = msg.content
            else:
                messages.append({"role": msg.role, "content": msg.content})

        payload = {
            "model": body.model,
            "messages": messages,
            "temperature": body.temperature,
            "max_tokens": body.max_tokens,
            "stream": body.stream,
        }
        if system_message:
            payload["system"] = system_message
        if body.top_p:
            payload["top_p"] = body.top_p
        if body.stop:
            payload["stop_sequences"] = body.stop

        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.post(
                f"{endpoint}/v1/messages",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

            return {
                "id": data.get("id", "unknown"),
                "object": "chat.completion",
                "created": int(time.time()),
                "model": body.model,
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant", "content": data.get("content", [{"text": ""}])[0].get("text", "")},
                    "finish_reason": data.get("stop_reason", "stop"),
                }],
                "usage": {
                    "prompt_tokens": data.get("usage", {}).get("input_tokens", 0),
                    "completion_tokens": data.get("usage", {}).get("output_tokens", 0),
                    "total_tokens": data.get("usage", {}).get("input_tokens", 0) + data.get("usage", {}).get("output_tokens", 0),
                },
            }

    async def stream_chat(self, body: ChatCompletionRequest, api_key: APIKey) -> AsyncGenerator[str, None]:
        if not await self._check_rate_limit(api_key):
            yield 'data: {"error": "Rate limit exceeded"}\n\n'
            return

        provider, model = self._extract_provider(body.model)
        credentials = await self._get_provider_credentials(api_key.user_id, provider)

        start_time = time.time()
        total_tokens = 0

        try:
            if provider == "openai":
                async for chunk in self._stream_openai(body, credentials["api_key"]):
                    if "usage" in chunk:
                        total_tokens = chunk["usage"].get("total_tokens", 0)
                    yield f"data: {json.dumps(chunk)}\n\n"
            elif provider == "anthropic":
                async for chunk in self._stream_anthropic(body, credentials["api_key"]):
                    if "usage" in chunk:
                        total_tokens = chunk["usage"].get("total_tokens", 0)
                    yield f"data: {json.dumps(chunk)}\n\n"
        except Exception as e:
            yield f'data: {{"error": "{str(e)}"}}\n\n'
        finally:
            latency_ms = int((time.time() - start_time) * 1000)
            await self.usage_service.record_usage(
                api_key_id=api_key.id,
                user_id=api_key.user_id,
                provider=provider,
                model=model,
                input_tokens=0,
                output_tokens=total_tokens,
                success=True,
                latency_ms=latency_ms,
            )

        yield "data: [DONE]\n\n"

    async def _stream_openai(self, body: ChatCompletionRequest, api_key: str) -> AsyncGenerator[dict, None]:
        endpoint = PROVIDER_ENDPOINTS["openai"]
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": body.model,
            "messages": [m.model_dump() for m in body.messages],
            "temperature": body.temperature,
            "max_tokens": body.max_tokens,
            "stream": True,
        }

        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            async with client.stream("POST", f"{endpoint}/chat/completions", headers=headers, json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data != "[DONE]":
                            yield json.loads(data)

    async def _stream_anthropic(self, body: ChatCompletionRequest, api_key: str) -> AsyncGenerator[dict, None]:
        endpoint = PROVIDER_ENDPOINTS["anthropic"]
        headers = {
            "x-api-key": api_key,
            "Content-Type": "application/json",
            "anthropic-version": "2023-06-01",
        }

        system_message = ""
        messages = []
        for msg in body.messages:
            if msg.role == "system":
                system_message = msg.content
            else:
                messages.append({"role": msg.role, "content": msg.content})

        payload = {
            "model": body.model,
            "messages": messages,
            "temperature": body.temperature,
            "max_tokens": body.max_tokens,
            "stream": True,
        }
        if system_message:
            payload["system"] = system_message

        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            async with client.stream("POST", f"{endpoint}/v1/messages", headers=headers, json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data != "[DONE]":
                            event = json.loads(data)
                            if event.get("type") == "content_block_delta":
                                yield {
                                    "id": "anthropic-stream",
                                    "object": "chat.completion.chunk",
                                    "created": int(time.time()),
                                    "model": body.model,
                                    "choices": [{
                                        "index": 0,
                                        "delta": {"content": event.get("delta", {}).get("text", "")},
                                        "finish_reason": None,
                                    }],
                                }

    async def list_models(self, api_key: APIKey) -> dict:
        models = await self.model_config_service.list_models()
        return {
            "object": "list",
            "data": [
                {
                    "id": f"{m.provider}/{m.model_id}",
                    "object": "model",
                    "created": int(m.created_at.timestamp()),
                    "owned_by": m.provider,
                    "permission": [],
                    "root": m.model_id,
                }
                for m in models
            ],
        }
