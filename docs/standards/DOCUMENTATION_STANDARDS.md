---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
related_standards:
  - "docs/standards/CODING_STANDARDS.md"
  - "docs/standards/API_STANDARDS.md"
---

# Documentation Standards

## Overview

This document defines the documentation standards for the Estate Manager project. All code, APIs, and processes must be properly documented.

## Documentation Types

### Code Documentation

#### Python Docstrings

Use Google-style docstrings for all Python code:

```python
def calculate_penalty(amount: Decimal, days_overdue: int) -> Decimal:
    """
    Calculate penalty for overdue payment.
    
    Args:
        amount: The overdue payment amount in KES.
        days_overdue: Number of days the payment is overdue.
        
    Returns:
        The calculated penalty amount.
        
    Raises:
        ValueError: If amount is negative or days_overdue is negative.
        
    Example:
        >>> calculate_penalty(Decimal('1000'), 10)
        Decimal('100.00')
    """
    if amount < 0:
        raise ValueError("Amount cannot be negative")
    if days_overdue < 0:
        raise ValueError("Days overdue cannot be negative")
    
    return amount * Decimal("0.001") * days_overdue
```

#### TypeScript Documentation

Use JSDoc for TypeScript code:

```typescript
/**
 * Calculate penalty for overdue payment.
 * 
 * @param amount - The overdue payment amount in KES
 * @param daysOverdue - Number of days the payment is overdue
 * @returns The calculated penalty amount
 * 
 * @example
 * calculatePenalty(1000, 10) // Returns 100
 */
function calculatePenalty(amount: number, daysOverdue: number): number {
  return amount * 0.001 * daysOverdue;
}
```

### API Documentation

#### OpenAPI Specification

All API endpoints are documented using OpenAPI 3.0:

```yaml
paths:
  /api/v1/members:
    get:
      summary: Get all members
      description: Retrieve a paginated list of members
      operationId: getMembers
      tags:
        - members
      security:
        - bearerAuth: []
      parameters:
        - name: page
          in: query
          description: Page number
          schema:
            type: integer
            default: 1
      responses:
        '200':
          description: Members retrieved successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/MemberList'
```

#### Swagger UI

- Available at `/docs` endpoint
- Interactive API testing
- Auto-generated from OpenAPI spec

### Architecture Documentation

#### C4 Model

- **Context**: System boundaries and external integrations
- **Container**: Application containers and data stores
- **Component**: Module-level architecture
- **Code**: Class-level diagrams

#### ADR Format

Use MADR (Markdown Architectural Decision Records):

```markdown
# {number}. {title}

Date: {date}

## Status

{Proposed|Accepted|Rejected|Deprecated|Superseded}

## Context

{Description of the problem}

## Decision

{Chosen solution}

## Consequences

{Positive and negative impacts}

## Alternatives Considered

{Other options evaluated}
```

## Documentation Structure

### Repository Structure

```
docs/
├── architecture/
│   ├── PHASE_1_ARCHITECTURE.md
│   ├── PHASE_2_DATABASE.md
│   ├── PHASE_4_BACKEND.md
│   └── adr/
│       ├── 0000-template.md
│       ├── 0001-tech-stack.md
│       └── ...
├── standards/
│   ├── CODING_STANDARDS.md
│   ├── API_STANDARDS.md
│   └── ...
├── requirements/
│   └── PHASE_0_FOUNDATION.md
├── api.md
├── architecture.md
└── deployment.md
```

### Metadata Header

All documentation files include a YAML metadata header:

```yaml
---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Author Name"
    change: "Description of change"
author: "Document Author"
approval_status: "Approved|Pending|Draft"
related_documents:
  - "path/to/related/doc.md"
---
```

## Writing Guidelines

### Language

- Use clear, concise language
- Active voice preferred
- Define technical terms
- Include examples where helpful

### Formatting

- Use Markdown for all documentation
- Use ATX-style headers (#)
- Use fenced code blocks with language
- Use tables for structured data

### Links

- Use relative links for internal documents
- Use absolute links for external references
- Verify all links are valid

## Documentation Review

### Review Process

1. Author creates documentation
2. Technical lead reviews for accuracy
3. Product owner reviews for completeness
4. Documentation merged with approval

### Update Requirements

- Update documentation with code changes
- Link PRs to documentation changes
- Review documentation in code review

## Related Documents

- [Coding Standards](CODING_STANDARDS.md)
- [API Standards](API_STANDARDS.md)
- [Architecture Documentation](docs/architecture/)