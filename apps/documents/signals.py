from django.db import transaction
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import Document
from .tasks import process_uploaded_document


@receiver(pre_save, sender=Document)
def document_pre_save(sender, instance, **kwargs):
    """
    Check if the file is being updated. If yes, reset fields and mark it for processing.
    """
    if instance.pk:
        try:
            old_instance = Document.objects.get(pk=instance.pk)
            if old_instance.file != instance.file:
                instance._file_changed = True
                instance.status = Document.UPLOADED
                instance.extracted_text = None
                instance.error_message = None
        except Document.DoesNotExist:
            pass


@receiver(post_save, sender=Document)
def trigger_document_processing(sender, instance, created, **kwargs):
    """
    Trigger the background processing task whenever a new document is created,
    or when an existing document's file is updated.
    """
    if created or getattr(instance, '_file_changed', False):
        document_id = instance.pk
        transaction.on_commit(
            lambda: process_uploaded_document.delay(document_id)
        )

        if hasattr(instance, '_file_changed'):
            delattr(instance, '_file_changed')
