"""
AI Services package for Estate Manager.

This package contains AI service implementations including:
- RAG system for document intelligence
- Analytics and forecasting services
- Data quality validation
- Risk assessment
"""

import os
import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass

# Import only the modules that actually exist
try:
    from .rag import RAGService, rag_service
except ImportError:
    RAGService = None
    rag_service = None

__all__ = [
    "RAGService",
    "rag_service",
]