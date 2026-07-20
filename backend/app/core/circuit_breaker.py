"""
Circuit breaker implementation for fault tolerance.

This module provides circuit breaker patterns for external service calls
to prevent cascade failures and improve system resilience.
"""

import asyncio
from enum import Enum
from typing import Any, Callable

import pybreaker


class CircuitState(str, Enum):
    """Circuit breaker state enumeration."""
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


# Default circuit breaker for external services
circuit_breaker = pybreaker.CircuitBreaker(
    fail_max=5,
    reset_timeout=60,
    exclude=[ValueError, TypeError],
)


class CircuitBreakerService:
    """
    Service layer for circuit breaker management.
    
    This class provides a higher-level interface for managing circuit breakers
    for different external services with custom configurations.
    """
    
    def __init__(self):
        self._breakers: dict[str, pybreaker.CircuitBreaker] = {}
    
    def get_breaker(
        self,
        name: str,
        fail_max: int = 5,
        reset_timeout: float = 60,
    ) -> pybreaker.CircuitBreaker:
        """
        Get or create a circuit breaker for a specific service.
        
        Args:
            name: Unique identifier for the circuit breaker
            fail_max: Maximum number of failures before opening circuit
            reset_timeout: Seconds to wait before attempting to close circuit
            
        Returns:
            CircuitBreaker instance for the service
        """
        if name not in self._breakers:
            self._breakers[name] = pybreaker.CircuitBreaker(
                fail_max=fail_max,
                reset_timeout=reset_timeout,
            )
        return self._breakers[name]
    
    def get_state(self, name: str) -> str:
        """
        Get the current state of a circuit breaker.
        
        Args:
            name: Circuit breaker identifier
            
        Returns:
            Current state as string
        """
        breaker = self._breakers.get(name, circuit_breaker)
        state = breaker.current_state
        if state == "closed":
            return CircuitState.CLOSED.value
        elif state == "open":
            return CircuitState.OPEN.value
        else:
            return CircuitState.HALF_OPEN.value


# Global circuit breaker service instance
circuit_service = CircuitBreakerService()


def with_circuit_breaker(
    breaker_name: str,
    fail_max: int = 5,
    reset_timeout: float = 60,
):
    """
    Decorator for wrapping functions with circuit breaker protection.
    
    Args:
        breaker_name: Name for the circuit breaker
        fail_max: Max failures before opening
        reset_timeout: Timeout in seconds before half-open
        
    Returns:
        Decorated function with circuit breaker protection
    """
    def decorator(func: Callable) -> Callable:
        breaker = circuit_service.get_breaker(breaker_name, fail_max, reset_timeout)
        
        async def async_wrapper(*args, **kwargs) -> Any:
            return await breaker.call(func, *args, **kwargs)
        
        def sync_wrapper(*args, **kwargs) -> Any:
            return breaker.call(func, *args, **kwargs)
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    
    return decorator


__all__ = [
    "CircuitState",
    "circuit_breaker",
    "circuit_service",
    "with_circuit_breaker",
]