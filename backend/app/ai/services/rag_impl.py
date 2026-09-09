"""
RAG (Retrieval-Augmented Generation) service with Chroma vector store.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, Optional

import structlog
from openai import AsyncOpenAI

from app.core.ai_config import openai_client
from app.core.config import settings

logger = structlog.get_logger()

DEFAULT_KNOWLEDGE = [
    {
        "id": "estate-contributions",
        "text": (
            "Estate Manager tracks monthly member contributions and service charges "
            "for Kenyan gated communities. Collections are monitored by arrears age, "
            "payment method (M-Pesa, bank transfer, cash), and member balance status."
        ),
        "metadata": {"category": "finance", "source": "system"},
    },
    {
        "id": "estate-governance",
        "text": (
            "Board governance includes quorum requirements, meeting minutes, resolutions, "
            "and voting records. Compliance covers Kenya Data Protection Act requirements "
            "for member personal data."
        ),
        "metadata": {"category": "governance", "source": "system"},
    },
    {
        "id": "estate-security",
        "text": (
            "Security operations include gate access logs, visitor registration, CCTV "
            "monitoring, patrol logs, and incident reporting for estate security teams."
        ),
        "metadata": {"category": "security", "source": "system"},
    },
    {
        "id": "estate-maintenance",
        "text": (
            "Maintenance management covers work orders, vendor assignments, asset tracking, "
            "and preventive maintenance schedules for estate infrastructure."
        ),
        "metadata": {"category": "maintenance", "source": "system"},
    },
]


class RAGImplementation:
    """RAG service with OpenAI embeddings and Chroma persistence."""

    def __init__(self) -> None:
        self.model = settings.OPENAI_MODEL
        self.embedding_model = settings.EMBEDDING_MODEL
        self.persist_dir = Path("./data/chroma_db")
        self._client: Optional[AsyncOpenAI] = None
        self._chroma = None
        self._collection = None
        self._seeded = False

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        return self._client

    def _get_collection(self):
        if self._collection is not None:
            return self._collection

        import chromadb

        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self._chroma = chromadb.PersistentClient(path=str(self.persist_dir))
        self._collection = self._chroma.get_or_create_collection(
            name="estate_documents",
            metadata={"hnsw:space": "cosine"},
        )
        return self._collection

    async def _embed(self, text: str) -> list[float]:
        return await openai_client.create_embedding(text)

    async def _ensure_seeded(self) -> None:
        if self._seeded:
            return

        collection = self._get_collection()
        if collection.count() == 0:
            for item in DEFAULT_KNOWLEDGE:
                text = item["text"]
                if isinstance(text, str):
                    embedding = await self._embed(text)
                    collection.add(
                        ids=[item["id"]],
                        embeddings=[embedding],
                        documents=[text],
                        metadatas=[item["metadata"]],
                    )
            logger.info("rag_seed_complete", documents=len(DEFAULT_KNOWLEDGE))

        self._seeded = True

    async def ingest(
        self,
        text: str,
        doc_id: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Add a document chunk to the vector store."""
        await self._ensure_seeded()
        embedding = await self._embed(text)
        collection = self._get_collection()
        collection.upsert(
            ids=[doc_id],
            embeddings=[embedding],
            documents=[text],
            metadatas=[metadata or {}],
        )
        return {"doc_id": doc_id, "indexed": True}

    async def ingest_document(
        self,
        title: str,
        content: str,
        category: str = "general",
        source: str = "upload",
    ) -> dict[str, Any]:
        """Ingest a full document, splitting into chunks when needed."""
        import hashlib
        import re
        from datetime import datetime

        base_id = hashlib.sha256(f"{title}-{datetime.utcnow().isoformat()}".encode()).hexdigest()[
            :12
        ]
        normalized = re.sub(r"\s+", " ", content.strip())
        if not normalized:
            raise ValueError("Document content cannot be empty")

        chunk_size = 1000
        chunks = [normalized[i : i + chunk_size] for i in range(0, len(normalized), chunk_size)]

        for index, chunk in enumerate(chunks):
            await self.ingest(
                chunk,
                f"{base_id}-chunk-{index}",
                {
                    "title": title,
                    "category": category,
                    "source": source,
                    "chunk_index": index,
                    "chunk_total": len(chunks),
                },
            )

        return {
            "doc_id": base_id,
            "title": title,
            "category": category,
            "chunks_indexed": len(chunks),
            "indexed": True,
        }

    async def list_documents(self) -> list[dict[str, Any]]:
        """List indexed knowledge documents grouped by base document id."""
        await self._ensure_seeded()
        collection = self._get_collection()
        if collection.count() == 0:
            return []

        data = collection.get(include=["documents", "metadatas"])
        grouped: dict[str, dict[str, Any]] = {}

        for doc_id, document, metadata in zip(
            data.get("ids", []),
            data.get("documents", []),
            data.get("metadatas", []),
        ):
            meta = metadata or {}
            base_id = doc_id.split("-chunk-")[0] if "-chunk-" in doc_id else doc_id
            entry = grouped.setdefault(
                base_id,
                {
                    "doc_id": base_id,
                    "title": meta.get("title", base_id),
                    "category": meta.get("category", "general"),
                    "source": meta.get("source", "system"),
                    "chunks": 0,
                    "preview": document[:160] if document else "",
                },
            )
            entry["chunks"] += 1
            if document and len(document) > len(entry.get("preview", "")):
                entry["preview"] = document[:160]

        return sorted(grouped.values(), key=lambda item: item["title"])

    async def retrieve(self, question: str, k: int = 5) -> tuple[list[str], list[dict[str, Any]]]:
        """Retrieve relevant document chunks for a query."""
        await self._ensure_seeded()
        collection = self._get_collection()
        count = collection.count()
        if count == 0:
            return [], []

        query_embedding = await self._embed(question)
        results = await asyncio.to_thread(
            collection.query,
            query_embeddings=[query_embedding],
            n_results=min(k, count),
        )

        documents = results.get("documents", [[]])[0] or []
        metadatas = results.get("metadatas", [[]])[0] or []
        sources = [{"content": doc, "metadata": meta} for doc, meta in zip(documents, metadatas)]
        return documents, sources

    async def query(
        self,
        question: str,
        context: Optional[str] = None,
        k: int = 5,
    ) -> dict[str, Any]:
        """Query knowledge base with retrieval-augmented generation."""
        try:
            documents, sources = await self.retrieve(question, k=k)
            retrieved_context = "\n\n".join(documents)

            system_prompt = (
                "You are EstateGPT, a helpful AI assistant for Estate Manager — "
                "an enterprise platform for Kenyan gated communities. "
                "Answer questions about estate management, finance, members, "
                "security, maintenance, and governance. Be concise and accurate. "
                "Use the provided context when relevant; say if information is not available."
            )

            user_parts = []
            if retrieved_context:
                user_parts.append(f"CONTEXT:\n{retrieved_context}")
            if context:
                user_parts.append(f"ADDITIONAL CONTEXT:\n{context}")
            user_parts.append(f"QUESTION:\n{question}")
            user_message = "\n\n".join(user_parts)

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                temperature=0.7,
                max_tokens=800,
            )

            answer = response.choices[0].message.content or ""
            confidence = 0.95 if documents else 0.75

            logger.info("rag_query_success", question=question, sources=len(sources))
            return {
                "response": answer,
                "confidence": confidence,
                "sources": sources,
            }
        except Exception as e:
            logger.error("rag_query_error", error=str(e))
            raise

    async def summarize(self, text: str, max_length: int = 500) -> str:
        """Summarize text using OpenAI."""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"Summarize the following text in {max_length} characters or less.",
                    },
                    {"role": "user", "content": text},
                ],
                temperature=0.5,
                max_tokens=max(100, int(max_length / 4)),
            )
            summary = response.choices[0].message.content or text[:max_length]
            logger.info("summarization_success")
            return summary
        except Exception as e:
            logger.error("summarization_error", error=str(e))
            raise


rag_service = RAGImplementation()
RAGService = RAGImplementation

__all__ = ["RAGImplementation", "RAGService", "rag_service"]
