import logging

from celery import shared_task

from .models import Document
from rag.text_extraction import extract_text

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

        doc.extracted_text = extract_text(doc.file.path)
        doc.status = Document.TEXT_EXTRACTED
        doc.save(update_fields=['extracted_text', 'status', 'updated_at'])

        logger.info("Extracted text from document %s.", document_id)
    except Exception as exc:
        logger.exception("Document processing failed for document %s.", document_id)
        Document.objects.filter(id=document_id).update(
            status=Document.FAILED,
            error_message=str(exc),
        )
        raise
