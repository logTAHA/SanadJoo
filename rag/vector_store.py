"""Vector DB utilities using ChromaDB."""

import os
from typing import List, Dict, Any

from chromadb import HttpClient
from chromadb.config import Settings
from chromadb.api.models.Collection import Collection

from rag.chunking import Chunk
from rag.embeddings import OpenRouterEmbeddings


class VectorStoreError(Exception):
    """Raised when vector store operations fail."""


class ChromaVectorStore:
    """Manages document chunks in ChromaDB."""

    COLLECTION_NAME = "sanadjoo_documents"

    def __init__(self, host: str | None = None, port: int | None = None):
        self.host = host or os.environ.get("CHROMA_HOST", "127.0.0.1")
        try:
            port_str = port or os.environ.get("CHROMA_PORT", "8001")
            self.port = int(port_str)
        except ValueError:
            self.port = 8001

        self.client = HttpClient(
            host=self.host,
            port=self.port,
            settings=Settings(allow_reset=True)
        )
        self.embeddings = OpenRouterEmbeddings()

    def _get_or_create_collection(self) -> Collection:
        """Get the collection, creating it if it doesn't exist."""
        return self.client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )

    def store_chunks(self, document_id: int, chunks: List[Chunk]) -> None:
        """
        Store a list of chunks for a specific document in the vector store.
        If chunks for this document already exist, they should ideally be updated or deleted first,
        but for initial insertion we'll just add them.
        """
        if not chunks:
            return

        collection = self._get_or_create_collection()

        # Prepare data for Chroma
        ids = []
        texts = []
        metadatas = []

        for chunk in chunks:
            ids.append(chunk.id)
            texts.append(chunk.text)
            
            # Build metadata
            metadata = {
                "document_id": document_id,
                "is_parent": chunk.is_parent,
            }
            if chunk.parent_id:
                metadata["parent_id"] = chunk.parent_id
                
            metadatas.append(metadata)

        # Generate embeddings
        # We process embeddings in batches if it's too large, but for now LangChain handles it,
        # or we just pass texts to embed_documents directly.
        try:
            vectors = self.embeddings.embed_documents(texts)
        except Exception as e:
            raise VectorStoreError(f"Failed to generate embeddings: {e}")

        # Add to Chroma
        try:
            collection.add(
                ids=ids,
                documents=texts,
                embeddings=vectors,
                metadatas=metadatas
            )
        except Exception as e:
            raise VectorStoreError(f"Failed to store vectors in ChromaDB: {e}")
