"""
RAG (Retrieval-Augmented Generation) service for Estate Manager.

This module provides document intelligence and knowledge base querying
capabilities using vector embeddings.
"""

from typing import Any, Optional

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.docstore.document import Document

from backend.app.core.ai_config import openai_client, ai_settings


class RAGService:
    """
    Retrieval-Augmented Generation service.
    
    Provides document indexing, similarity search, and question answering
    capabilities using vector embeddings.
    """
    
    def __init__(self, vector_store_url: str = "http://localhost:8080"):
        self.vector_store_url = vector_store_url
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )
        self._vector_store = None
    
    def _get_vector_store(self):
        """Get or initialize the vector store."""
        if not self._vector_store:
            try:
                import weaviate
                self._vector_store = weaviate.Client(
                    url=self.vector_store_url,
                )
            except Exception:
                # Fallback to mock for development
                self._vector_store = None
        return self._vector_store
    
    def chunk_document(self, text: str, metadata: Optional[dict[str, Any]] = None) -> list[Document]:
        """
        Split a document into chunks for indexing.
        
        Args:
            text: Full document text
            metadata: Optional metadata to attach to each chunk
            
        Returns:
            List of Document objects with chunks
        """
        chunks = self.text_splitter.split_text(text)
        documents = [
            Document(page_content=chunk, metadata=metadata or {})
            for chunk in chunks
        ]
        return documents
    
    async def index_document(
        self,
        text: str,
        document_id: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> bool:
        """
        Index a document in the vector store.
        
        Args:
            text: Document text to index
            document_id: Unique identifier for the document
            metadata: Optional metadata to store with the document
            
        Returns:
            True if indexing successful
        """
        documents = self.chunk_document(text, metadata)
        
        # Create embeddings for each chunk
        for doc in documents:
            embedding = await openai_client.create_embedding(doc.page_content)
            # In production, store in vector database
            # This is a skeleton implementation
        
        return True
    
    async def query(
        self,
        question: str,
        context: Optional[str] = None,
        k: int = 5,
    ) -> str:
        """
        Query the knowledge base and generate an answer.
        
        Args:
            question: User's question
            context: Optional additional context
            k: Number of similar documents to retrieve
            
        Returns:
            Generated answer
        """
        # Create embedding for the question
        query_embedding = await openai_client.create_embedding(question)
        
        # In production, retrieve similar documents from vector store
        # retrieved_docs = self._vector_store.similarity_search(query_embedding, k=k)
        
        # Build system prompt
        system_prompt = """You are EstateGPT, an AI assistant for Estate Manager.
        You help gated community administrators manage their estates efficiently.
        Answer questions based on the provided context and your knowledge."""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ]
        
        if context:
            messages.insert(1, {"role": "system", "content": f"Context: {context}"})
        
        return await openai_client.chat_completion(messages)
    
    async def summarize(
        self,
        text: str,
        max_length: int = 500,
    ) -> str:
        """
        Summarize a document or text.
        
        Args:
            text: Text to summarize
            max_length: Maximum length of summary
            
        Returns:
            Generated summary
        """
        system_prompt = f"""Summarize the following text in {max_length} words or less.
        Focus on key points and actionable information."""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text},
        ]
        
        return await openai_client.chat_completion(
            messages=messages,
            max_tokens=max_length,
        )


# Global RAG service instance
rag_service = RAGService()


__all__ = ["RAGService", "rag_service"]