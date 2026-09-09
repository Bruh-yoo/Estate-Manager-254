"""
AI Platform Foundation - LLM integration, RAG system, prompt templating.

Module: ai/services/llm_client.py
Purpose: Core LLM client for OpenAI/LangChain integration
Features:
  - OpenAI API integration via LangChain
  - Streaming responses
  - Token counting
  - Error handling & retries
  - Temperature & parameter control
"""

import asyncio
import logging
from typing import TYPE_CHECKING, Any, AsyncGenerator, Dict, List, Optional, Union, cast

import openai
from pydantic import SecretStr

# Import LangChain classes - use TYPE_CHECKING to avoid runtime conflicts
if TYPE_CHECKING:
    from langchain_openai import ChatOpenAI, OpenAIEmbeddings
    from langchain_openai.embeddings.base import OpenAIEmbeddings as OpenAIEmbeddingsType
else:
    try:
        from langchain_openai import ChatOpenAI, OpenAIEmbeddings
        from langchain_openai.embeddings.base import OpenAIEmbeddings as OpenAIEmbeddingsType
    except ImportError:  # pragma: no cover - legacy fallback
        from langchain_community.chat_models import ChatOpenAI as ChatOpenAICompat
        from langchain_community.embeddings import OpenAIEmbeddings as OpenAIEmbeddingsCompat

        ChatOpenAI = ChatOpenAICompat
        OpenAIEmbeddings = OpenAIEmbeddingsCompat
        OpenAIEmbeddingsType = OpenAIEmbeddingsCompat

# Re-export with cleaner names
LangChainOpenAIChatOpenAI = ChatOpenAI
LangChainOpenAIEmbeddings = OpenAIEmbeddings

# Import LangChain message types - handle both new and legacy locations
try:
    from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
except ImportError:
    from langchain.schema import AIMessage, BaseMessage, HumanMessage  # type: ignore[no-redef]

# Import document loaders and vector stores
try:
    from langchain_community.document_loaders import TextLoader
    from langchain_community.vectorstores import Chroma as ChromaType
except ImportError:
    from langchain.document_loaders import TextLoader  # type: ignore[no-redef]
    from langchain.vectorstores import Chroma as ChromaType  # type: ignore[no-redef]

# Import text splitter
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from langchain.text_splitter import (
        RecursiveCharacterTextSplitter as LegacyTextSplitter,  # type: ignore[no-redef, misc]
    )

    RecursiveCharacterTextSplitter = LegacyTextSplitter  # type: ignore[assignment, misc]

logger = logging.getLogger(__name__)


class LLMClient:
    """OpenAI/LangChain client for estate management AI."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4",
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ):
        """Initialize LLM client."""
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

        # Initialize OpenAI
        openai.api_key = api_key

        # Initialize LangChain models - use SecretStr for api_key parameter
        # Note: LangChain uses 'max_tokens' as an alias but the signature may vary
        self.chat_model = LangChainOpenAIChatOpenAI(
            model=model,
            temperature=temperature,
            api_key=SecretStr(api_key),
        )

        self.embeddings = LangChainOpenAIEmbeddings(api_key=SecretStr(api_key))

        # Conversation history for context
        self.conversation_history: Dict[str, List[BaseMessage]] = {}

    async def query(self, prompt: str, user_id: Optional[str] = None) -> str:
        """
        Execute a synchronous query against LLM.

        Args:
            prompt: User query/prompt
            user_id: Optional user ID for conversation tracking

        Returns:
            LLM response text
        """
        try:
            history = self.conversation_history.get(user_id or "default", [])
            history.append(HumanMessage(content=prompt))

            response = await asyncio.to_thread(self.chat_model.invoke, history)
            # response.content can be str | list[str | dict], normalize to str
            response_text = (
                response.content if isinstance(response.content, str) else str(response.content)
            )
            history.append(AIMessage(content=response_text))

            # Update history
            if user_id:
                self.conversation_history[user_id] = history

            logger.info(f"LLM query completed for user {user_id}")
            return response_text

        except openai.RateLimitError:
            logger.warning("OpenAI rate limit hit, retrying...")
            await asyncio.sleep(2)
            return await self.query(prompt, user_id)
        except Exception as e:
            logger.error(f"LLM query error: {e}")
            raise

    async def stream(self, prompt: str, user_id: Optional[str] = None) -> AsyncGenerator[str, None]:
        """
        Stream LLM response token by token.

        Args:
            prompt: User query/prompt
            user_id: Optional user ID for conversation tracking

        Yields:
            Response tokens as they arrive
        """
        try:
            history = self.conversation_history.get(user_id or "default", [])
            history.append(HumanMessage(content=prompt))

            streaming_model = LangChainOpenAIChatOpenAI(
                model=self.model,
                temperature=self.temperature,
                streaming=True,
                api_key=SecretStr(self.api_key),
            )

            full_response = ""
            async for chunk in streaming_model.astream(history):
                token = chunk.content if hasattr(chunk, "content") else str(chunk)
                # Ensure token is a string (not list)
                token_str = token if isinstance(token, str) else str(token)
                if token_str:
                    full_response += token_str
                    yield token_str

            history.append(AIMessage(content=full_response))
            if user_id:
                self.conversation_history[user_id] = history

            logger.info(f"LLM stream completed for user {user_id}")

        except Exception as e:
            logger.error(f"LLM stream error: {e}")
            raise

    def get_conversation_history(self, user_id: str) -> List[Dict[str, str]]:
        """Get conversation history for user."""
        history = self.conversation_history.get(user_id, [])
        return [
            {
                "role": "user" if isinstance(msg, HumanMessage) else "assistant",
                "content": msg.content if isinstance(msg.content, str) else str(msg.content),
            }
            for msg in history
        ]

    def clear_conversation(self, user_id: str) -> None:
        """Clear conversation history."""
        if user_id in self.conversation_history:
            del self.conversation_history[user_id]
            logger.info(f"Cleared conversation for user {user_id}")

    async def count_tokens(self, text: str) -> int:
        """Count tokens in text."""
        import tiktoken

        encoding = tiktoken.encoding_for_model(self.model)
        return len(encoding.encode(text))


class RAGSystem:
    """Retrieval-Augmented Generation for estate management."""

    def __init__(
        self,
        embeddings_model: LangChainOpenAIEmbeddings,
        persist_directory: str = "./data/chroma_db",
    ):
        """Initialize RAG system."""
        self.embeddings = embeddings_model
        self.persist_directory = persist_directory
        self.vectorstore: Optional[ChromaType] = None
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
        )

    async def ingest_document(self, doc_path: str) -> int:
        """
        Ingest a document into the vector store.

        Args:
            doc_path: Path to document file

        Returns:
            Number of documents ingested
        """
        try:
            loader = TextLoader(doc_path)
            documents = await asyncio.to_thread(loader.load)

            # Split documents
            chunks = self.text_splitter.split_documents(documents)

            # Initialize or update vectorstore
            if self.vectorstore is None:
                self.vectorstore = await asyncio.to_thread(
                    ChromaType.from_documents,
                    documents=chunks,
                    embedding=self.embeddings,
                    persist_directory=self.persist_directory,
                )
            else:
                self.vectorstore.add_documents(chunks)

            logger.info(f"Ingested {len(chunks)} chunks from {doc_path}")
            return len(chunks)

        except Exception as e:
            logger.error(f"Document ingestion error: {e}")
            raise

    async def retrieve_context(self, query: str, k: int = 5) -> List[str]:
        """
        Retrieve relevant context from vectorstore.

        Args:
            query: Query text
            k: Number of results to retrieve

        Returns:
            List of relevant document chunks
        """
        try:
            if self.vectorstore is None:
                # Load existing vectorstore
                self.vectorstore = await asyncio.to_thread(
                    ChromaType,
                    persist_directory=self.persist_directory,
                    embedding_function=self.embeddings,
                )

            # Retrieve documents
            results = await asyncio.to_thread(
                self.vectorstore.similarity_search,
                query=query,
                k=k,
            )

            # Extract text
            context = [doc.page_content for doc in results]
            logger.info(f"Retrieved {len(context)} context chunks for query")
            return context

        except Exception as e:
            logger.error(f"Context retrieval error: {e}")
            return []

    async def augment_prompt(self, query: str, context: Optional[List[str]] = None) -> str:
        """
        Augment user query with context.

        Args:
            query: Original query
            context: Retrieved context (retrieved if None)

        Returns:
            Augmented prompt with context
        """
        if context is None:
            context = await self.retrieve_context(query)

        context_text = "\n".join([f"- {c}" for c in context])

        augmented = f"""Use the following context to answer the question:

CONTEXT:
{context_text}

QUESTION:
{query}

Please provide a comprehensive answer based on the context above."""

        return augmented


class PromptTemplateEngine:
    """Dynamic prompt template rendering for estate management."""

    def __init__(self):
        """Initialize template engine."""
        self.templates = {
            "member_inquiry": """You are an estate management assistant.
A member has a question about their property:

Member: {member_name}
Property: {property_id}
Question: {question}

Provide a helpful, professional response.""",
            "payment_issue": """You are helping resolve a payment issue.

Member: {member_name}
Amount Due: {amount}
Due Date: {due_date}
Issue: {issue}

Help resolve this payment issue professionally.""",
            "maintenance_request": """You are assisting with a maintenance request.

Property: {property_id}
Issue Type: {issue_type}
Description: {description}
Priority: {priority}

Provide guidance on next steps.""",
            "governance": """You are assisting with board governance matters.

Topic: {topic}
Current Situation: {situation}
Question: {question}

Provide authoritative guidance based on estate bylaws.""",
            "security": """You are handling a security concern.

Incident Type: {incident_type}
Location: {location}
Description: {description}

Provide immediate guidance.""",
        }

    async def render(self, template_name: str, **kwargs) -> str:
        """
        Render a prompt template.

        Args:
            template_name: Name of template to use
            **kwargs: Template variables

        Returns:
            Rendered prompt
        """
        if template_name not in self.templates:
            raise ValueError(f"Unknown template: {template_name}")

        template = self.templates[template_name]
        try:
            result = template.format(**kwargs)
            return cast(str, result)
        except KeyError as e:
            logger.error(f"Missing template variable: {e}")
            raise


class AIClient:
    """High-level AI client combining LLM, RAG, and templates."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4",
        temperature: float = 0.7,
        persist_directory: str = "./data/chroma_db",
    ):
        """Initialize AI client."""
        self.llm = LLMClient(api_key, model, temperature)
        self.embeddings = LangChainOpenAIEmbeddings(api_key=SecretStr(api_key))
        self.rag = RAGSystem(self.embeddings, persist_directory)
        self.templates = PromptTemplateEngine()

    async def query_with_context(
        self, query: str, user_id: Optional[str] = None, use_rag: bool = True
    ) -> str:
        """Query with optional RAG context."""
        if use_rag:
            augmented_query = await self.rag.augment_prompt(query)
        else:
            augmented_query = query

        return await self.llm.query(augmented_query, user_id)

    async def stream_with_context(
        self, query: str, user_id: Optional[str] = None, use_rag: bool = True
    ) -> AsyncGenerator[str, None]:
        """Stream query with optional RAG context."""
        if use_rag:
            augmented_query = await self.rag.augment_prompt(query)
        else:
            augmented_query = query

        async for chunk in self.llm.stream(augmented_query, user_id):
            yield chunk

    async def query_with_template(
        self, template_name: str, user_id: Optional[str] = None, **kwargs
    ) -> str:
        """Query using template rendering."""
        prompt = await self.templates.render(template_name, **kwargs)
        return await self.llm.query(prompt, user_id)
