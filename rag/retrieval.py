"""Retrieval logic for fetching and assembling context from the vector store."""

import logging
from typing import List, Dict, Any

from rag.vector_store import ChromaVectorStore

logger = logging.getLogger(__name__)


class RAGRetriever:
    def __init__(self, vector_store: ChromaVectorStore | None = None):
        self.vector_store = vector_store or ChromaVectorStore()

    def retrieve_context(
        self,
        query: str,
        k: int = 5,
        document_ids: List[int] | None = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieves context for a query handling hierarchical chunks (parent/child/orphan).

        Process:
        1. Query ChromaDB for the top-K matching child/orphan chunks.
        2. Substitute each matched child chunk with its parent chunk; orphan chunks pass through.
        3. Deduplicate (several children may map to the same parent) and rank the final
           contexts by relevance (best matched child distance for parents).
        """
        base_results = self.vector_store.search_chunks(
            query=query,
            k=k,
            document_ids=document_ids
        )

        if not base_results:
            logger.info("Retrieval found no chunks for query: %r", query[:100])
            return []

        # parent_id -> best (smallest) distance among its matched children
        parent_best_distance: Dict[str, float] = {}
        contexts: List[Dict[str, Any]] = []

        for result in base_results:
            metadata = result.get("metadata", {})
            parent_id = metadata.get("parent_id")

            if parent_id:
                distance = result.get("distance")
                if parent_id not in parent_best_distance or (
                    distance is not None and distance < parent_best_distance[parent_id]
                ):
                    parent_best_distance[parent_id] = distance
            else:
                contexts.append({
                    "id": result["id"],
                    "text": result["text"],
                    "document_id": metadata.get("document_id"),
                    "is_parent": False,
                    "distance": result.get("distance"),
                })

        # Fetch parents and substitute them for their matched children
        if parent_best_distance:
            parents_by_id = {
                parent["id"]: parent
                for parent in self.vector_store.get_chunks_by_ids(list(parent_best_distance))
            }

            for parent_id, best_distance in parent_best_distance.items():
                parent = parents_by_id.get(parent_id)
                if parent is None:
                    logger.warning("Parent chunk %s not found in vector store.", parent_id)
                    continue

                contexts.append({
                    "id": parent["id"],
                    "text": parent["text"],
                    "document_id": parent.get("metadata", {}).get("document_id"),
                    "is_parent": True,
                    "distance": best_distance,
                })

        # Restore relevance order across parents and orphans
        contexts.sort(
            key=lambda ctx: ctx["distance"] if ctx["distance"] is not None else float("inf")
        )

        parent_count = sum(1 for ctx in contexts if ctx["is_parent"])
        logger.info(
            "Retrieved %d contexts (%d parents, %d orphans) from %d matched chunks for query: %r",
            len(contexts), parent_count, len(contexts) - parent_count, len(base_results), query[:100]
        )

        return contexts
