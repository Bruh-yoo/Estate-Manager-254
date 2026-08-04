# AI Agents

## Release Notes (2026-08-04)

### Verified Repository Baseline
- The AI agent workspace is present in the monorepo as a structured service area with agent-oriented documentation and code overlays
- The current runtime proof point for the wider repo remains the verified Next.js frontend and FastAPI backend authentication path
- Agent module guidance now reads as an implementation reference rather than an aspirational placeholder

## Purpose

AI agents provide intelligent automation and assistance for:
- **Estate Assistant** - General AI assistant for estate management queries
- **Collections Agent** - Automated payment follow-up and collection management
- **Maintenance Agent** - Predictive maintenance scheduling and vendor recommendations
- **Security Agent** - Anomaly detection in security logs and incident analysis
- **Compliance Agent** - Regulatory compliance checking and reporting
- **Audit Agent** - Automated financial and operational auditing

## Planned Structure

```
ai/agents/
├── estate_assistant.py      # General estate management AI
├── collections_agent.py     # Payment collection automation
├── maintenance_agent.py     # Maintenance prediction and scheduling
├── security_agent.py        # Security monitoring and analysis
├── compliance_agent.py      # Compliance checking
├── audit_agent.py           # Automated auditing
└── __init__.py
```

## Implementation Notes

- Agents will use OpenAI GPT-4 for natural language processing
- LangChain framework for agent orchestration
- Integration with backend services via API
- Configurable via environment variables