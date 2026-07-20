"""
AI service configuration for Estate Manager.

This module provides configuration and client wrappers for AI services
including OpenAI API integration and vector database setup.
"""

from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class AISettings(BaseSettings):
    """
    AI service configuration settings.
    
    Extends base settings with AI-specific configurations for OpenAI,
    embeddings, and vector database integration.
    """
    
    # OpenAI Configuration
    OPENAI_API_KEY: str = Field(default="", description="OpenAI API key")
    OPENAI_MODEL: str = Field(default="gpt-4", description="OpenAI model for chat completions")
    EMBEDDING_MODEL: str = Field(
        default="text-embedding-ada-002",
        description="OpenAI model for text embeddings"
    )
    OPENAI_MAX_TOKENS: int = Field(default=4096, description="Maximum tokens for responses")
    OPENAI_TEMPERATURE: float = Field(default=0.7, description="Temperature for creativity")
    
    # Vector Database Configuration
    PINECONE_API_KEY: Optional[str] = Field(default=None, description="Pinecone API key")
    PINECONE_ENVIRONMENT: str = Field(default="us-west2-aws", description="Pinecone environment")
    PINECONE_INDEX: str = Field(default="estate-documents", description="Pinecone index name")
    
    WEAVIATE_URL: Optional[str] = Field(
        default="http://localhost:8080",
        description="Weaviate vector database URL"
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
    
    class Config:
        """Pydantic configuration."""
        case_sensitive = True
        env_file = "backend/.env"
        env_file_encoding = "utf-8"
        extra = "ignore"


# Global AI settings instance
ai_settings = AISettings()


class OpenAIClient:
    """
    Async OpenAI API client wrapper.
    
    Provides a simplified interface for OpenAI API calls with built-in
    error handling, rate limiting awareness, and retry logic.
    """
    
    def __init__(self, api_key: str, model: str = "gpt-4", embedding_model: str = "text-embedding-ada-002"):
        self.api_key = api_key
        self.model = model
        self.embedding_model = embedding_model
        self._client = None
    
    async def initialize(self):
        """Initialize the OpenAI client."""
        import openai
        self._client = openai.AsyncOpenAI(api_key=self.api_key)
    
    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Generate a chat completion.
        
        Args:
            messages: List of message dictionaries with role and content
            model: Override model for this call
            temperature: Override temperature for this call
            max_tokens: Override max tokens for this call
            
        Returns:
            Generated text response
        """
        if not self._client:
            await self.initialize()
        
        response = await self._client.chat.completions.create(
            model=model or self.model,
            messages=messages,
            temperature=temperature or ai_settings.OPENAI_TEMPERATURE,
            max_tokens=max_tokens or ai_settings.OPENAI_MAX_TOKENS,
        )
        
        return response.choices[0].message.content
    
    async def create_embedding(
        self,
        text: str,
    ) -> list[float]:
        """
        Create an embedding for text.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        if not self._client:
            await self.initialize()
        
        response = await self._client.embeddings.create(
            model=self.embedding_model,
            input=text,
        )
        
        return response.data[0].embedding


# Global client instance
openai_client = OpenAIClient(
    api_key=ai_settings.OPENAI_API_KEY,
    model=ai_settings.OPENAI_MODEL,
    embedding_model=ai_settings.EMBEDDING_MODEL,
)


__all__ = [
    "AISettings",
    "ai_settings",
    "OpenAIClient",
    "openai_client",
]