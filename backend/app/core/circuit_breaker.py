"""
Circuit breaker for external service calls.

This module provides a pybreaker-based circuit breaker wrapper
for protecting against external service failures. The circuit breaker
pattern prevents cascading failures when external services are down.

How it works:
1. When failures are below threshold, the circuit is CLOSED (normal operation)
2. When failures exceed threshold, the circuit OPENS (failures)
3. While open, calls fail immediately without hitting the external service
4. After reset_timeout, the circuit goes HALF-OPEN to test the service
5. If the test succeeds, the circuit closes; if it fails, it opens again

This protects the application from:
- External API downtime
- Network timeouts
- Rate limiting from external services
- Cascading failures under load
"""

from functools import wraps
from typing import Any, Callable, TypeVar

import pybreaker

from app.core.config import settings


# =========================================================================
# Circuit Breaker Configuration
# =========================================================================

# Create circuit breaker instance with configured thresholds
# - fail_max: Number of failures before opening the circuit (5)
# - reset_timeout: Time in seconds before trying again (60)
# - exclude: Exception types that don't count as failures (4xx errors)
circuit_breaker = pybreaker.CircuitBreaker(
    fail_max=5,
    reset_timeout=60,
    exclude=[httpx.HTTPStatusError],  # Don't count 4xx errors as failures
)

# Type variable for generic function types
F = TypeVar("F", bound=Callable[..., Any])


# =========================================================================
# Decorator for Circuit Breaker
# =========================================================================

def circuit_breaker_decorator(func: F) -> F:
    """
    Decorator to wrap functions with circuit breaker protection.
    
    Use this decorator on any function that makes external API calls
    to protect against service failures.
    
    Usage:
        @circuit_breaker_decorator
        async def call_external_api():
            response = await httpx.get("https://api.example.com")
            return response.json()
    
    When the circuit is open, the function will raise a
    CircuitBreakerError instead of making the external call.
    
    Args:
        func: The async function to wrap
        
    Returns:
        The wrapped function with circuit breaker protection
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        return await circuit_breaker.call(func, *args, **kwargs)
    
    return wrapper  # type: ignore


# =========================================================================
# Mixin Class for Services
# =========================================================================

class CircuitBreakerMixin:
    """
    Mixin class to add circuit breaker to service classes.
    
    Use this mixin in service classes that make external API calls.
    It provides a convenient way to wrap methods with circuit breaker.
    
    Usage:
        class PaymentService(CircuitBreakerMixin):
            @circuit_breaker_call
            async def process_mpesa_payment(self, ...):
                ...
    """
    
    def circuit_breaker_call(self, func: Callable) -> Callable:
        """
        Wrap a method with circuit breaker.
        
        This method is used as a decorator on service methods
        that make external API calls.
        
        Args:
            func: The method to wrap
            
        Returns:
            The wrapped method with circuit breaker protection
        """
        @wraps(func)
        async def wrapper(*args, **kwargs):
            return await circuit_breaker.call(func, *args, **kwargs)
        return wrapper


# Import httpx for the exclude list
# This is imported at the end to avoid circular imports
import httpx  # noqa: E402