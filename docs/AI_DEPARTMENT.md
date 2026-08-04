# AI Department

## Release Notes (2026-08-04)

### Verified Repository Baseline
- **AI service modules**: present in the active monorepo layout and integrated alongside the FastAPI service layer
- **Runtime proof point**: the backend and frontend service path were verified independently, giving the AI department documentation a current, live runtime anchor
- **Current focus**: orchestration and agent package structure remain the stable reference surface for the Department docs

## Overview

The AI Department is a comprehensive AI system for Estate Manager, with EstateGPT as the central assistant.

## AI Department Structure

```
AI Department
    ↓
AI CEO
    ↓
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Data Quality Agent                                         │
│                                                             │
└─────────────────────────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Collections Agent                                          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Finance Agent                                              │
│                                                             │
└─────────────────────────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Audit Agent                                                │
│                                                             │
└─────────────────────────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Security Agent                                             │
│                                                             │
└─────────────────────────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Maintenance Agent                                          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Estate Assistant (EstateGPT)                               │
│                                                             │
└─────────────────────────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Email Agent                                                │
│  WhatsApp Agent                                             │
│  Analytics Agent                                            │
│  Forecast Agent                                             │
│  Knowledge Agent                                            │
│  Document AI                                                │
│  Meeting Minutes AI                                         │
│  Chat Assistant                                             │
│  Compliance AI                                              │
│  Risk AI                                                    │
│  Predictive Maintenance AI                                  │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## AI Agents

### Data Quality Agent
- Validates member data
- Checks financial data
- Ensures data consistency
- Detects anomalies
- Generates quality reports

### Collections Agent
- Predicts payment likelihood
- Optimizes collection strategies
- Automates reminders
- Suggests payment plans
- Tracks recovery rates

### Finance Agent
- Cashflow prediction
- Budget analysis
- Financial forecasting
- Risk assessment
- Report generation

### Audit Agent
- Automated audits
- Compliance checking
- Risk assessment
- Anomaly detection
- Audit reports

### Security Agent
- Threat detection
- Incident prediction
- Behavior analysis
- Access monitoring
- Security reports

### Maintenance Agent
- Predictive maintenance
- Work order optimization
- Cost forecasting
- Vendor selection
- Asset management

### Estate Assistant (EstateGPT)
- Natural language interface
- Multi-module access
- Real-time responses
- Action execution
- Context awareness

## Capabilities

### Natural Language Queries
- "Show outstanding balances"
- "Generate AGM report"
- "Import this workbook"
- "Show CCTV incident yesterday"
- "Generate collection forecast"
- "Create board agenda"
- "Compare April vs May"
- "Show all defaulters"
- "Create reminders"
- "Generate audit"

### Document Processing
- PDF analysis
- Excel parsing
- Word processing
- Data extraction
- Summary generation

### Analytics
- Financial analysis
- Security insights
- Maintenance predictions
- Member behavior
- Trend detection

## Integration

### Backend Integration
- Real-time data access
- API endpoints
- Event triggers
- Action execution
- Audit logging

### Frontend Integration
- Chat interface
- Voice input
- File upload
- Rich responses
- Multi-platform

## Technology

- OpenAI API
- LangChain
- Vector Database
- Python ML
- FastAPI