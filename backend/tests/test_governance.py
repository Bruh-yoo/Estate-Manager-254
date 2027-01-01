"""
Tests for Governance module - Meetings, resolutions, voting, minutes.
"""

from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_password_hash
from app.models.governance import (
    GovernanceMeeting,
    GovernanceResolution,
)
from app.models.user import User
from app.schemas.governance import (
    GovernanceMeetingCreate,
    GovernanceMeetingUpdate,
    GovernanceMinutesCreate,
    GovernanceResolutionCreate,
    GovernanceVoteCreate,
)
from app.services.governance import GovernanceService


async def _make_user(db: AsyncSession) -> User:
    """Create a real User and return it (governance FKs require a valid users.id)."""
    user = User(
        email=f"gov_{uuid4().hex[:8]}@example.com",
        password_hash=get_password_hash("testpassword123"),
        first_name="Governance",
        last_name="User",
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


class TestGovernanceMeetings:
    """Meeting tests."""

    @pytest.mark.asyncio
    async def test_create_meeting(self, db: AsyncSession):
        """Test creating a meeting."""
        service = GovernanceService(db)
        user = await _make_user(db)

        data = GovernanceMeetingCreate(
            title="Board Meeting Q3 2026",
            description="Quarterly board meeting",
            meeting_date=datetime.utcnow() + timedelta(days=7),
            meeting_type="board",
            location="Conference Room A",
            expected_attendees=12,
            quorum_required=60,
        )

        meeting = await service.create_meeting(data, user.id)

        assert meeting.id is not None
        assert meeting.title == "Board Meeting Q3 2026"
        assert meeting.meeting_type == "board"
        assert meeting.status == "scheduled"
        await db.commit()

    @pytest.mark.asyncio
    async def test_list_meetings(self, db: AsyncSession):
        """Test listing meetings."""
        service = GovernanceService(db)
        user = await _make_user(db)

        # Create multiple meetings
        for i in range(3):
            data = GovernanceMeetingCreate(
                title=f"Meeting {i}",
                meeting_date=datetime.utcnow() + timedelta(days=i),
                meeting_type="board" if i % 2 == 0 else "general",
            )
            await service.create_meeting(data, user.id)
        await db.commit()

        # List all
        _meetings, total = await service.list_meetings()
        assert total >= 3

        # Filter by type
        _board_meetings, total_board = await service.list_meetings(meeting_type="board")
        assert total_board >= 1

    @pytest.mark.asyncio
    async def test_update_meeting(self, db: AsyncSession):
        """Test updating a meeting."""
        service = GovernanceService(db)
        user = await _make_user(db)

        data = GovernanceMeetingCreate(
            title="Original Title",
            meeting_date=datetime.utcnow() + timedelta(days=7),
            meeting_type="board",
        )
        created = await service.create_meeting(data, user.id)
        await db.commit()

        update_data = GovernanceMeetingUpdate(
            status="completed",
            actual_attendees=10,
            quorum_met=True,
        )
        updated = await service.update_meeting(created.id, update_data)
        await db.commit()

        assert updated.status == "completed"
        assert updated.actual_attendees == 10
        assert updated.quorum_met is True


class TestGovernanceResolutions:
    """Resolution tests."""

    @pytest.fixture
    async def meeting(self, db: AsyncSession):
        """Create a meeting for testing."""
        service = GovernanceService(db)
        user = await _make_user(db)

        data = GovernanceMeetingCreate(
            title="Test Meeting",
            meeting_date=datetime.utcnow() + timedelta(days=1),
            meeting_type="board",
        )
        meeting = await service.create_meeting(data, user.id)
        await db.commit()
        return meeting

    @pytest.mark.asyncio
    async def test_create_resolution(self, db: AsyncSession, meeting: GovernanceMeeting):
        """Test creating a resolution."""
        service = GovernanceService(db)
        user = await _make_user(db)

        data = GovernanceResolutionCreate(
            meeting_id=meeting.id,
            title="Approve Q3 Budget",
            description="Resolution to approve Q3 2026 budget allocation",
            voting_required=True,
            voting_method="majority",
        )

        resolution = await service.create_resolution(data, user.id)

        assert resolution.id is not None
        assert resolution.title == "Approve Q3 Budget"
        assert resolution.status == "proposed"
        assert "RES-" in resolution.resolution_number
        await db.commit()

    @pytest.mark.asyncio
    async def test_list_resolutions(self, db: AsyncSession, meeting: GovernanceMeeting):
        """Test listing resolutions."""
        service = GovernanceService(db)
        user = await _make_user(db)

        # Create resolutions
        for i in range(3):
            data = GovernanceResolutionCreate(
                meeting_id=meeting.id,
                title=f"Resolution {i}",
                description=f"Test resolution {i}",
            )
            await service.create_resolution(data, user.id)
        await db.commit()

        _resolutions, total = await service.list_resolutions(meeting_id=meeting.id)
        assert total == 3


class TestGovernanceVoting:
    """Voting tests."""

    @pytest.fixture
    async def resolution_for_voting(self, db: AsyncSession):
        """Create resolution for voting."""
        service = GovernanceService(db)
        user = await _make_user(db)

        # Create meeting
        meeting_data = GovernanceMeetingCreate(
            title="Voting Test",
            meeting_date=datetime.utcnow() + timedelta(days=1),
            meeting_type="board",
        )
        meeting = await service.create_meeting(meeting_data, user.id)

        # Create resolution
        res_data = GovernanceResolutionCreate(
            meeting_id=meeting.id,
            title="Test Resolution",
            description="Testing voting",
        )
        resolution = await service.create_resolution(res_data, user.id)
        await db.commit()

        return resolution

    @pytest.mark.asyncio
    async def test_cast_vote(self, db: AsyncSession, resolution_for_voting: GovernanceResolution):
        """Test casting a vote."""
        service = GovernanceService(db)
        user = await _make_user(db)

        data = GovernanceVoteCreate(
            resolution_id=resolution_for_voting.id,
            vote="yes",
            rationale="I support this resolution",
        )

        vote = await service.cast_vote(data, user.id)

        assert vote.id is not None
        assert vote.vote == "yes"
        assert vote.voter_id == user.id
        await db.commit()

    @pytest.mark.asyncio
    async def test_list_votes(self, db: AsyncSession, resolution_for_voting: GovernanceResolution):
        """Test listing votes."""
        service = GovernanceService(db)

        # Cast multiple votes
        for i in range(3):
            user = await _make_user(db)
            data = GovernanceVoteCreate(
                resolution_id=resolution_for_voting.id,
                vote="yes" if i % 2 == 0 else "no",
            )
            await service.cast_vote(data, user.id)
        await db.commit()

        _votes, total = await service.list_votes(resolution_for_voting.id)
        assert total == 3

    @pytest.mark.asyncio
    async def test_conclude_voting_majority(
        self, db: AsyncSession, resolution_for_voting: GovernanceResolution
    ):
        """Test concluding voting with majority."""
        service = GovernanceService(db)

        # Cast votes (2 yes, 1 no)
        for i in range(3):
            user = await _make_user(db)
            vote_value = "yes" if i < 2 else "no"
            data = GovernanceVoteCreate(
                resolution_id=resolution_for_voting.id,
                vote=vote_value,
            )
            await service.cast_vote(data, user.id)
        await db.commit()

        # Conclude voting
        result = await service.conclude_voting(resolution_for_voting.id)
        await db.commit()

        assert result.passed is True
        assert result.status == "passed"
        assert result.votes_for == 2
        assert result.votes_against == 1


class TestGovernanceMinutes:
    """Minutes tests."""

    @pytest.fixture
    async def meeting_for_minutes(self, db: AsyncSession):
        """Create meeting for minutes."""
        service = GovernanceService(db)
        user = await _make_user(db)

        data = GovernanceMeetingCreate(
            title="Minutes Test",
            meeting_date=datetime.utcnow(),
            meeting_type="board",
        )
        meeting = await service.create_meeting(data, user.id)
        await db.commit()
        return meeting

    @pytest.mark.asyncio
    async def test_create_minutes(self, db: AsyncSession, meeting_for_minutes: GovernanceMeeting):
        """Test creating minutes."""
        service = GovernanceService(db)
        user = await _make_user(db)

        data = GovernanceMinutesCreate(
            meeting_id=meeting_for_minutes.id,
            title="Q3 Board Meeting Minutes",
            content="Meeting started at 10:00 AM...",
            attendees='["John", "Jane", "Bob"]',
        )

        minutes = await service.create_minutes(data, user.id)

        assert minutes.id is not None
        assert minutes.title == "Q3 Board Meeting Minutes"
        assert minutes.approved is False
        await db.commit()

    @pytest.mark.asyncio
    async def test_approve_minutes(self, db: AsyncSession, meeting_for_minutes: GovernanceMeeting):
        """Test approving minutes."""
        service = GovernanceService(db)
        user = await _make_user(db)

        # Create minutes
        data = GovernanceMinutesCreate(
            meeting_id=meeting_for_minutes.id,
            title="Test Minutes",
            content="Content here",
        )
        created = await service.create_minutes(data, user.id)
        await db.commit()

        # Approve
        approver = await _make_user(db)
        approved = await service.approve_minutes(created.id, approver.id)
        await db.commit()

        assert approved.approved is True
        assert approved.approved_by == approver.id
        assert approved.approved_at is not None

    @pytest.mark.asyncio
    async def test_list_minutes(self, db: AsyncSession, meeting_for_minutes: GovernanceMeeting):
        """Test listing minutes."""
        service = GovernanceService(db)
        user = await _make_user(db)

        # Create minutes
        for i in range(3):
            data = GovernanceMinutesCreate(
                meeting_id=meeting_for_minutes.id,
                title=f"Minutes {i}",
                content=f"Content {i}",
            )
            await service.create_minutes(data, user.id)
        await db.commit()

        _minutes_list, total = await service.list_minutes(meeting_id=meeting_for_minutes.id)
        assert total == 3


class TestGovernanceReporting:
    """Reporting tests."""

    @pytest.mark.asyncio
    async def test_get_meeting_summary(self, db: AsyncSession):
        """Test meeting summary."""
        service = GovernanceService(db)
        user = await _make_user(db)

        # Create meetings
        for i in range(3):
            data = GovernanceMeetingCreate(
                title=f"Meeting {i}",
                meeting_date=datetime.utcnow() + timedelta(days=i),
                meeting_type="board",
            )
            await service.create_meeting(data, user.id)
        await db.commit()

        summary = await service.get_meeting_summary()

        assert summary["total_meetings"] >= 3

    @pytest.mark.asyncio
    async def test_get_resolution_summary(self, db: AsyncSession):
        """Test resolution summary."""
        service = GovernanceService(db)
        user = await _make_user(db)

        # Create meeting and resolutions
        meeting_data = GovernanceMeetingCreate(
            title="Test",
            meeting_date=datetime.utcnow() + timedelta(days=1),
            meeting_type="board",
        )
        meeting = await service.create_meeting(meeting_data, user.id)

        for i in range(2):
            res_data = GovernanceResolutionCreate(
                meeting_id=meeting.id,
                title=f"Resolution {i}",
                description="Test",
            )
            await service.create_resolution(res_data, user.id)
        await db.commit()

        summary = await service.get_resolution_summary()

        assert summary["total_resolutions"] >= 2
