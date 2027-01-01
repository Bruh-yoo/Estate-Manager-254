import pytest

from app.core.ai_config import AIGateway, AIProviderConfig


class FailingProvider:
    name = "primary"
    provider_type = "openai"

    async def chat_completion(self, messages, **kwargs):
        raise RuntimeError("provider unavailable")


class SuccessfulProvider:
    name = "secondary"
    provider_type = "openai"

    async def chat_completion(self, messages, **kwargs):
        return "fallback response"


@pytest.mark.asyncio
async def test_gateway_falls_back_to_secondary_provider():
    gateway = AIGateway()
    gateway.register_provider(
        AIProviderConfig(name="primary", provider_type="openai", enabled=True)
    )
    gateway.register_provider(
        AIProviderConfig(name="secondary", provider_type="openai", enabled=True)
    )

    gateway._adapters["primary"] = FailingProvider()
    gateway._adapters["secondary"] = SuccessfulProvider()

    response = await gateway.complete(
        messages=[{"role": "user", "content": "hello"}],
        provider_name="primary",
        fallback_provider="secondary",
    )

    assert response == "fallback response"


def test_gateway_registers_provider_configs():
    gateway = AIGateway()
    gateway.register_provider(AIProviderConfig(name="openai", provider_type="openai", enabled=True))

    assert gateway.get_provider_config("openai").name == "openai"
