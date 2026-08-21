from django.db import models
from django.utils.translation import gettext_lazy as _
from .validators import validate_file_extension

class Document(models.Model):
    UPLOADED = 'uploaded'
    TEXT_EXTRACTED = 'text_extracted'
    PROCESSING = 'processing'
    COMPLETED = 'completed'
    FAILED = 'failed'

    STATUS_CHOICES = [
        (UPLOADED, _('Uploaded')),
        (TEXT_EXTRACTED, _('Text Extracted')),
        (PROCESSING, _('Processing')),
        (COMPLETED, _('Completed')),
        (FAILED, _('Failed')),
    ]

    CHUNKING_RECURSIVE = 'recursive'
    CHUNKING_SEMANTIC = 'semantic'

    CHUNKING_CHOICES = [
        (CHUNKING_RECURSIVE, _('Recursive (Fast)')),
        (CHUNKING_SEMANTIC, _('Semantic (Accurate)')),
    ]

    title = models.CharField(_("Title"), max_length=255)
    file = models.FileField(_("File"), upload_to='documents/%Y/%m/%d/', validators=[validate_file_extension])
    chunking_strategy = models.CharField(
        _("Chunking Strategy"),
        max_length=20,
        choices=CHUNKING_CHOICES,
        default=CHUNKING_SEMANTIC,
    )
    is_hierarchical = models.BooleanField(
        _("Enable Hierarchical Chunking"),
        default=True,
    )
    extracted_text = models.TextField(_("Extracted Text"), blank=True, null=True)
    status = models.CharField(
        _("Processing Status"),
        max_length=20,
        choices=STATUS_CHOICES,
        default=UPLOADED
    )
    error_message = models.TextField(_("Error Message"), blank=True, null=True)

    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    class Meta:
        verbose_name = _("Document")
        verbose_name_plural = _("Documents")
        ordering = ['-created_at']

    def __str__(self):
        return self.title
