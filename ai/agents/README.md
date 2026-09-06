# AI Agents

## Release Notes (2026-08-23)

### Verified Repository Baseline
- The AI agent workspace is present in the monorepo as a structured service area with agent-oriented documentation and code overlays.
- The current runtime proof point for the wider repo remains the verified Next.js frontend and FastAPI backend authentication path.
- Agent module guidance reflects the current implementation state: multiple agent modules exist as scaffolds, while the repo’s runtime verification remains focused on the frontend and backend service path.

## Purpose

AI agents provide intelligent automation and assistance for:
- **Estate Assistant** - General AI assistant for estate management queries
- **Collections Agent** - Automated payment follow-up and collection management
- **Finance Agent** - Financial and procedural analysis
- **Forecast Agent** - Forecasting and trend analysis
- **Knowledge Agent** - Knowledge retrieval and institutional memory
- **Meeting Minutes Agent** - Governance and meeting record workflows
- **Risk Agent** - Risk analysis over operational and financial contexts
- **Security Agent** - Security monitoring and anomaly review
- **Compliance Agent** - Regulatory compliance checking and reporting
- **Audit Agent** - Automated auditing and review support

## Current Structure

```
ai/agents/
├── __init__.py
├── audit_agent.py
├── collections_agent.py
├── compliance_agent.py
├── data_quality_agent.py
├── estate_assistant.py
├── finance_agent.py
├── forecast_agent.py
├── knowledge_agent.py
├── meeting_minutes_agent.py
├── risk_agent.py
├── security_agent.py
├── README.md
└── __pycache__/
```

## Implementation Status

- **Scaffolded / active module stubs**: multiple specialist agents exist as repository modules and are documented here.
- **Not yet fully production-integrated**: the current repo status remains a skeleton with backend and frontend runtime verification prioritized over full end-to-end AI orchestration.

## Implementation Notes

- Agents are designed to use OpenAI GPT-based natural-language processing and LangChain orchestration patterns.
- Integration with backend services is expected via API and service-layer boundaries.
- Runtime wiring and end-to-end automation remain a future implementation step rather than a verified production deployment.