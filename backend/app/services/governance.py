"""
Governance service - Meeting management, resolutions, voting, minutes.
"""

from datetime import datetime, timedelta
from typing import List, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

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


class GovernanceService:
    """Service for governance management."""

    def __init__(self, db: AsyncSession):
        self.db = db

    # ==================== MEETINGS ====================

    async def create_meeting(
        self, data: GovernanceMeetingCreate, user_id: UUID
    ) -> GovernanceMeeting:
        """Create governance meeting."""
        meeting = GovernanceMeeting(
            title=data.title,
            description=data.description,
            meeting_date=data.meeting_date,
            location=data.location,
            meeting_type=data.meeting_type,
            scheduled_by=user_id,
            expected_attendees=data.expected_attendees,
            quorum_required=data.quorum_required,
        )
        self.db.add(meeting)
        await self.db.flush()
        await self.db.refresh(meeting)
        return meeting

    async def get_meeting(self, meeting_id: int) -> Optional[GovernanceMeeting]:
        """Get meeting by ID."""
        stmt = (
            select(GovernanceMeeting)
            .where(GovernanceMeeting.id == meeting_id)
            .options(
                selectinload(GovernanceMeeting.resolutions),
                selectinload(GovernanceMeeting.minutes),
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_meetings(
        self,
        meeting_type: Optional[str] = None,
        status: Optional[str] = None,
        future_only: bool = False,
        skip: int = 0,
        limit: int = 100,
    ) -> Tuple[List[GovernanceMeeting], int]:
        """List meetings with filtering."""
        query = select(GovernanceMeeting)
        
        if meeting_type:
            query = query.where(GovernanceMeeting.meeting_type == meeting_type)
        if status:
            query = query.where(GovernanceMeeting.status == status)
        if future_only:
            query = query.where(GovernanceMeeting.meeting_date >= datetime.utcnow())

        # Count
        count_stmt = select(func.count(GovernanceMeeting.id))
        if meeting_type:
            count_stmt = count_stmt.where(GovernanceMeeting.meeting_type == meeting_type)
        if status:
            count_stmt = count_stmt.where(GovernanceMeeting.status == status)
        if future_only:
            count_stmt = count_stmt.where(GovernanceMeeting.meeting_date >= datetime.utcnow())
        
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar()

        query = (
            query.order_by(desc(GovernanceMeeting.meeting_date))
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(query)
        meetings = result.scalars().all()
        return meetings, total

    async def update_meeting(
        self, meeting_id: int, data: GovernanceMeetingUpdate
    ) -> Optional[GovernanceMeeting]:
        """Update meeting."""
        meeting = await self.get_meeting(meeting_id)
        if not meeting:
            return None

        if data.status:
            meeting.status = data.status
        if data.actual_attendees is not None:
            meeting.actual_attendees = data.actual_attendees
        if data.quorum_met is not None:
            meeting.quorum_met = data.quorum_met

        await self.db.flush()
        await self.db.refresh(meeting)
        return meeting

    # ==================== RESOLUTIONS ====================

    async def create_resolution(
        self, data: GovernanceResolutionCreate, user_id: UUID
    ) -> GovernanceResolution:
        """Create resolution."""
        # Generate resolution number
        count = await self.db.execute(
            select(func.count(GovernanceResolution.id)).where(
                GovernanceResolution.meeting_id == data.meeting_id
            )
        )
        res_count = (count.scalar() or 0) + 1
        res_number = f"RES-{datetime.utcnow().year}-{res_count:03d}"

        resolution = GovernanceResolution(
            meeting_id=data.meeting_id,
            resolution_number=res_number,
            title=data.title,
            description=data.description,
            proposed_by=user_id,
            voting_required=data.voting_required,
            voting_method=data.voting_method,
            implementation_deadline=data.implementation_deadline,
        )
        self.db.add(resolution)
        await self.db.flush()
        await self.db.refresh(resolution)
        return resolution

    async def get_resolution(self, resolution_id: int) -> Optional[GovernanceResolution]:
        """Get resolution by ID."""
        stmt = (
            select(GovernanceResolution)
            .where(GovernanceResolution.id == resolution_id)
            .options(selectinload(GovernanceResolution.votes))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_resolutions(
        self,
        meeting_id: Optional[int] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> Tuple[List[GovernanceResolution], int]:
        """List resolutions."""
        query = select(GovernanceResolution)
        
        if meeting_id:
            query = query.where(GovernanceResolution.meeting_id == meeting_id)
        if status:
            query = query.where(GovernanceResolution.status == status)

        count_stmt = select(func.count(GovernanceResolution.id))
        if meeting_id:
            count_stmt = count_stmt.where(GovernanceResolution.meeting_id == meeting_id)
        if status:
            count_stmt = count_stmt.where(GovernanceResolution.status == status)
        
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar()

        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        resolutions = result.scalars().all()
        return resolutions, total

    async def update_resolution(
        self, resolution_id: int, data: GovernanceResolutionUpdate
    ) -> Optional[GovernanceResolution]:
        """Update resolution."""
        resolution = await self.get_resolution(resolution_id)
        if not resolution:
            return None

        if data.status:
            resolution.status = data.status
        if data.implementation_status:
            resolution.implementation_status = data.implementation_status

        await self.db.flush()
        await self.db.refresh(resolution)
        return resolution

    # ==================== VOTING ====================

    async def cast_vote(
        self, data: GovernanceVoteCreate, user_id: UUID
    ) -> GovernanceVote:
        """Cast vote on resolution."""
        vote = GovernanceVote(
            resolution_id=data.resolution_id,
            voter_id=user_id,
            vote=data.vote,
            rationale=data.rationale,
            proxy_voter_id=data.proxy_voter_id,
        )
        self.db.add(vote)
        
        # Update vote counts
        resolution = await self.get_resolution(data.resolution_id)
        if resolution:
            if data.vote == "yes":
                resolution.votes_for += 1
            elif data.vote == "no":
                resolution.votes_against += 1
            elif data.vote == "abstain":
                resolution.votes_abstain += 1
        
        await self.db.flush()
        await self.db.refresh(vote)
        return vote

    async def get_vote(self, vote_id: int) -> Optional[GovernanceVote]:
        """Get vote by ID."""
        stmt = select(GovernanceVote).where(GovernanceVote.id == vote_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_votes(
        self,
        resolution_id: int,
        skip: int = 0,
        limit: int = 100,
    ) -> Tuple[List[GovernanceVote], int]:
        """List votes for resolution."""
        query = select(GovernanceVote).where(GovernanceVote.resolution_id == resolution_id)

        count_stmt = select(func.count(GovernanceVote.id)).where(
            GovernanceVote.resolution_id == resolution_id
        )
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar()

        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        votes = result.scalars().all()
        return votes, total

    async def conclude_voting(
        self, resolution_id: int
    ) -> Optional[GovernanceResolution]:
        """Conclude voting and determine result."""
        resolution = await self.get_resolution(resolution_id)
        if not resolution:
            return None

        total_votes = resolution.votes_for + resolution.votes_against + resolution.votes_abstain
        
        if total_votes == 0:
            return resolution

        # Determine if passed based on voting method
        if resolution.voting_method == "majority":
            resolution.passed = resolution.votes_for > resolution.votes_against
        elif resolution.voting_method == "supermajority":
            required = total_votes * 2 // 3
            resolution.passed = resolution.votes_for >= required
        elif resolution.voting_method == "consensus":
            resolution.passed = resolution.votes_against == 0

        resolution.status = "passed" if resolution.passed else "rejected"
        resolution.voting_concluded_at = datetime.utcnow()

        await self.db.flush()
        await self.db.refresh(resolution)
        return resolution

    # ==================== MINUTES ====================

    async def create_minutes(
        self, data: GovernanceMinutesCreate, user_id: UUID
    ) -> GovernanceMinutes:
        """Create meeting minutes."""
        minutes = GovernanceMinutes(
            meeting_id=data.meeting_id,
            title=data.title,
            content=data.content,
            attendees=data.attendees,
            agenda_items=data.agenda_items,
            action_items=data.action_items,
            prepared_by=user_id,
        )
        self.db.add(minutes)
        await self.db.flush()
        await self.db.refresh(minutes)
        return minutes

    async def get_minutes(self, minutes_id: int) -> Optional[GovernanceMinutes]:
        """Get minutes by ID."""
        stmt = select(GovernanceMinutes).where(GovernanceMinutes.id == minutes_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_minutes(
        self,
        meeting_id: Optional[int] = None,
        approved_only: bool = False,
        skip: int = 0,
        limit: int = 100,
    ) -> Tuple[List[GovernanceMinutes], int]:
        """List minutes."""
        query = select(GovernanceMinutes)
        
        if meeting_id:
            query = query.where(GovernanceMinutes.meeting_id == meeting_id)
        if approved_only:
            query = query.where(GovernanceMinutes.approved == True)

        count_stmt = select(func.count(GovernanceMinutes.id))
        if meeting_id:
            count_stmt = count_stmt.where(GovernanceMinutes.meeting_id == meeting_id)
        if approved_only:
            count_stmt = count_stmt.where(GovernanceMinutes.approved == True)
        
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar()

        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        minutes_list = result.scalars().all()
        return minutes_list, total

    async def update_minutes(
        self, minutes_id: int, data: GovernanceMinutesUpdate
    ) -> Optional[GovernanceMinutes]:
        """Update minutes."""
        minutes = await self.get_minutes(minutes_id)
        if not minutes:
            return None

        if data.content:
            minutes.content = data.content
        if data.action_items:
            minutes.action_items = data.action_items
        if data.approved is not None:
            minutes.approved = data.approved
            if data.approved:
                minutes.approved_at = datetime.utcnow()

        await self.db.flush()
        await self.db.refresh(minutes)
        return minutes

    async def approve_minutes(
        self, minutes_id: int, user_id: UUID
    ) -> Optional[GovernanceMinutes]:
        """Approve minutes."""
        minutes = await self.get_minutes(minutes_id)
        if not minutes:
            return None

        minutes.approved = True
        minutes.approved_by = user_id
        minutes.approved_at = datetime.utcnow()

        await self.db.flush()
        await self.db.refresh(minutes)
        return minutes

    # ==================== REPORTING ====================

    async def get_meeting_summary(self) -> dict:
        """Get meeting summary statistics."""
        total = await self.db.execute(select(func.count(GovernanceMeeting.id)))
        total_count = total.scalar() or 0

        completed = await self.db.execute(
            select(func.count(GovernanceMeeting.id)).where(
                GovernanceMeeting.status == "completed"
            )
        )
        completed_count = completed.scalar() or 0

        scheduled = await self.db.execute(
            select(func.count(GovernanceMeeting.id)).where(
                GovernanceMeeting.status == "scheduled"
            )
        )
        scheduled_count = scheduled.scalar() or 0

        return {
            "total_meetings": total_count,
            "completed": completed_count,
            "scheduled": scheduled_count,
        }

    async def get_resolution_summary(self) -> dict:
        """Get resolution summary statistics."""
        total = await self.db.execute(select(func.count(GovernanceResolution.id)))
        total_count = total.scalar() or 0

        passed = await self.db.execute(
            select(func.count(GovernanceResolution.id)).where(
                GovernanceResolution.passed == True
            )
        )
        passed_count = passed.scalar() or 0

        rejected = await self.db.execute(
            select(func.count(GovernanceResolution.id)).where(
                GovernanceResolution.passed == False
            )
        )
        rejected_count = rejected.scalar() or 0

        return {
            "total_resolutions": total_count,
            "passed": passed_count,
            "rejected": rejected_count,
        }

    async def get_unapproved_minutes_count(self) -> int:
        """Get count of unapproved minutes."""
        stmt = select(func.count(GovernanceMinutes.id)).where(
            GovernanceMinutes.approved == False
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0
