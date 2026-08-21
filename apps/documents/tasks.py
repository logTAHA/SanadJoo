import logging

from celery import shared_task

from .models import Document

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

        # TODO: Extract text from the file and send it to ChromaDB via the RAG module.
        # Do not mark the document as completed until those steps are implemented.
        logger.info("Document %s is ready for text extraction.", document_id)
    except Exception as exc:
        logger.exception("Document processing failed for document %s.", document_id)
        Document.objects.filter(id=document_id).update(
            status=Document.FAILED,
            error_message=str(exc),
        )
        raise
