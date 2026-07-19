---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
related_standards:
  - "docs/standards/SECURITY_STANDARDS.md"
  - "docs/standards/TESTING_STANDARDS.md"
  - "docs/standards/DOCUMENTATION_STANDARDS.md"
---

# Coding Standards

## Overview

This document defines the coding standards and conventions for the Estate Manager project. All code contributions must adhere to these standards to ensure consistency, maintainability, and quality across the codebase.

## Python Standards (Backend)

### Style Guide

- **Formatter**: Black (line length: 100 characters)
- **Import Sorter**: isort (profile: black)
- **Linter**: flake8 with max-line-length = 100
- **Type Checker**: mypy with strict mode enabled

### Code Organization

```python
# File header with module docstring
"""
Module: user_service.py
Description: Service layer for user management operations.
Author: Estate Manager Team
"""

# Imports - grouped and sorted
import logging
from typing import Optional, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

# Constants
DEFAULT_PAGE_SIZE = 100

# Class definition
class UserService:
    """
    Service for user business logic.
    
    This service provides methods for user management operations.
    It uses the database session directly for queries.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_id(self, user_id: int) -> Optional[User]:
        """
        Get a user by ID.
        
        Args:
            user_id: The unique identifier for the user.
            
        Returns:
            User object if found, None otherwise.
        """
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()
```

### Type Hints

- All function parameters and return values must have type hints
- Use `Optional[T]` for nullable values
- Use `List[T]`, `Dict[K, V]` for collections
- Use `Any` sparingly and with justification

### Docstrings

- Use Google-style docstrings
- Include Args, Returns, and Raises sections
- Document all public methods and classes
- Use triple double quotes (`"""`)

### Testing

- All code must have corresponding unit tests
- Use pytest with pytest-asyncio for async tests
- Maintain minimum 95% code coverage
- See TESTING_STANDARDS.md for detailed testing requirements

## TypeScript Standards (Frontend/Mobile)

### Style Guide

- **Formatter**: Prettier (2-space indentation)
- **Linter**: ESLint with TypeScript plugin
- **Strict Mode**: Enabled in tsconfig.json
- **Component Style**: Functional components with hooks

### Code Organization

```typescript
// File header with module description
/**
 * User service for API interactions.
 * @module services/user
 */

import { useQuery, useMutation } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';

// Types
interface User {
  id: number;
  email: string;
  firstName: string;
  lastName: string;
}

// API functions
export const fetchUsers = async (): Promise<User[]> => {
  const response = await apiClient.get('/api/v1/users');
  return response.data;
};

// React Query hooks
export const useUsers = () => {
  return useQuery({
    queryKey: ['users'],
    queryFn: fetchUsers,
  });
};
```

### Component Structure

```typescript
// Functional component with hooks
interface UserCardProps {
  user: User;
  onEdit: (user: User) => void;
}

export const UserCard: React.FC<UserCardProps> = ({ user, onEdit }) => {
  const [isLoading, setIsLoading] = useState(false);
  
  return (
    <div className="p-4 rounded-lg border">
      <h3>{user.firstName} {user.lastName}</h3>
      <p>{user.email}</p>
      <button onClick={() => onEdit(user)}>Edit</button>
    </div>
  );
};
```

## General Principles

### Clean Code

1. **Meaningful Names**: Use descriptive names for variables, functions, and classes
2. **Single Responsibility**: Each function should do one thing well
3. **DRY**: Don't Repeat Yourself - extract common logic
4. **KISS**: Keep It Simple, Stupid - prefer simple solutions
5. **YAGNI**: You Aren't Gonna Need It - don't over-engineer

### Error Handling

- Use explicit error handling with try/except (Python) or try/catch (TypeScript)
- Log errors with appropriate context
- Return meaningful error messages to users
- Never expose sensitive information in error messages

### Performance

- Use async/await for I/O operations
- Implement proper database indexing
- Use caching for frequently accessed data
- Avoid N+1 query problems

## Related Documents

- [Security Standards](SECURITY_STANDARDS.md)
- [Testing Standards](TESTING_STANDARDS.md)
- [Documentation Standards](DOCUMENTATION_STANDARDS.md)
- [API Standards](API_STANDARDS.md)