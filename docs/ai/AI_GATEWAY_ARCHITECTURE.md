# AI Gateway Architecture

## Overview

The AI layer now uses a provider-agnostic gateway that routes requests through a common interface and supports failover.

## Layers

- AI Gateway
- Provider Interface
- Provider Adapters
- Model Registry
- Agent Runtime
- Estate AI Agents

## Supported provider families

- OpenAI-compatible endpoints
- Azure OpenAI
- Anthropic Claude
- Google Gemini
- OpenRouter
- Ollama
- LM Studio
- Mistral
- Groq
- Together AI
- Cohere
- AWS Bedrock
- Custom enterprise API

## Configuration

Provider configuration is captured in `AIProviderConfig` and routed through `AIGateway`.
