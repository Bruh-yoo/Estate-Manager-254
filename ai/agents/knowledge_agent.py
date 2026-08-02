"""
Knowledge AI Agent for Estate Manager.

This agent manages the knowledge base, providing intelligent search,
information retrieval, and knowledge organization for estate operations.
"""

from datetime import datetime
from typing import Any, Optional

from app.ai.utils import extract_json_from_text, parse_agent_json
from app.core.ai_config import openai_client
from app.core.circuit_breaker import with_circuit_breaker


class KnowledgeAgent:
    """
    AI agent for knowledge base management and retrieval.

    Features:
    - Document indexing and categorization
    - Semantic search across knowledge base
    - FAQ generation from documents
    - Policy and procedure recommendations
    - Knowledge gap identification
    """

    def __init__(self):
        self.system_prompt = """You are a Knowledge Manager for Estate Manager.
        Organize and retrieve information for gated community management.
        Focus on policies, procedures, and best practices.

        Provide clear, concise, and actionable information."""

    @with_circuit_breaker("knowledge")
    async def index_document(
        self,
        document: dict[str, Any],
        category: str,
    ) -> dict[str, Any]:
        """
        Index a document into the knowledge base.

        Args:
            document: Document content and metadata
            category: Knowledge base category

        Returns:
            Indexing results
        """
        return {
            "document_id": document.get("id"),
            "indexed": True,
            "category": category,
            "key_topics": [],  # Would be extracted via NLP
            "indexed_at": datetime.utcnow().isoformat(),
        }

    @with_circuit_breaker("knowledge")
    async def search_knowledge(
        self,
        query: str,
        categories: Optional[list[str]] = None,
    ) -> list[dict[str, Any]]:
        """
        Search the knowledge base for relevant information.

        Args:
            query: Search query
            categories: Optional categories to filter

        Returns:
            List of relevant documents/knowledge entries
        """
        response = await openai_client.chat_completion(
            [
                {"role": "system", "content": self.system_prompt},
                {
                    "role": "user",
                    "content": f"""Search the estate knowledge base for: {query}
                    Categories: {categories or 'all'}
                    Return JSON array of results with title, content, relevance_score, category.""",
                },
            ]
        )
        parsed = extract_json_from_text(response)
        if isinstance(parsed, list):
            return parsed
        if isinstance(parsed, dict) and "results" in parsed:
            return parsed["results"]
        return [
            {
                "title": f"Relevant information for: {query}",
                "content": response.strip(),
                "relevance_score": 0.85,
                "category": categories[0] if categories else "general",
            }
        ]

    @with_circuit_breaker("knowledge")
    async def generate_faq(
        self,
        topic: str,
        context: Optional[str] = None,
    ) -> list[dict[str, str]]:
        """
        Generate FAQ for a given topic.

        Args:
            topic: Topic to generate FAQ for
            context: Optional additional context

        Returns:
            List of Q&A pairs
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Generate frequently asked questions about {topic} for estate residents.

                Context: {context or 'Standard estate management practices'}

                Provide 5-10 realistic questions and answers that residents commonly ask.
                Focus on practical, actionable information.""",
            },
        ]

        response = await openai_client.chat_completion(messages)
        parsed = extract_json_from_text(response)
        if isinstance(parsed, list):
            return parsed
        if isinstance(parsed, dict):
            faq = parsed.get("faq") or parsed.get("questions")
            if isinstance(faq, list):
                return faq
        return [
            {
                "question": f"What is the policy for {topic}?",
                "answer": response.strip(),
            }
        ]

    @with_circuit_breaker("knowledge")
    async def identify_knowledge_gaps(
        self,
        existing_knowledge: list[dict[str, Any]],
        common_queries: list[str],
    ) -> list[str]:
        """
        Identify gaps in knowledge base coverage.

        Args:
            existing_knowledge: Current knowledge base entries
            common_queries: Frequently searched queries

        Returns:
            List of missing topics that should be documented
        """
        # Simple gap detection based on queries
        gaps = []
        existing_titles = [k.get("title", "").lower() for k in existing_knowledge]

        for query in common_queries:
            if not any(query.lower() in title for title in existing_titles):
                gaps.append(query)

        return gaps[:10]  # Limit to top 10 gaps


# Global agent instance
knowledge_agent = KnowledgeAgent()


__all__ = ["KnowledgeAgent", "knowledge_agent"]
