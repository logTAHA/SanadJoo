from django.db import models
from django.utils.translation import gettext_lazy as _


class Conversation(models.Model):
    title = models.CharField(_("Title"), max_length=255, blank=True)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    class Meta:
        verbose_name = _("Conversation")
        verbose_name_plural = _("Conversations")
        ordering = ['-updated_at']

    def __str__(self):
        return self.title or f"Conversation #{self.pk}"


class Message(models.Model):
    ROLE_USER = 'user'
    ROLE_ASSISTANT = 'assistant'
    ROLE_CHOICES = [
        (ROLE_USER, _('User')),
        (ROLE_ASSISTANT, _('Assistant')),
    ]

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name=_("Conversation"),
    )
    role = models.CharField(_("Role"), max_length=10, choices=ROLE_CHOICES)
    content = models.TextField(_("Content"))
    context_chunks = models.JSONField(
        _("Context Chunks"),
        blank=True,
        null=True,
        help_text=_("Retrieved context chunks used to generate this answer."),
    )
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)

    class Meta:
        verbose_name = _("Message")
        verbose_name_plural = _("Messages")
        ordering = ['created_at']

    def __str__(self):
        return f"{self.role}: {self.content[:50]}"
