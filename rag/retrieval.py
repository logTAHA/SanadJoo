"""Retrieval logic for fetching and assembling context from the vector store."""

from typing import List, Dict, Any, Set
from rag.vector_store import ChromaVectorStore

class RAGRetriever:
    def __init__(self, vector_store: ChromaVectorStore | None = None):
        self.vector_store = vector_store or ChromaVectorStore()

    def retrieve_context(
        self,
        query: str,
        k: int = 5,
        max_distance: float = 0.5,
        document_ids: List[int] | None = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieves context for a query handling hierarchical chunks (parent/child/orphan).

        Process:
        1. Query ChromaDB for top-K matching child/orphan chunks (using max_distance threshold).
        2. Identify which chunks are children (have parent_id) and which are orphans.
        3. Fetch parent chunks for the children.
        4. Assemble and deduplicate final contexts (mix of parents and orphans).
        """
        # Step 1: Search for base chunks (children + orphans)
        base_results = self.vector_store.search_chunks(
            query=query,
            k=k,
            max_distance=max_distance,
            document_ids=document_ids
        )

        if not base_results:
            return []

        parent_ids_to_fetch: Set[str] = set()
        orphan_results: List[Dict[str, Any]] = []

        # Step 2: Separate children (need parent) and orphans
        for result in base_results:
            metadata = result.get("metadata", {})
            parent_id = metadata.get("parent_id")

            if parent_id:
                parent_ids_to_fetch.add(parent_id)
            else:
                orphan_results.append(result)

        # Step 3: Fetch parents
        parent_results: List[Dict[str, Any]] = []
        if parent_ids_to_fetch:
            parent_results = self.vector_store.get_chunks_by_ids(list(parent_ids_to_fetch))

        # Step 4: Assemble final list of contexts
        final_contexts = []

        # Add parents
        for parent in parent_results:
            final_contexts.append({
                "id": parent["id"],
                "text": parent["text"],
                "document_id": parent.get("metadata", {}).get("document_id"),
                "is_parent": True,
            })

        # Add orphans
        for orphan in orphan_results:
            final_contexts.append({
                "id": orphan["id"],
                "text": orphan["text"],
                "document_id": orphan.get("metadata", {}).get("document_id"),
                "is_parent": False,
                "distance": orphan.get("distance")
            })

        return final_contexts
