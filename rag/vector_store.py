"""Vector DB utilities using ChromaDB."""

import logging
import os
from typing import List, Dict, Any

from chromadb import HttpClient
from chromadb.config import Settings
from chromadb.api.models.Collection import Collection

from rag.chunking import Chunk
from rag.embeddings import OpenRouterEmbeddings

logger = logging.getLogger(__name__)


class VectorStoreError(Exception):
    """Raised when vector store operations fail."""


class ChromaVectorStore:
    """Manages document chunks in ChromaDB."""

    COLLECTION_NAME = "sanadjoo_documents"

    def __init__(self, host: str | None = None, port: int | None = None):
        self.host = host or os.environ.get("CHROMA_HOST", "chromadb")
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

    def search_chunks(
        self, 
        query: str, 
        k: int = 5,
        document_ids: List[int] | None = None
    ) -> List[Dict[str, Any]]:
        """
        Search for the top-K chunks closest to the query (always returns up to k).
        Filters to only search children or orphan chunks (is_parent=False).
        """
        collection = self._get_or_create_collection()
        
        try:
            query_vector = self.embeddings.embed_query(query)
        except Exception as e:
            raise VectorStoreError(f"Failed to generate query embedding: {e}")
            
        where_filter: Dict[str, Any] = {"is_parent": False}
        
        if document_ids:
            if len(document_ids) == 1:
                where_filter = {
                    "$and": [
                        {"is_parent": False},
                        {"document_id": document_ids[0]}
                    ]
                }
            else:
                where_filter = {
                    "$and": [
                        {"is_parent": False},
                        {"document_id": {"$in": document_ids}}
                    ]
                }

        try:
            results = collection.query(
                query_embeddings=[query_vector],
                n_results=k,
                where=where_filter,
                include=["documents", "metadatas", "distances"]
            )
        except Exception as e:
            raise VectorStoreError(f"Failed to query ChromaDB: {e}")
            
        if not results or not results["ids"] or not results["ids"][0]:
            logger.warning("ChromaDB returned no results for query.")
            return []

        # Log raw distances before filtering
        raw_distances = results["distances"][0]
        logger.info(
            "ChromaDB returned %d results. Distances: %s",
            len(raw_distances), raw_distances
        )

        parsed_results = []
        for i in range(len(results["ids"][0])):
            parsed_results.append({
                "id": results["ids"][0][i],
                "text": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "distance": results["distances"][0][i]
            })

        return parsed_results

    def get_chunks_by_ids(self, chunk_ids: List[str]) -> List[Dict[str, Any]]:
        """Fetch specific chunks by their IDs (used to fetch parent chunks)."""
        if not chunk_ids:
            return []
            
        collection = self._get_or_create_collection()
        try:
            results = collection.get(
                ids=chunk_ids,
                include=["documents", "metadatas"]
            )
        except Exception as e:
            raise VectorStoreError(f"Failed to fetch chunks from ChromaDB: {e}")
            
        if not results or not results["ids"]:
            return []
            
        parsed_results = []
        for i in range(len(results["ids"])):
            parsed_results.append({
                "id": results["ids"][i],
                "text": results["documents"][i],
                "metadata": results["metadatas"][i]
            })
            
        return parsed_results
