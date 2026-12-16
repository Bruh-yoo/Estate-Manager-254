"""
EstateGPT - Main AI chat agent for estate management.
"""

import logging
from collections.abc import AsyncGenerator
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.services import rag_service
from app.ai.services.guardrails import inspect_user_prompt, sanitize_ai_output
from app.ai.services.rag_impl import scrub_pii
from app.core.ai_config import ai_settings, openai_client
from app.models.ai import AIConversation
from app.models.ai import AIMessage as DBMessage
from app.models.user import User
from app.schemas.ai import ChatResponse, ConversationResponse

logger = logging.getLogger(__name__)


class EstateGPT:
    """Main chat agent for estate management."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.system_prompt = """You are EstateGPT, an intelligent estate management assistant.

Your responsibilities:
1. Help members with property-related queries
2. Provide information about payments, contributions, and financial matters
3. Assist with maintenance requests and issue reporting
4. Answer questions about governance, meetings, and board decisions
5. Help with security and visitor management
6. Provide general estate information

Guidelines:
- Be professional and helpful
- Provide accurate information from estate records when available
- Escalate complex issues to appropriate staff
- Maintain confidentiality of sensitive information
- Be empathetic to member concerns
- Follow estate bylaws and policies

When you don't know something, say so clearly and suggest escalation."""

    async def chat(
        self,
        user_id: UUID,
        message: str,
        user: User,
        conversation_id: int | None = None,
        use_rag: bool = True,
    ) -> ChatResponse:
        """Process a chat message from user."""
        try:
            if conversation_id:
                conversation = await self._get_conversation(conversation_id, user_id)
            else:
                conversation = await self._create_conversation(user_id, user)

            safe_ok, safe_reason = inspect_user_prompt(message)
            if not safe_ok:
                raise ValueError(safe_reason or "Blocked by AI safety policy")

            context = await self._build_context(user, conversation)
            org_id = str(getattr(user, "estate_id", None) or user_id)

            if use_rag:
                rag_result = await rag_service.query(
                    question=message,
                    context=context,
                    organization_id=org_id,
                )
                response_text = rag_result.get("response", "")
            else:
                augmented_query = scrub_pii(self._build_prompt(message, user, context))
                response_text = await openai_client.chat_completion(
                    [
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": augmented_query},
                    ],
                    model=ai_settings.OPENAI_MODEL,
                )

            response_text = sanitize_ai_output(response_text)
            await self._store_exchange(conversation, message, response_text, user_id)
            logger.info("EstateGPT response for user %s", user_id)

            return ChatResponse(
                conversation_id=conversation.id,
                user_message=message,
                assistant_message=response_text,
                timestamp=datetime.utcnow(),
            )
        except Exception as e:
            logger.error("EstateGPT chat error: %s", e)
            raise

    async def stream_chat(
        self,
        user_id: UUID,
        message: str,
        user: User,
        conversation_id: int | None = None,
        use_rag: bool = True,
    ) -> AsyncGenerator[str, None]:
        """Stream chat response (falls back to full response chunks)."""
        response = await self.chat(
            user_id=user_id,
            message=message,
            user=user,
            conversation_id=conversation_id,
            use_rag=use_rag,
        )
        yield response.assistant_message

    async def get_context(self, user_id: UUID, user: User) -> dict[str, Any]:
        """Get user context for personalization."""
        # user.roles is a list of UserRole objects, need to access r.role.name
        roles = [r.role.name for r in user.roles] if user.roles else ["member"]
        return {
            "user_id": str(user_id),
            "email": user.email,
            "roles": roles,
            "is_verified": user.is_verified,
            "conversation_count": await self._count_conversations(user_id),
            "last_conversation": await self._get_last_conversation(user_id),
        }

    async def list_conversations(
        self, user_id: UUID, skip: int = 0, limit: int = 20
    ) -> tuple[list[ConversationResponse], int]:
        """List user conversations."""
        try:
            from sqlalchemy import func, select

            count_stmt = select(func.count(AIConversation.id)).where(
                AIConversation.user_id == user_id
            )
            total = (await self.db.execute(count_stmt)).scalar() or 0

            stmt = (
                select(AIConversation)
                .where(AIConversation.user_id == user_id)
                .order_by(AIConversation.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            conversations = (await self.db.execute(stmt)).scalars().all()

            responses = [
                ConversationResponse(
                    id=c.id,
                    title=c.title,
                    message_count=len(c.messages) if c.messages else 0,
                    created_at=c.created_at,
                    updated_at=c.updated_at,
                )
                for c in conversations
            ]
            return responses, total
        except Exception as e:
            logger.error("Error listing conversations: %s", e)
            return [], 0

    async def clear_context(self, user_id: UUID) -> bool:
        """Clear conversation context for user."""
        logger.info("Cleared context for user %s", user_id)
        return True

    def _build_prompt(self, message: str, user: User, context: str) -> str:
        # user.roles is a list of UserRole objects, need to access r.role.name
        roles = ", ".join(r.role.name for r in user.roles) if user.roles else "Member"
        return (
            f"USER CONTEXT:\n"
            f"- Name: {user.email}\n"
            f"- Role: {roles}\n"
            f"- {context}\n\n"
            f"USER MESSAGE: {message}"
        )

    async def _get_conversation(self, conversation_id: int, user_id: UUID) -> AIConversation:
        from sqlalchemy import select

        stmt = (
            select(AIConversation)
            .where(AIConversation.id == conversation_id)
            .where(AIConversation.user_id == user_id)
        )
        conversation = (await self.db.execute(stmt)).scalar_one_or_none()
        if not conversation:
            raise ValueError(f"Conversation {conversation_id} not found")
        return conversation

    async def _create_conversation(self, user_id: UUID, user: User) -> AIConversation:
        title = f"Conversation with {user.email} - {datetime.utcnow().isoformat()}"
        conversation = AIConversation(user_id=user_id, title=title)
        self.db.add(conversation)
        await self.db.flush()
        await self.db.refresh(conversation)
        return conversation

    async def _store_exchange(
        self,
        conversation: AIConversation,
        user_message: str,
        assistant_message: str,
        user_id: UUID,
    ) -> None:
        self.db.add(DBMessage(conversation_id=conversation.id, role="user", content=user_message))
        self.db.add(
            DBMessage(
                conversation_id=conversation.id,
                role="assistant",
                content=assistant_message,
            )
        )
        conversation.updated_at = datetime.utcnow()
        await self.db.flush()

    async def _build_context(self, user: User, conversation: AIConversation) -> str:
        context_parts = []
        # user.roles is a list of UserRole objects, need to access r.role.name
        if user.roles:
            roles = [r.role.name for r in user.roles]
            if "board" in roles:
                context_parts.append("- User is a board member")
            if "finance" in roles:
                context_parts.append("- User has finance responsibilities")
            if "security" in roles:
                context_parts.append("- User has security responsibilities")

        if conversation.messages:
            context_parts.append(
                f"- Recent conversation context: {min(len(conversation.messages), 3)} messages"
            )
        return "\n".join(context_parts) if context_parts else "- Standard member"

    async def _count_conversations(self, user_id: UUID) -> int:
        from sqlalchemy import func, select

        stmt = select(func.count(AIConversation.id)).where(AIConversation.user_id == user_id)
        return (await self.db.execute(stmt)).scalar() or 0

    async def _get_last_conversation(self, user_id: UUID) -> datetime | None:
        from sqlalchemy import desc, select

        stmt = (
            select(AIConversation.updated_at)
            .where(AIConversation.user_id == user_id)
            .order_by(desc(AIConversation.updated_at))
            .limit(1)
        )
        return (await self.db.execute(stmt)).scalar()
