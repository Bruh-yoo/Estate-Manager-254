"""
Application logging configuration.

This module sets up structured logging for the Estate Manager application using
structlog. Structured logging provides:
- Consistent log format across all modules
- JSON output for log aggregation (production)
- Human-readable output for development
- Context binding for request tracing
- Automatic timestamp and log level inclusion

The logging configuration is applied at application startup and affects
all log output throughout the application.
"""

import sys

import structlog


def setup_logging():
    """
    Configure structured logging for the application.
    
    This function sets up structlog with:
    - Standard processors for log level, timestamp, and context
    - JSON renderer for production (non-TTY)
    - Console renderer for development (TTY)
    - Unicode support for international characters
    
    The configuration includes:
    - filter_by_level: Filter logs by level
    - add_logger_name: Add the logger name to the output
    - add_log_level: Add the log level to the output
    - PositionalArgumentsFormatter: Format positional args nicely
    - TimeStamper: Add ISO format timestamp
    - StackInfoRenderer: Add stack info for debugging
    - format_exc_info: Format exception info
    - UnicodeDecoder: Handle unicode characters
    - JSONRenderer/ConsoleRenderer: Output format based on environment
    
    Call this function once at application startup before any logging occurs.
    """
    structlog.configure(
        processors=[
            # Filter logs by level
            structlog.stdlib.filter_by_level,
            
            # Add logger name to output
            structlog.stdlib.add_logger_name,
            
            # Add log level to output
            structlog.stdlib.add_log_level,
            
            # Format positional arguments nicely
            structlog.stdlib.PositionalArgumentsFormatter(),
            
            # Add ISO format timestamp
            structlog.processors.TimeStamper(fmt="iso"),
            
            # Add stack info for debugging
            structlog.processors.StackInfoRenderer(),
            
            # Format exception info
            structlog.processors.format_exc_info,
            
            # Handle unicode characters
            structlog.processors.UnicodeDecoder(),
            
            # Use JSON renderer in production, console in development
            # This is determined by whether stdout is a TTY
            structlog.processors.JSONRenderer() if not sys.stdout.isatty() 
            else structlog.dev.ConsoleRenderer(),
        ],
        
        # Use dict for context storage
        context_class=dict,
        
        # Use standard library logger factory
        logger_factory=structlog.stdlib.LoggerFactory(),
        
        # Use bound logger for context support
        wrapper_class=structlog.stdlib.BoundLogger,
        
        # Cache logger on first use for performance
        cache_logger_on_first_use=True,
    )