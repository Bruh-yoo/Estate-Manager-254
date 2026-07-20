"""
Database test fixtures for Estate Manager.

Provides pytest fixtures for testing database operations.
"""

import pytest
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.models.finance import (
    ContributionPlan,
    Contribution,
    Payment,
    ServiceChargePlan,
    ServiceCharge,
    ExpenseCategory,
    Expense,
    GLAccount,
    Transaction,
)
from app.models.member import Member
from app.models.property import Plot
from database.seed.kenyan_estate_data import (
    ZONES_DATA,
    CONTRIBUTION_PLANS_DATA,
    SERVICE_CHARGE_PLANS_DATA,
    EXPENSE_CATEGORIES_DATA,
    GL_ACCOUNTS_DATA,
    generate_sample_members,
    generate_sample_plots,
)


# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture(scope="function")
def db_session() -> Generator[Session, None, None]:
    """Create a fresh database session for each test."""
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    
    Base.metadata.create_all(engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    session = TestingSessionLocal()
    
    yield session
    
    session.close()
    Base.metadata.drop_all(engine)


@pytest.fixture(scope="function")
def populated_session(db_session: Session) -> Generator[Session, None, None]:
    """Create a database session with seed data populated."""
    # Add zones
    for zone_data in ZONES_DATA:
        zone = PlotZone(**zone_data)
        db_session.add(zone)
    
    # Add contribution plans
    for plan_data in CONTRIBUTION_PLANS_DATA:
        plan = ContributionPlan(**plan_data)
        db_session.add(plan)
    
    # Add service charge plans
    for plan_data in SERVICE_CHARGE_PLANS_DATA:
        plan = ServiceChargePlan(**plan_data)
        db_session.add(plan)
    
    # Add expense categories
    for cat_data in EXPENSE_CATEGORIES_DATA:
        cat = ExpenseCategory(**cat_data)
        db_session.add(cat)
    
    # Add GL accounts
    for account_data in GL_ACCOUNTS_DATA:
        account = GLAccount(**account_data)
        db_session.add(account)
    
    db_session.commit()
    
    # Add sample members
    members = generate_sample_members(10)
    for member_data in members:
        member = Member(**member_data)
        db_session.add(member)
    
    # Add sample plots
    plots = generate_sample_plots(1, 10)
    for plot_data in plots:
        plot = Plot(**plot_data)
        db_session.add(plot)
    
    db_session.commit()
    
    yield db_session


@pytest.fixture
def sample_member() -> dict:
    """Sample member data for testing."""
    return {
        "first_name": "John",
        "last_name": "Doe",
        "phone_number": "254712345678",
        "email": "john.doe@test.co.ke",
        "kra_pin": "A12345678X",
        "national_id": "12345678",
        "family_size": 4,
        "status": "resident",
        "is_active": True,
    }


@pytest.fixture
def sample_plot() -> dict:
    """Sample plot data for testing."""
    return {
        "plot_number": "TEST-001",
        "size_sqm": 800,
        "property_type": "Residential",
        "status": "sold",
        "zone_id": 1,
        "description": "Test plot in Zone 1",
    }


# Import the Zone model (will be added to property.py)
try:
    from app.models.property import PlotZone
except ImportError:
    # Create a placeholder for now
    from app.db.base import Base as BaseDecl
    
    class PlotZone(BaseDecl):
        __tablename__ = "zones"
        id: int
        name: str
        description: str