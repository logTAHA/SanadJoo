import logging

from celery import shared_task
from django.db import transaction

from .models import Document
from rag.text_extraction import extract_text
from rag.chunking import chunk_text_hierarchical, chunk_text_semantic_flat, chunk_text_recursive_flat
from rag.vector_store import ChromaVectorStore

logger = logging.getLogger(__name__)


@shared_task
def process_uploaded_document(document_id):
    """Start processing a newly uploaded or replaced document."""
    logger.info("Starting document processing for document %s.", document_id)

    try:
        doc = Document.objects.get(id=document_id)
    except Document.DoesNotExist:
        # The document may have been deleted after the task was queued.
        logger.info("Skipping document %s because it no longer exists.", document_id)
        return

    try:
        doc.status = Document.PROCESSING
        doc.error_message = None
        doc.save(update_fields=['status', 'error_message', 'updated_at'])

        # 1. Text Extraction
        logger.info("Extracting text for document %s.", document_id)
        extracted_text = extract_text(doc.file.path)
        doc.extracted_text = extracted_text
        doc.status = Document.TEXT_EXTRACTED
        doc.save(update_fields=['extracted_text', 'status', 'updated_at'])

        if not extracted_text or not extracted_text.strip():
            logger.warning("Document %s resulted in empty extracted text.", document_id)
            doc.status = Document.COMPLETED
            doc.save(update_fields=['status', 'updated_at'])
            return

        # 2. Chunking
        logger.info("Chunking document %s (strategy: %s, hierarchical: %s).",
                    document_id, doc.chunking_strategy, doc.is_hierarchical)

        if doc.is_hierarchical:
            chunks = chunk_text_hierarchical(extracted_text)
        elif doc.chunking_strategy == Document.CHUNKING_SEMANTIC:
            chunks = chunk_text_semantic_flat(extracted_text)
        else:
            chunks = chunk_text_recursive_flat(extracted_text)

        logger.info("Generated %d chunks for document %s.", len(chunks), document_id)

        # 3. Vector Storage
        if chunks:
            logger.info("Storing chunks in vector DB for document %s.", document_id)
            vector_store = ChromaVectorStore()
            vector_store.store_chunks(document_id=doc.id, chunks=chunks)

        # 4. Finalizing
        doc.status = Document.COMPLETED
        doc.save(update_fields=['status', 'updated_at'])
        logger.info("Successfully completed processing document %s.", document_id)

    except Exception as exc:
        logger.exception("Document processing failed for document %s.", document_id)
        Document.objects.filter(id=document_id).update(
            status=Document.FAILED,
            error_message=str(exc),
        )
        raise
