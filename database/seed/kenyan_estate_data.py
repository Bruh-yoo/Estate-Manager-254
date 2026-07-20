"""
Seed data for Estate Manager - Kenyan Estate context.

This script generates realistic seed data for testing and initial database setup.
Based on analysis of the Excel workbook "Updated Member Contributions Position Final Update 2.06.2026 Brian.xlsx".
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

# Zone definitions based on Excel data (Zone 1-7)
ZONES_DATA = [
    {"id": 1, "name": "Zone 1", "description": "Main estate area - near gate"},
    {"id": 2, "name": "Zone 2", "description": "Secondary area - corner plots"},
    {"id": 3, "name": "Zone 3", "description": "Mid estate area"},
    {"id": 4, "name": "Zone 4", "description": "Tertiary area - interior"},
    {"id": 5, "name": "Zone 5", "description": "Far estate area"},
    {"id": 6, "name": "Zone 6", "description": "New development area"},
    {"id": 7, "name": "Zone 7", "description": "Unsold/unallocated plots"},
]

# Contribution plans based on Excel analysis
CONTRIBUTION_PLANS_DATA = [
    {
        "name": "First 160K Contribution",
        "description": "Initial contribution scheme - KSh 160,000 target",
        "contribution_type": "first",
        "base_amount": Decimal("160000.00"),
        "discount_rate": Decimal("0.1000"),  # 10% discount by 2020-10-31
        "penalty_rate": Decimal("0.0008219"),  # Daily rate
        "penalty_cap": Decimal("48000.00"),  # 30% cap
    },
    {
        "name": "Second 160K Contribution",
        "description": "Additional contribution scheme - KSh 208,000 target",
        "contribution_type": "second",
        "base_amount": Decimal("208000.00"),
        "discount_rate": Decimal("0.1000"),  # 10% discount by 2020-10-31
        "penalty_rate": Decimal("0.0250"),  # Monthly rate
        "penalty_cap": Decimal("62400.00"),  # 30% cap
    },
    {
        "name": "Monthly Service Charge",
        "description": "Regular monthly contribution - KSh 500/month",
        "contribution_type": "monthly",
        "base_amount": Decimal("500.00"),
        "discount_rate": Decimal("0.0000"),
        "penalty_rate": Decimal("0.0000"),
        "penalty_cap": Decimal("0.00"),
    },
]

# Service charge plans
SERVICE_CHARGE_PLANS_DATA = [
    {
        "name": "Standard Service Charge",
        "description": "KSh 500 per month per plot since Aug 2016",
        "base_amount": Decimal("500.00"),
        "rate_per_sq_m": Decimal("0.0000"),
    },
    {
        "name": "Premium Service Charge",
        "description": "KSh 1,000 per month for larger plots",
        "base_amount": Decimal("1000.00"),
        "rate_per_sq_m": Decimal("2.0000"),
    },
]

# Expense categories for Kenyan estate
EXPENSE_CATEGORIES_DATA = [
    {"name": "Security", "code": "SEC", "description": "Security personnel, CCTV, patrol"},
    {"name": "Maintenance", "code": "MAINT", "description": "Property maintenance, repairs"},
    {"name": "Utilities", "code": "UTIL", "description": "Water, electricity, refuse collection"},
    {"name": "Salaries", "code": "SAL", "description": "Staff salaries"},
    {"name": "Supplies", "code": "SUPP", "description": "Cleaning supplies, office materials"},
    {"name": "Insurance", "code": "INS", "description": "Property and liability insurance"},
    {"name": "Legal", "code": "LEG", "description": "Legal fees and documentation"},
    {"name": "Audit", "code": "AUD", "description": "Annual audit and compliance"},
    {"name": "Marketing", "code": "MKT", "description": "Plot marketing and sales"},
    {"name": "Development", "code": "DEV", "description": "Infrastructure development"},
]

# GL Accounts - Chart of Accounts
GL_ACCOUNTS_DATA = [
    # Assets
    {"code": "1000", "name": "Cash - Operating", "account_type": "asset", "requires_reconciliation": True},
    {"code": "1010", "name": "Cash - Reserve", "account_type": "asset", "requires_reconciliation": True},
    {"code": "1020", "name": "M-PESA Float", "account_type": "asset", "requires_reconciliation": True},
    {"code": "1100", "name": "Accounts Receivable", "account_type": "asset"},
    
    # Revenue
    {"code": "4000", "name": "First Contribution Revenue", "account_type": "revenue"},
    {"code": "4100", "name": "Second Contribution Revenue", "account_type": "revenue"},
    {"code": "4200", "name": "Service Charge Revenue", "account_type": "revenue"},
    
    # Expenses
    {"code": "5000", "name": "Security Expense", "account_type": "expense"},
    {"code": "5100", "name": "Maintenance Expense", "account_type": "expense"},
    {"code": "5200", "name": "Utilities Expense", "account_type": "expense"},
    {"code": "5300", "name": "Salaries Expense", "account_type": "expense"},
    {"code": "5400", "name": "Supplies Expense", "account_type": "expense"},
    
    # Liability
    {"code": "2000", "name": "Outstanding Contributions", "account_type": "liability"},
    {"code": "2100", "name": "Accrued Expenses", "account_type": "liability"},
]


def generate_sample_plots(min_id: int = 1, max_id: int = 100) -> list[dict[str, Any]]:
    """Generate sample plot data matching the Excel structure."""
    import random
    
    plot_types = ["Residential", "Commercial", "Corner", "Interior", "VIP"]
    statuses = ["available", "occupied", "reserved", "sold", "under_construction"]
    
    plots = []
    for i in range(min_id, max_id + 1):
        zone_id = min((i % 7) + 1, 7)  # Distribute across zones
        plots.append({
            "plot_number": f"PLOT-{i:03d}",
            "size_sqm": random.choice([500, 600, 700, 800, 1000, 1200]),
            "property_type": random.choice(plot_types),
            "status": random.choice(statuses),
            "zone_id": zone_id,
            "description": f"Plot {i} in Zone {zone_id}",
        })
    return plots


def generate_sample_members(count: int = 50) -> list[dict[str, Any]]:
    """Generate sample Kenyan member data."""
    import random
    
    first_names = ["James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda", 
                   "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
                   "Thomas", "Sarah", "Charles", "Karen", "Christopher", "Nancy", "Daniel", "Lisa",
                   "Matthew", "Betty", "Anthony", "Helen", "Mark", "Sandra", "Donald", "Donna",
                   "Kenneth", "Carol", "George", "Ruth", "Brian", "Sharon", "Ronald", "Michelle"]
    
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
                  "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
                  "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Thompson", "White",
                  "Harris", "Ngugi", "Ochieng", "Omondi", "Kamau", "Wanjiru", "Kariuki", "Waweru",
                  "Mutua", "Mutisya", "Kipyegon", "Cheruiyot", "Kiprono"]
    
    members = []
    for i in range(count):
        members.append({
            "first_name": random.choice(first_names),
            "last_name": random.choice(last_names),
            "phone_number": f"2547{random.randint(10000000, 99999999)}",
            "email": f"member{i+1}@estate.co.ke",
            "kra_pin": f"A{random.randint(10000000, 99999999)}X",
            "national_id": f"{random.randint(10000000, 99999999)}",
            "family_size": random.randint(1, 8),
            "status": random.choice(["resident", "owner", "tenant"]),
            "is_active": random.choice([True, True, True, False]),
        })
    return members


def generate_sample_contributions(member_ids: list, plot_ids: list) -> list[dict[str, Any]]:
    """Generate sample contribution records based on Excel data patterns."""
    import random
    from datetime import timedelta
    
    contributions = []
    for i, (member_id, plot_id) in enumerate(zip(member_ids[:30], plot_ids[:30])):
        for plan_type in ["first", "second"]:
            contributions.append({
                "member_id": member_id,
                "plot_id": plot_id,
                "due_date": date(2024, random.randint(1, 12), random.randint(1, 28)),
                "amount_due": float(Decimal("160000.00") if plan_type == "first" else Decimal("208000.00")),
                "amount_paid": round(random.uniform(0, 208000), 2),
                "penalty_applied": round(random.uniform(0, 50000), 2),
                "status": random.choice(["pending", "paid", "overdue", "partial"]),
                "reference_number": f"CON-{random.randint(10000, 99999)}",
            })
    return contributions


# Export all seed data
__all__ = [
    "ZONES_DATA",
    "CONTRIBUTION_PLANS_DATA",
    "SERVICE_CHARGE_PLANS_DATA",
    "EXPENSE_CATEGORIES_DATA",
    "GL_ACCOUNTS_DATA",
    "generate_sample_plots",
    "generate_sample_members",
    "generate_sample_contributions",
]