"""
AI service configuration for Estate Manager.

This module provides configuration and client wrappers for AI services,
including provider-agnostic integration and vector database setup.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AISettings(BaseSettings):
    """AI service configuration settings."""

    # OpenAI-compatible configuration
    OPENAI_API_KEY: str = Field(default="", description="OpenAI API key")
    OPENAI_MODEL: str = Field(default="gpt-4", description="OpenAI model for chat completions")
    EMBEDDING_MODEL: str = Field(
        default="text-embedding-ada-002",
        description="OpenAI model for text embeddings",
    )
    OPENAI_MAX_TOKENS: int = Field(default=4096, description="Maximum tokens for responses")
    OPENAI_TEMPERATURE: float = Field(default=0.7, description="Temperature for creativity")

    # Provider abstraction settings
    DEFAULT_AI_PROVIDER: str = Field(default="openai", description="Default AI provider")
    AI_PROVIDER_FALLBACK: str = Field(default="", description="Fallback provider name")
    AI_PROVIDER_TIMEOUT: int = Field(default=30, description="AI provider timeout in seconds")
    AI_PROVIDER_RETRIES: int = Field(default=3, description="Maximum provider retries")

    # Vector Database Configuration
    VECTOR_STORE_PROVIDER: str = Field(default="weaviate", description="Vector store provider (weaviate or chroma)")
    VECTOR_STORE_URL: str = Field(default="http://localhost:8080", description="Vector store URL")
    VECTOR_STORE_API_KEY: Optional[str] = Field(default=None, description="Vector store API key")
    
    PINECONE_API_KEY: Optional[str] = Field(default=None, description="Pinecone API key")
    PINECONE_ENVIRONMENT: str = Field(default="us-west2-aws", description="Pinecone environment")
    PINECONE_INDEX: str = Field(default="estate-documents", description="Pinecone index name")

    WEAVIATE_URL: Optional[str] = Field(
        default="http://localhost:8080",
        description="Weaviate vector database URL",
    )
    WEAVIATE_API_KEY: Optional[str] = Field(default=None, description="Weaviate API key")

    # AI Agent Configuration
    AI_AGENT_TIMEOUT: int = Field(default=30, description="Timeout for AI agent calls in seconds")
    AI_MAX_RETRIES: int = Field(default=3, description="Maximum retries for AI calls")
    AI_BATCH_SIZE: int = Field(default=100, description="Batch size for document processing")

    # Rate Limiting
    OPENAI_RPM_LIMIT: int = Field(default=3000, description="OpenAI requests per minute limit")
    OPENAI_TPM_LIMIT: int = Field(default=90000, description="OpenAI tokens per minute limit")

    # Cache Configuration
    AI_CACHE_TTL: int = Field(default=3600, description="AI response cache TTL in seconds")

    model_config = SettingsConfigDict(
        case_sensitive=True,
        env_file="backend/.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


# Global AI settings instance
ai_settings = AISettings()


@dataclass
class AIProviderConfig:
    """Configuration for a single AI provider."""

    name: str
    provider_type: str
    enabled: bool = True
    model: str = "gpt-4"
    api_key: str = ""
    endpoint: str = ""
    headers: dict[str, str] = field(default_factory=dict)
    temperature: float = 0.7
    max_tokens: int = 4096
    timeout: int = 30
    retries: int = 3
    fallback_provider: Optional[str] = None
    embedding_model: str = "text-embedding-ada-002"
    stream: bool = False
    reasoning_mode: Optional[str] = None
    vision_capability: bool = False
    tool_calling: bool = False
    speech_model: Optional[str] = None


class BaseAIProvider(ABC):
    """Common interface all AI providers must implement."""

    name: str
    provider_type: str

    @abstractmethod
    async def chat_completion(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        """Generate a chat completion."""

    @abstractmethod
    async def create_embedding(self, text: str, **kwargs: Any) -> list[float]:
        """Create an embedding for text."""

    async def health_check(self) -> bool:
        """Check provider availability."""
        return True


class OpenAIProvider(BaseAIProvider):
    """Adapter for OpenAI-compatible providers."""

    def __init__(self, config: AIProviderConfig):
        self.name = config.name
        self.provider_type = config.provider_type
        self.config = config
        self._client: Any = None

    async def initialize(self) -> None:
        try:
            import openai
        except ImportError as exc:  # pragma: no cover - dependency guard
            raise RuntimeError(
                "openai package is required for OpenAI-compatible providers"
            ) from exc

        self._client = openai.AsyncOpenAI(
            api_key=self.config.api_key, base_url=self.config.endpoint or None
        )

    async def chat_completion(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        if not self._client:
            await self.initialize()

        response = await self._client.chat.completions.create(
            model=kwargs.get("model") or self.config.model,
            messages=messages,
            temperature=kwargs.get("temperature") or self.config.temperature,
            max_tokens=kwargs.get("max_tokens") or self.config.max_tokens,
        )
        content = response.choices[0].message.content
        return content if content is not None else ""

    async def create_embedding(self, text: str, **kwargs: Any) -> list[float]:
        if not self._client:
            await self.initialize()

        response = await self._client.embeddings.create(
            model=kwargs.get("embedding_model") or self.config.embedding_model,
            input=text,
        )
        embedding = response.data[0].embedding
        return embedding if isinstance(embedding, list) else []


class AIGateway:
    """Routing layer that chooses providers and supports failover."""

    def __init__(self) -> None:
        self._providers: dict[str, AIProviderConfig] = {}
        self._adapters: dict[str, BaseAIProvider] = {}
        self._default_provider: Optional[str] = None

    def register_provider(self, config: AIProviderConfig) -> None:
        self._providers[config.name] = config
        if not self._default_provider and config.enabled:
            self._default_provider = config.name

    def set_default_provider(self, provider_name: str) -> None:
        if provider_name not in self._providers:
            raise KeyError(f"Provider '{provider_name}' is not registered")
        self._default_provider = provider_name

    def get_provider_config(self, provider_name: str) -> Optional[AIProviderConfig]:
        return self._providers.get(provider_name)

    async def complete(
        self,
        messages: list[dict[str, str]],
        provider_name: Optional[str] = None,
        fallback_provider: Optional[str] = None,
        **kwargs: Any,
    ) -> str:
        providers_to_try = []
        if provider_name:
            providers_to_try.append(provider_name)
        elif self._default_provider:
            providers_to_try.append(self._default_provider)

        if fallback_provider:
            providers_to_try.append(fallback_provider)

        if not providers_to_try:
            raise RuntimeError("No AI providers have been configured")

        last_error: Optional[Exception] = None
        for candidate in providers_to_try:
            adapter = self._adapters.get(candidate)
            if adapter is None:
                config = self._providers.get(candidate)
                if config and config.provider_type == "openai":
                    adapter = OpenAIProvider(config)
                    self._adapters[candidate] = adapter

            if adapter is None:
                continue

            try:
                return await adapter.chat_completion(messages, **kwargs)
            except Exception as exc:  # pragma: no cover - fallback path
                last_error = exc

        if last_error is not None:
            raise RuntimeError(f"AI gateway failed over: {last_error}") from last_error
        raise RuntimeError("AI gateway failed to find a usable provider")


class OpenAIClient:
    """Backward-compatible OpenAI client wrapper backed by the provider gateway."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4",
        embedding_model: str = "text-embedding-ada-002",
        gateway: Optional[AIGateway] = None,
    ):
        self.api_key = api_key
        self.model = model
        self.embedding_model = embedding_model
        self.gateway = gateway or ai_gateway
        self.provider_name = ai_settings.DEFAULT_AI_PROVIDER or "openai"

    async def initialize(self) -> None:
        config = AIProviderConfig(
            name=self.provider_name,
            provider_type="openai",
            enabled=True,
            model=self.model,
            api_key=self.api_key,
            embedding_model=self.embedding_model,
            temperature=ai_settings.OPENAI_TEMPERATURE,
            max_tokens=ai_settings.OPENAI_MAX_TOKENS,
            timeout=ai_settings.AI_PROVIDER_TIMEOUT,
            retries=ai_settings.AI_PROVIDER_RETRIES,
            fallback_provider=ai_settings.AI_PROVIDER_FALLBACK or None,
        )
        self.gateway.register_provider(config)
        self.gateway.set_default_provider(self.provider_name)
        self.gateway._adapters[self.provider_name] = OpenAIProvider(config)

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        if self.provider_name not in self.gateway._adapters:
            await self.initialize()

        return await self.gateway.complete(
            messages,
            provider_name=self.provider_name,
            fallback_provider=ai_settings.AI_PROVIDER_FALLBACK or None,
            model=model or self.model,
            temperature=temperature or ai_settings.OPENAI_TEMPERATURE,
            max_tokens=max_tokens or ai_settings.OPENAI_MAX_TOKENS,
        )

    async def create_embedding(self, text: str) -> list[float]:
        if self.provider_name not in self.gateway._adapters:
            await self.initialize()

        adapter = self.gateway._adapters[self.provider_name]
        return await adapter.create_embedding(text, embedding_model=self.embedding_model)


# Global gateway and client instances
ai_gateway = AIGateway()
openai_client = OpenAIClient(
    api_key=ai_settings.OPENAI_API_KEY,
    model=ai_settings.OPENAI_MODEL,
    embedding_model=ai_settings.EMBEDDING_MODEL,
    gateway=ai_gateway,
)


__all__ = [
    "AISettings",
    "ai_settings",
    "AIProviderConfig",
    "BaseAIProvider",
    "OpenAIProvider",
    "AIGateway",
    "OpenAIClient",
    "ai_gateway",
    "openai_client",
]
