"""Chunking utilities for splitting extracted text into smaller pieces."""
import uuid
from dataclasses import dataclass
from typing import Optional

from langchain_core.embeddings import Embeddings
from langchain_experimental.text_splitter import SemanticChunker
from langchain_text_splitters import RecursiveCharacterTextSplitter

from rag.embeddings import OpenRouterEmbeddings

# Default parameters for recursive chunking
DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 200

# Parameters for hierarchical chunking
PARENT_CHUNK_SIZE = 3000
PARENT_CHUNK_OVERLAP = 300
CHILD_CHUNK_SIZE = 500
CHILD_CHUNK_OVERLAP = 100

# Separators ordered from strongest to weakest boundary
RECURSIVE_SEPARATORS = [
    "\n\n",  # Paragraph break
    "\n",
    ". ",
    "؟ ",
    "! ",
    "، ",
    ", ",
    " ",
    "",
]


@dataclass
class Chunk:
    """Represents a text chunk with its hierarchy logic."""
    id: str
    text: str
    parent_id: Optional[str] = None
    is_parent: bool = False


def _create_recursive_splitter(chunk_size: int, chunk_overlap: int) -> RecursiveCharacterTextSplitter:
    """Helper to create a properly configured recursive splitter."""
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=RECURSIVE_SEPARATORS,
        length_function=len,
        strip_whitespace=True,
    )


def chunk_text_recursive_flat(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[Chunk]:
    """
    Split text into flat chunks (no hierarchy) using recursive character splitting.
    """
    if not text or not text.strip():
        return []

    splitter = _create_recursive_splitter(chunk_size, chunk_overlap)
    raw_chunks = splitter.split_text(text)

    result = []
    for c in raw_chunks:
        c_str = c.strip()
        if c_str:
            result.append(Chunk(
                id=str(uuid.uuid4()),
                text=c_str,
                parent_id=None,
                is_parent=False
            ))

    return result


def chunk_text_hierarchical(
    text: str,
    embeddings: Embeddings | None = None,
    child_chunk_size: int = CHILD_CHUNK_SIZE,
    child_chunk_overlap: int = CHILD_CHUNK_OVERLAP,
) -> list[Chunk]:
    """
    Split text into parent and child chunks.
    First splits into large semantic parent chunks, then splits each parent into smaller recursive child chunks.
    Both parents and children are returned so they can be indexed differently in the vector DB.
    """
    if not text or not text.strip():
        return []

    result = []

    # Get parent chunks using semantic split
    parent_chunks = chunk_text_semantic_flat(text, embeddings)

    for p_chunk in parent_chunks:
        # Get child chunks using recursive flat split for this parent's text
        child_chunks = chunk_text_recursive_flat(
            p_chunk.text,
            chunk_size=child_chunk_size,
            chunk_overlap=child_chunk_overlap
        )

        # If the text is small enough that it wasn't split, there's no point
        # in having both a parent and a single identical child. Just keep it
        # as a flat chunk (neither parent nor child).
        if len(child_chunks) <= 1:
            p_chunk.is_parent = False
            p_chunk.parent_id = None
            result.append(p_chunk)
            continue

        # Otherwise, the parent was successfully split into multiple children
        p_chunk.is_parent = True
        result.append(p_chunk)

        # Mark as child and link to parent
        for c_chunk in child_chunks:
            c_chunk.parent_id = p_chunk.id
            result.append(c_chunk)

    return result


def chunk_text_semantic_flat(
    text: str,
    embeddings: Embeddings | None = None,
) -> list[Chunk]:
    """Split text at semantic boundaries using OpenRouter embeddings."""
    if not text or not text.strip():
        return []

    splitter = SemanticChunker(
        embeddings or OpenRouterEmbeddings(),
        breakpoint_threshold_type="percentile",
        breakpoint_threshold_amount=90
    )
    documents = splitter.create_documents([text])

    return [
        Chunk(id=str(uuid.uuid4()), text=document.page_content.strip())
        for document in documents
        if document.page_content.strip()
    ]
