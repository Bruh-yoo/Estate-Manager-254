"""
AI Platform Endpoints - EstateGPT Chat, conversations, findings.

Routes:
  POST   /api/v1/ai/chat              - Send message to EstateGPT
  GET    /api/v1/ai/conversations     - List conversations
  GET    /api/v1/ai/conversations/{id} - Get conversation details
  POST   /api/v1/ai/clear-context     - Clear conversation context

  GET    /api/v1/ai/findings          - List AI findings
  POST   /api/v1/ai/findings          - Create AI finding
  PUT    /api/v1/ai/findings/{id}     - Update finding resolution

  GET    /api/v1/ai/context           - Get user context
  GET    /api/v1/ai/usage             - Get usage statistics
"""


from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.services.guardrails import inspect_user_prompt
from app.api.dependencies import get_current_user, get_db, require_roles
from app.core.config import settings
from app.core.limiter import limiter
from app.core.security import verify_permission
from app.models.user import User
from app.schemas.ai import (
    AIFindingCreate,
    AIFindingResponse,
    AIFindingSummary,
    AIUsageSummary,
    ChatRequest,
    ChatResponse,
    ContextResponse,
    ConversationDetailResponse,
    ConversationMessage,
)
from app.services.audit import AuditService
from app.services.estate_gpt import EstateGPT

router = APIRouter(
    dependencies=[Depends(require_roles("admin", "finance", "board", "superadmin"))]
)


# ==================== CHAT ENDPOINTS ====================


async def _enforce_prompt_guardrails(
    db: AsyncSession,
    request: Request,
    current_user: User,
    message: str,
    resource_type: str,
) -> None:
    safe_ok, safe_reason = inspect_user_prompt(message)
    if not safe_ok:
        await AuditService.log_safe(
            db,
            action="ai.prompt_blocked",
            user_id=current_user.id,
            resource_type=resource_type,
            request=request,
            risk_score=0.8,
            estate_id=getattr(current_user, "estate_id", None),
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=safe_reason or "Blocked by AI safety policy",
        )


@router.post("/chat", response_model=ChatResponse, status_code=status.HTTP_200_OK)
@limiter.limit("30/minute")
async def chat_with_estategpt(
    request: Request,
    body: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    """
    Chat with EstateGPT assistant.

    Sends a message and receives an AI-generated response.
    Maintains conversation context for personalization.
    """
    try:
        await _enforce_prompt_guardrails(db, request, current_user, body.message, "ai_chat")
        if not settings.OPENAI_API_KEY:
            raise HTTPException(status_code=503, detail="OPENAI_API_KEY not configured")

        estate_gpt = EstateGPT(db)

        response = await estate_gpt.chat(
            user_id=current_user.id,
            message=body.message,
            user=current_user,
            conversation_id=body.conversation_id,
            use_rag=body.use_rag,
        )

        await db.commit()
        return response

    except HTTPException:
        await db.rollback()
        raise
    except Exception:
        await db.rollback()
        raise HTTPException(status_code=500, detail="Operation failed") from None


@router.post("/chat/stream")
@limiter.limit("30/minute")
async def stream_chat_with_estategpt(
    request: Request,
    body: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Stream chat response token by token (Server-Sent Events).
    """
    try:
        await _enforce_prompt_guardrails(db, request, current_user, body.message, "ai_chat_stream")
        if not settings.OPENAI_API_KEY:
            raise HTTPException(status_code=503, detail="OPENAI_API_KEY not configured")

        estate_gpt = EstateGPT(db)

        async def generate():
            async for chunk in estate_gpt.stream_chat(
                user_id=current_user.id,
                message=body.message,
                user=current_user,
                conversation_id=body.conversation_id,
                use_rag=body.use_rag,
            ):
                yield f"data: {chunk}\n\n"

            await db.commit()

        return StreamingResponse(generate(), media_type="text/event-stream")

    except HTTPException:
        await db.rollback()
        raise
    except Exception:
        await db.rollback()
        raise HTTPException(status_code=500, detail="Operation failed") from None


# ==================== CONVERSATION ENDPOINTS ====================


@router.get("/conversations", response_model=dict)
async def list_conversations(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """List user conversations."""
    try:
        estate_gpt = EstateGPT(db)

        conversations, total = await estate_gpt.list_conversations(
            user_id=current_user.id,
            skip=skip,
            limit=limit,
        )

        return {
            "items": conversations,
            "total": total,
            "skip": skip,
            "limit": limit,
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Operation failed") from None


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ConversationDetailResponse:
    """Get full conversation details."""
    try:
        from sqlalchemy import select

        from app.models.ai import AIConversation

        stmt = (
            select(AIConversation)
            .where(AIConversation.id == conversation_id)
            .where(AIConversation.user_id == current_user.id)
        )
        result = await db.execute(stmt)
        conversation = result.scalar_one_or_none()

        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        # Convert messages to ConversationMessage format
        messages: list[ConversationMessage] = [
            ConversationMessage(
                id=msg.id,
                role=msg.role,
                content=msg.content,
                tokens_used=msg.tokens_used,
                created_at=msg.created_at,
            )
            for msg in conversation.messages
        ]

        return ConversationDetailResponse(
            id=conversation.id,
            title=conversation.title,
            summary=conversation.summary,
            model_used=conversation.model_used,
            total_tokens=conversation.total_tokens,
            messages=messages,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
        )

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Operation failed") from exc


@router.post("/clear-context", status_code=status.HTTP_204_NO_CONTENT)
async def clear_conversation_context(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Clear conversation context for user."""
    try:
        estate_gpt = EstateGPT(db)

        success = await estate_gpt.clear_context(current_user.id)

        if not success:
            raise HTTPException(status_code=500, detail="Failed to clear context")

        return None

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Operation failed") from exc


# ==================== FINDINGS ENDPOINTS ====================


@router.get("/findings", response_model=dict)
async def list_findings(
    category: str | None = Query(None),
    risk_level: str | None = Query(None),
    is_resolved: bool | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """List AI findings (admin/finance only)."""
    try:
        await verify_permission(current_user, "ai:findings", db)

        from sqlalchemy import select

        from app.models.ai import AIFinding

        query = select(AIFinding)

        if category:
            query = query.where(AIFinding.category == category)
        if risk_level:
            query = query.where(AIFinding.risk_level == risk_level)
        if is_resolved is not None:
            # Use == instead of 'is' for SQLAlchemy boolean comparison
            query = query.where(AIFinding.is_resolved == is_resolved)

        result = await db.execute(query.offset(skip).limit(limit))
        findings = result.scalars().all()

        return {
            "items": findings,
            "total": len(findings),
            "skip": skip,
            "limit": limit,
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Operation failed") from None


@router.post("/findings", response_model=AIFindingResponse, status_code=status.HTTP_201_CREATED)
async def create_finding(
    data: AIFindingCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AIFindingResponse:
    """Create AI finding (internal only)."""
    try:
        await verify_permission(current_user, "ai:write", db)

        from app.models.ai import AIFinding

        finding = AIFinding(
            finding_type=data.finding_type,
            category=data.category,
            risk_level=data.risk_level,
            title=data.title,
            description=data.description,
            evidence=data.evidence,
            recommendation=data.recommendation,
            affected_entity=data.affected_entity,
            affected_entity_id=data.affected_entity_id,
        )
        db.add(finding)
        await db.flush()
        await db.refresh(finding)
        await db.commit()

        # Return as AIFindingResponse with is_actionable default
        return AIFindingResponse(
            id=finding.id,
            finding_type=finding.finding_type,
            category=finding.category,
            risk_level=finding.risk_level,
            title=finding.title,
            description=finding.description,
            evidence=finding.evidence,
            recommendation=finding.recommendation,
            is_actionable=True,  # Default - may be refined based on business logic
            is_resolved=finding.is_resolved,
            resolved_at=finding.resolved_at,
            created_at=finding.created_at,
        )

    except HTTPException:
        await db.rollback()
        raise
    except Exception:
        await db.rollback()
        raise HTTPException(status_code=500, detail="Operation failed") from None


@router.put("/findings/{finding_id}/resolve", response_model=AIFindingResponse)
async def resolve_finding(
    finding_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AIFindingResponse:
    """Mark finding as resolved."""
    try:
        await verify_permission(current_user, "ai:write", db)

        from datetime import datetime

        from sqlalchemy import select

        from app.models.ai import AIFinding

        stmt = select(AIFinding).where(AIFinding.id == finding_id)
        result = await db.execute(stmt)
        finding = result.scalar_one_or_none()

        if not finding:
            raise HTTPException(status_code=404, detail="Finding not found")

        finding.is_resolved = True
        finding.resolved_at = datetime.utcnow()
        finding.resolved_by = current_user.id

        await db.flush()
        await db.refresh(finding)
        await db.commit()

        # Return as AIFindingResponse with is_actionable default
        return AIFindingResponse(
            id=finding.id,
            finding_type=finding.finding_type,
            category=finding.category,
            risk_level=finding.risk_level,
            title=finding.title,
            description=finding.description,
            evidence=finding.evidence,
            recommendation=finding.recommendation,
            is_actionable=True,  # Default - may be refined based on business logic
            is_resolved=finding.is_resolved,
            resolved_at=finding.resolved_at,
            created_at=finding.created_at,
        )

    except HTTPException:
        await db.rollback()
        raise
    except Exception as exc:
        await db.rollback()
        raise HTTPException(status_code=500, detail="Operation failed") from exc


@router.get("/findings/summary", response_model=AIFindingSummary)
async def get_findings_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AIFindingSummary:
    """Get summary of AI findings."""
    try:
        await verify_permission(current_user, "ai:findings", db)

        from sqlalchemy import func, select

        from app.models.ai import AIFinding

        # Get counts
        stmt = select(func.count(AIFinding.id))
        total_result = await db.execute(stmt)
        total = total_result.scalar() or 0

                # By risk level
        counts = {}
        for level in ["critical", "high", "medium", "low"]:
            stmt = select(func.count(AIFinding.id)).where(AIFinding.risk_level == level)
            result = await db.execute(stmt)
            counts[level] = result.scalar() or 0

        from sqlalchemy import false

        unresolved_stmt = select(func.count(AIFinding.id)).where(AIFinding.is_resolved == false())
        unresolved_result = await db.execute(unresolved_stmt)
        unresolved = unresolved_result.scalar() or 0

        return AIFindingSummary(
            total_findings=total,
            critical_count=counts["critical"],
            high_count=counts["high"],
            medium_count=counts["medium"],
            low_count=counts["low"],
            unresolved_count=unresolved,
        )

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Operation failed") from None


# ==================== CONTEXT & ANALYTICS ENDPOINTS ====================


@router.get("/context", response_model=ContextResponse)
async def get_user_context(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ContextResponse:
    """Get user context for AI personalization."""
    try:
        estate_gpt = EstateGPT(db)

        context = await estate_gpt.get_context(current_user.id, current_user)

        return ContextResponse(
            user_id=str(current_user.id),
            email=current_user.email,
            roles=context["roles"],
            is_verified=context["is_verified"],
            conversation_count=context["conversation_count"],
            last_conversation=context["last_conversation"],
        )

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Operation failed") from None


@router.get("/usage", response_model=AIUsageSummary)
async def get_usage_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AIUsageSummary:
    """Get AI platform usage summary (admin only)."""
    try:
        await verify_permission(current_user, "admin", db)

        from sqlalchemy import func, select

        from app.models.ai import AIConversation, AIFinding, AIMessage, AIUsageLog

        # Get counts
        conversations = await db.execute(select(func.count(AIConversation.id)))
        total_conversations = conversations.scalar() or 0

        messages = await db.execute(select(func.count(AIMessage.id)))
        total_messages = messages.scalar() or 0

        findings = await db.execute(select(func.count(AIFinding.id)))
        total_findings = findings.scalar() or 0

        usage = await db.execute(select(func.sum(AIUsageLog.total_tokens)))
        total_tokens = usage.scalar() or 0

        active_users = await db.execute(
            select(func.count(func.distinct(AIUsageLog.user_id)))
        )
        total_active_users = active_users.scalar() or 0

        cost_rows = await db.execute(
            select(func.sum(AIUsageLog.estimated_cost))
        )
        cost_val = cost_rows.scalar()
        total_cost = float(cost_val) if cost_val is not None else 0.0

        return AIUsageSummary(
            total_conversations=total_conversations,
            total_messages=total_messages,
            total_findings=total_findings,
            active_users=total_active_users,
            total_tokens_used=int(total_tokens),
            total_cost_usd=round(total_cost, 6),
            average_conversation_length=0,
        )

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Operation failed") from None
