"""
EstateGPT - Main AI chat agent for estate management.

Module: ai/agents/estate_gpt.py
Purpose: Primary AI assistant for estate members and staff
Features:
  - Multi-turn conversations
  - Member/staff context awareness
  - Property-specific assistance
  - Multi-language support (future)
  - Audit logging
"""

import logging
from datetime import datetime
from typing import AsyncGenerator, Optional, Dict, Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.ai import AIConversation, AIMessage as DBMessage, AIFinding
from app.services.ai import AIClient
from app.schemas.ai import (
    ChatRequest,
    ChatResponse,
    ConversationResponse,
    ConversationMessage,
)

logger = logging.getLogger(__name__)


class EstateGPT:
    """Main chat agent for estate management."""

    def __init__(self, ai_client: AIClient, db: AsyncSession):
        """Initialize EstateGPT agent."""
        self.ai = ai_client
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
        conversation_id: Optional[int] = None,
    ) -> ChatResponse:
        """
        Process a chat message from user.
        
        Args:
            user_id: User ID
            message: User message
            user: User object with context
            conversation_id: Optional existing conversation
            
        Returns:
            ChatResponse with AI response
        """
        try:
            # Get or create conversation
            if conversation_id:
                conversation = await self._get_conversation(conversation_id)
            else:
                conversation = await self._create_conversation(user_id, user)
            
            # Build context from conversation history
            context = await self._build_context(user, conversation)
            
            # Build augmented query
            augmented_query = f"""{self.system_prompt}

USER CONTEXT:
- Name: {user.email}
- Role: {', '.join([r.name for r in user.roles]) if user.roles else 'Member'}
- {context}

USER MESSAGE: {message}"""
            
            # Get AI response
            response_text = await self.ai.llm.query(augmented_query, str(user_id))
            
            # Store message and response
            await self._store_exchange(
                conversation,
                message,
                response_text,
                user_id,
            )
            
            # Log interaction
            logger.info(f"EstateGPT response for user {user_id}")
            
            return ChatResponse(
                conversation_id=conversation.id,
                user_message=message,
                assistant_message=response_text,
                timestamp=datetime.utcnow(),
            )
            
        except Exception as e:
            logger.error(f"EstateGPT chat error: {e}")
            raise

    async def stream_chat(
        self,
        user_id: UUID,
        message: str,
        user: User,
        conversation_id: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        """
        Stream chat response token by token.
        
        Args:
            user_id: User ID
            message: User message
            user: User object with context
            conversation_id: Optional existing conversation
            
        Yields:
            Response tokens
        """
        try:
            # Get or create conversation
            if conversation_id:
                conversation = await self._get_conversation(conversation_id)
            else:
                conversation = await self._create_conversation(user_id, user)
            
            # Build context
            context = await self._build_context(user, conversation)
            
            # Build augmented query
            augmented_query = f"""{self.system_prompt}

USER CONTEXT:
- Name: {user.email}
- Role: {', '.join([r.name for r in user.roles]) if user.roles else 'Member'}
- {context}

USER MESSAGE: {message}"""
            
            # Stream response
            full_response = ""
            async for chunk in self.ai.llm.stream(augmented_query, str(user_id)):
                full_response += chunk
                yield chunk
            
            # Store exchange
            await self._store_exchange(
                conversation,
                message,
                full_response,
                user_id,
            )
            
            logger.info(f"EstateGPT stream completed for user {user_id}")
            
        except Exception as e:
            logger.error(f"EstateGPT stream error: {e}")
            raise

    async def get_context(self, user_id: UUID, user: User) -> Dict[str, Any]:
        """
        Get user context for personalization.
        
        Args:
            user_id: User ID
            user: User object
            
        Returns:
            Context dictionary
        """
        context = {
            "user_id": str(user_id),
            "email": user.email,
            "roles": [r.name for r in user.roles] if user.roles else ["member"],
            "is_verified": user.is_verified,
            "conversation_count": await self._count_conversations(user_id),
            "last_conversation": await self._get_last_conversation(user_id),
        }
        return context

    async def list_conversations(
        self, user_id: UUID, skip: int = 0, limit: int = 20
    ) -> tuple[list[ConversationResponse], int]:
        """
        List user conversations.
        
        Args:
            user_id: User ID
            skip: Pagination offset
            limit: Pagination limit
            
        Returns:
            List of conversations and total count
        """
        try:
            from sqlalchemy import select, func
            
            # Count
            count_stmt = select(func.count(AIConversation.id)).where(
                AIConversation.user_id == user_id
            )
            count_result = await self.db.execute(count_stmt)
            total = count_result.scalar()
            
            # List
            stmt = (
                select(AIConversation)
                .where(AIConversation.user_id == user_id)
                .order_by(AIConversation.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            result = await self.db.execute(stmt)
            conversations = result.scalars().all()
            
            # Convert to response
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
            logger.error(f"Error listing conversations: {e}")
            return [], 0

    async def clear_context(self, user_id: UUID) -> bool:
        """
        Clear conversation context for user.
        
        Args:
            user_id: User ID
            
        Returns:
            Success status
        """
        try:
            self.ai.llm.clear_conversation(str(user_id))
            logger.info(f"Cleared context for user {user_id}")
            return True
        except Exception as e:
            logger.error(f"Error clearing context: {e}")
            return False

    # ==================== PRIVATE METHODS ====================

    async def _get_conversation(self, conversation_id: int) -> AIConversation:
        """Get conversation by ID."""
        from sqlalchemy import select
        
        stmt = select(AIConversation).where(AIConversation.id == conversation_id)
        result = await self.db.execute(stmt)
        conversation = result.scalar_one_or_none()
        
        if not conversation:
            raise ValueError(f"Conversation {conversation_id} not found")
        
        return conversation

    async def _create_conversation(self, user_id: UUID, user: User) -> AIConversation:
        """Create new conversation."""
        title = f"Conversation with {user.email} - {datetime.utcnow().isoformat()}"
        conversation = AIConversation(
            user_id=user_id,
            title=title,
        )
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
        """Store message exchange."""
        # User message
        user_msg = DBMessage(
            conversation_id=conversation.id,
            role="user",
            content=user_message,
        )
        self.db.add(user_msg)
        
        # Assistant message
        assistant_msg = DBMessage(
            conversation_id=conversation.id,
            role="assistant",
            content=assistant_message,
        )
        self.db.add(assistant_msg)
        
        # Update conversation
        conversation.updated_at = datetime.utcnow()
        
        await self.db.flush()

    async def _build_context(
        self, user: User, conversation: AIConversation
    ) -> str:
        """Build context string from user and conversation."""
        context_parts = []
        
        # User role context
        if user.roles:
            roles = [r.name for r in user.roles]
            if "board" in roles:
                context_parts.append("- User is a board member")
            if "finance" in roles:
                context_parts.append("- User has finance responsibilities")
            if "security" in roles:
                context_parts.append("- User has security responsibilities")
        
        # Recent messages context
        if conversation.messages and len(conversation.messages) > 0:
            recent = conversation.messages[-3:]  # Last 3 messages
            context_parts.append(f"- Recent conversation context: {len(recent)} messages")
        
        return "\n".join(context_parts) if context_parts else "- Standard member"

    async def _count_conversations(self, user_id: UUID) -> int:
        """Count user conversations."""
        from sqlalchemy import select, func
        
        stmt = select(func.count(AIConversation.id)).where(
            AIConversation.user_id == user_id
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    async def _get_last_conversation(self, user_id: UUID) -> Optional[datetime]:
        """Get last conversation timestamp."""
        from sqlalchemy import select, desc
        
        stmt = (
            select(AIConversation.updated_at)
            .where(AIConversation.user_id == user_id)
            .order_by(desc(AIConversation.updated_at))
            .limit(1)
        )
        result = await self.db.execute(stmt)
        return result.scalar()
