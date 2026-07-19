---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
related_documents:
  - "docs/governance/PROJECT_CHARTER.md"
---

# Stakeholder Matrix

## Overview

This document identifies and categorizes stakeholders for the Estate Manager project.

## Stakeholder Categories

### Primary Stakeholders

| Name | Role | Interest | Influence | Communication |
|------|------|----------|-----------|---------------|
| Estate Members | End Users | High | High | Portal, Email, SMS |
| Estate Administrators | System Users | High | High | Portal, Email, Support |
| Board Members | Governance | High | Medium | Portal, Email, Reports |
| Security Officers | Operations | High | Medium | Portal, SMS, Alerts |

### Secondary Stakeholders

| Name | Role | Interest | Influence | Communication |
|------|------|----------|-----------|---------------|
| Product Owner | Management | High | High | Meetings, Email |
| Development Team | Implementation | High | High | Standups, Code Review |
| QA Team | Quality | High | Medium | Bug Reports, Testing |
| DevOps Team | Infrastructure | High | High | Monitoring, Alerts |

### External Stakeholders

| Name | Role | Interest | Influence | Communication |
|------|------|----------|-----------|---------------|
| Safaricom (M-PESA) | Payment Provider | Medium | High | API, Support |
| QuickBooks | Integration Partner | Medium | Medium | API, Documentation |
| Twilio | SMS Provider | Low | Medium | API, Alerts |
| OpenAI | AI Provider | Medium | Medium | API, Monitoring |
| Regulators (ODPC) | Compliance | Low | High | Reports, Audits |

## RACI Matrix

| Activity | Members | Admin | Board | Security | Product | Dev | QA | DevOps |
|----------|---------|-------|-------|----------|---------|-----|-----|--------|
| Requirements | C | C | C | C | A | C | C | C |
| Design | I | I | I | I | A | R | C | C |
| Development | I | I | I | I | A | R | C | C |
| Testing | I | I | I | I | A | C | R | C |
| Deployment | I | I | I | I | A | C | C | R |
| Operations | R | R | I | R | A | C | C | R |
| Security | I | I | I | I | A | R | C | R |

Legend: R = Responsible, A = Accountable, C = Consulted, I = Informed

## Communication Plan

### Regular Updates

| Stakeholder | Frequency | Channel | Content |
|-------------|-----------|---------|---------|
| All Users | Weekly | Portal | System status, new features |
| Administrators | Daily | Email | Reports, alerts, updates |
| Board | Weekly | Email | Financial reports, metrics |
| Security | Real-time | SMS/Portal | Incident alerts, updates |
| Development Team | Daily | Standup | Progress, blockers |
| Product Owner | Weekly | Meeting | Roadmap, priorities |

### Escalation Path

1. **Level 1**: System notifications (in-app, email)
2. **Level 2**: Support ticket (support@estatemanager.co.ke)
3. **Level 3**: Team lead escalation
4. **Level 4**: Product owner escalation
5. **Level 5**: Executive escalation

## Stakeholder Engagement

### Feedback Collection

- Monthly user surveys
- Quarterly stakeholder interviews
- Continuous support tickets
- Feature request system

### Training and Support

- User documentation portal
- Video tutorials
- In-app help system
- Support team availability

## Related Documents

- [Project Charter](PROJECT_CHARTER.md)
- [Risk Register](RISK_REGISTER.md)