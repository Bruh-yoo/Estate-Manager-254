"""
Penalty strategies for overdue payments.

This module provides the strategy pattern for penalty calculations.
"""

from abc import ABC, abstractmethod
from decimal import Decimal


class PenaltyStrategy(ABC):
    """
    Abstract base class for penalty calculation strategies.
    
    Each penalty type (daily, monthly) implements this interface.
    """
    
    @abstractmethod
    def calculate(self, amount: Decimal, days_overdue: int) -> Decimal:
        """
        Calculate penalty for overdue amount.
        
        Args:
            amount: The original amount due
            days_overdue: Number of days overdue
            
        Returns:
            The calculated penalty amount
        """
        pass


class DailyPenalty(PenaltyStrategy):
    """
    Daily penalty strategy.
    
    Calculates penalty as: amount * 0.001 * days_overdue
    """
    
    def calculate(self, amount: Decimal, days_overdue: int) -> Decimal:
        """Calculate daily penalty."""
        return amount * Decimal("0.001") * days_overdue


class MonthlyPenalty(PenaltyStrategy):
    """
    Monthly penalty strategy.
    
    Calculates penalty as: amount * 0.05 (flat 5% per month)
    """
    
    def calculate(self, amount: Decimal, days_overdue: int) -> Decimal:
        """Calculate monthly penalty."""
        return amount * Decimal("0.05")


class NoPenalty(PenaltyStrategy):
    """
    No penalty strategy.
    
    Returns zero penalty.
    """
    
    def calculate(self, amount: Decimal, days_overdue: int) -> Decimal:
        """Return zero penalty."""
        return Decimal("0")