"""
Tests for Governance module - Meetings, resolutions, voting, minutes.
"""

import pytest
from datetime import datetime, timedelta
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.governance import (
    GovernanceMeeting,
    GovernanceResolution,
    GovernanceVote,
    GovernanceMinutes,
)
from app.schemas.governance import (
    GovernanceMeetingCreate,
    GovernanceMeetingUpdate,
    GovernanceResolutionCreate,
    GovernanceResolutionUpdate,
    GovernanceVoteCreate,
    GovernanceMinutesCreate,
    GovernanceMinutesUpdate,
)
from app.services.governance import GovernanceService


class TestGovernanceMeetings:
    """Meeting tests."""

    @pytest.mark.asyncio
    async def test_create_meeting(self, async_session: AsyncSession):
        """Test creating a meeting."""
        service = GovernanceService(async_session)
        user_id = uuid4()
        
        data = GovernanceMeetingCreate(
            title="Board Meeting Q3 2026",
            description="Quarterly board meeting",
            meeting_date=datetime.utcnow() + timedelta(days=7),
            location="Conference Room A",
            meeting_type="board",
            expected_attendees=12,
            quorum_required=60,
        )
        
        meeting = await service.create_meeting(data, user_id)
        
        assert meeting.id is not None
        assert meeting.title == "Board Meeting Q3 2026"
        assert meeting.meeting_type == "board"
        assert meeting.status == "scheduled"
        await async_session.commit()

    @pytest.mark.asyncio
    async def test_list_meetings(self, async_session: AsyncSession):
        """Test listing meetings."""
        service = GovernanceService(async_session)
        user_id = uuid4()
        
        # Create multiple meetings
        for i in range(3):
            data = GovernanceMeetingCreate(
                title=f"Meeting {i}",
                meeting_date=datetime.utcnow() + timedelta(days=i),
                meeting_type="board" if i % 2 == 0 else "general",
            )
            await service.create_meeting(data, user_id)
        await async_session.commit()
        
        # List all
        meetings, total = await service.list_meetings()
        assert total >= 3
        
        # Filter by type
        board_meetings, total_board = await service.list_meetings(meeting_type="board")
        assert total_board >= 1

    @pytest.mark.asyncio
    async def test_update_meeting(self, async_session: AsyncSession):
        """Test updating a meeting."""
        service = GovernanceService(async_session)
        user_id = uuid4()
        
        data = GovernanceMeetingCreate(
            title="Original Title",
            meeting_date=datetime.utcnow() + timedelta(days=7),
        )
        created = await service.create_meeting(data, user_id)
        await async_session.commit()
        
        update_data = GovernanceMeetingUpdate(
            status="completed",
            actual_attendees=10,
            quorum_met=True,
        )
        updated = await service.update_meeting(created.id, update_data)
        await async_session.commit()
        
        assert updated.status == "completed"
        assert updated.actual_attendees == 10
        assert updated.quorum_met is True


class TestGovernanceResolutions:
    """Resolution tests."""

    @pytest.fixture
    async def meeting(self, async_session: AsyncSession):
        """Create a meeting for testing."""
        service = GovernanceService(async_session)
        user_id = uuid4()
        
        data = GovernanceMeetingCreate(
            title="Test Meeting",
            meeting_date=datetime.utcnow() + timedelta(days=1),
        )
        meeting = await service.create_meeting(data, user_id)
        await async_session.commit()
        return meeting

    @pytest.mark.asyncio
    async def test_create_resolution(self, async_session: AsyncSession, meeting: GovernanceMeeting):
        """Test creating a resolution."""
        service = GovernanceService(async_session)
        user_id = uuid4()
        
        data = GovernanceResolutionCreate(
            meeting_id=meeting.id,
            title="Approve Q3 Budget",
            description="Resolution to approve Q3 2026 budget allocation",
            voting_required=True,
            voting_method="majority",
        )
        
        resolution = await service.create_resolution(data, user_id)
        
        assert resolution.id is not None
        assert resolution.title == "Approve Q3 Budget"
        assert resolution.status == "proposed"
        assert "RES-" in resolution.resolution_number
        await async_session.commit()

    @pytest.mark.asyncio
    async def test_list_resolutions(self, async_session: AsyncSession, meeting: GovernanceMeeting):
        """Test listing resolutions."""
        service = GovernanceService(async_session)
        user_id = uuid4()
        
        # Create resolutions
        for i in range(3):
            data = GovernanceResolutionCreate(
                meeting_id=meeting.id,
                title=f"Resolution {i}",
                description=f"Test resolution {i}",
            )
            await service.create_resolution(data, user_id)
        await async_session.commit()
        
        resolutions, total = await service.list_resolutions(meeting_id=meeting.id)
        assert total == 3


class TestGovernanceVoting:
    """Voting tests."""

    @pytest.fixture
    async def resolution_for_voting(self, async_session: AsyncSession):
        """Create resolution for voting."""
        service = GovernanceService(async_session)
        user_id = uuid4()
        
        # Create meeting
        meeting_data = GovernanceMeetingCreate(
            title="Voting Test",
            meeting_date=datetime.utcnow() + timedelta(days=1),
        )
        meeting = await service.create_meeting(meeting_data, user_id)
        
        # Create resolution
        res_data = GovernanceResolutionCreate(
            meeting_id=meeting.id,
            title="Test Resolution",
            description="Testing voting",
        )
        resolution = await service.create_resolution(res_data, user_id)
        await async_session.commit()
        
        return resolution

    @pytest.mark.asyncio
    async def test_cast_vote(self, async_session: AsyncSession, resolution_for_voting: GovernanceResolution):
        """Test casting a vote."""
        service = GovernanceService(async_session)
        user_id = uuid4()
        
        data = GovernanceVoteCreate(
            resolution_id=resolution_for_voting.id,
            vote="yes",
            rationale="I support this resolution",
        )
        
        vote = await service.cast_vote(data, user_id)
        
        assert vote.id is not None
        assert vote.vote == "yes"
        assert vote.voter_id == user_id
        await async_session.commit()

    @pytest.mark.asyncio
    async def test_list_votes(self, async_session: AsyncSession, resolution_for_voting: GovernanceResolution):
        """Test listing votes."""
        service = GovernanceService(async_session)
        
        # Cast multiple votes
        for i in range(3):
            user_id = uuid4()
            data = GovernanceVoteCreate(
                resolution_id=resolution_for_voting.id,
                vote="yes" if i % 2 == 0 else "no",
            )
            await service.cast_vote(data, user_id)
        await async_session.commit()
        
        votes, total = await service.list_votes(resolution_for_voting.id)
        assert total == 3

    @pytest.mark.asyncio
    async def test_conclude_voting_majority(self, async_session: AsyncSession, resolution_for_voting: GovernanceResolution):
        """Test concluding voting with majority."""
        service = GovernanceService(async_session)
        
        # Cast votes (2 yes, 1 no)
        for i in range(3):
            user_id = uuid4()
            vote_value = "yes" if i < 2 else "no"
            data = GovernanceVoteCreate(
                resolution_id=resolution_for_voting.id,
                vote=vote_value,
            )
            await service.cast_vote(data, user_id)
        await async_session.commit()
        
        # Conclude voting
        result = await service.conclude_voting(resolution_for_voting.id)
        await async_session.commit()
        
        assert result.passed is True
        assert result.status == "passed"
        assert result.votes_for == 2
        assert result.votes_against == 1


class TestGovernanceMinutes:
    """Minutes tests."""

    @pytest.fixture
    async def meeting_for_minutes(self, async_session: AsyncSession):
        """Create meeting for minutes."""
        service = GovernanceService(async_session)
        user_id = uuid4()
        
        data = GovernanceMeetingCreate(
            title="Minutes Test",
            meeting_date=datetime.utcnow(),
        )
        meeting = await service.create_meeting(data, user_id)
        await async_session.commit()
        return meeting

    @pytest.mark.asyncio
    async def test_create_minutes(self, async_session: AsyncSession, meeting_for_minutes: GovernanceMeeting):
        """Test creating minutes."""
        service = GovernanceService(async_session)
        user_id = uuid4()
        
        data = GovernanceMinutesCreate(
            meeting_id=meeting_for_minutes.id,
            title="Q3 Board Meeting Minutes",
            content="Meeting started at 10:00 AM...",
            attendees='["John", "Jane", "Bob"]',
        )
        
        minutes = await service.create_minutes(data, user_id)
        
        assert minutes.id is not None
        assert minutes.title == "Q3 Board Meeting Minutes"
        assert minutes.approved is False
        await async_session.commit()

    @pytest.mark.asyncio
    async def test_approve_minutes(self, async_session: AsyncSession, meeting_for_minutes: GovernanceMeeting):
        """Test approving minutes."""
        service = GovernanceService(async_session)
        user_id = uuid4()
        
        # Create minutes
        data = GovernanceMinutesCreate(
            meeting_id=meeting_for_minutes.id,
            title="Test Minutes",
            content="Content here",
        )
        created = await service.create_minutes(data, user_id)
        await async_session.commit()
        
        # Approve
        approved_by = uuid4()
        approved = await service.approve_minutes(created.id, approved_by)
        await async_session.commit()
        
        assert approved.approved is True
        assert approved.approved_by == approved_by
        assert approved.approved_at is not None

    @pytest.mark.asyncio
    async def test_list_minutes(self, async_session: AsyncSession, meeting_for_minutes: GovernanceMeeting):
        """Test listing minutes."""
        service = GovernanceService(async_session)
        user_id = uuid4()
        
        # Create minutes
        for i in range(3):
            data = GovernanceMinutesCreate(
                meeting_id=meeting_for_minutes.id,
                title=f"Minutes {i}",
                content=f"Content {i}",
            )
            await service.create_minutes(data, user_id)
        await async_session.commit()
        
        minutes_list, total = await service.list_minutes(meeting_id=meeting_for_minutes.id)
        assert total == 3


class TestGovernanceReporting:
    """Reporting tests."""

    @pytest.mark.asyncio
    async def test_get_meeting_summary(self, async_session: AsyncSession):
        """Test meeting summary."""
        service = GovernanceService(async_session)
        user_id = uuid4()
        
        # Create meetings
        for i in range(3):
            data = GovernanceMeetingCreate(
                title=f"Meeting {i}",
                meeting_date=datetime.utcnow() + timedelta(days=i),
            )
            await service.create_meeting(data, user_id)
        await async_session.commit()
        
        summary = await service.get_meeting_summary()
        
        assert summary["total_meetings"] >= 3

    @pytest.mark.asyncio
    async def test_get_resolution_summary(self, async_session: AsyncSession):
        """Test resolution summary."""
        service = GovernanceService(async_session)
        user_id = uuid4()
        
        # Create meeting and resolutions
        meeting_data = GovernanceMeetingCreate(
            title="Test",
            meeting_date=datetime.utcnow() + timedelta(days=1),
        )
        meeting = await service.create_meeting(meeting_data, user_id)
        
        for i in range(2):
            res_data = GovernanceResolutionCreate(
                meeting_id=meeting.id,
                title=f"Resolution {i}",
                description="Test",
            )
            await service.create_resolution(res_data, user_id)
        await async_session.commit()
        
        summary = await service.get_resolution_summary()
        
        assert summary["total_resolutions"] >= 2
