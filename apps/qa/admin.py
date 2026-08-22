from django.contrib import admin
from django import forms
from django.shortcuts import redirect, render
from django.urls import path
from django.contrib import messages
from django.utils.html import format_html
from .models import Conversation, Message
from rag.retrieval import RAGRetriever
from rag.generator import OpenRouterGenerator


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    can_delete = False

    def display_context_chunks(self, obj):
        if not obj.context_chunks:
            return '-'
        import json
        from django.utils.html import format_html
        chunks = obj.context_chunks
        if isinstance(chunks, str):
            try:
                chunks = json.loads(chunks)
            except Exception:
                return format_html('<pre>{}</pre>', chunks)
        html_parts = ['<pre style="max-height: 200px; overflow: auto; font-size: 11px;">']
        for i, chunk in enumerate(chunks, 1):
            doc_id = chunk.get('document_id', 'N/A')
            is_parent = chunk.get('is_parent', False)
            distance = chunk.get('distance', 'N/A')
            text_preview = chunk.get('text', '')[:150]
            html_parts.append(
                f'Chunk {i}: Doc {doc_id} | Parent: {is_parent} | Dist: {distance}\n'
                f'{text_preview}...\n{"-" * 40}\n'
            )
        html_parts.append('</pre>')
        return format_html(''.join(html_parts))
    display_context_chunks.short_description = 'Context Chunks'

    readonly_fields = ('role', 'content', 'display_context_chunks', 'created_at')


class AskQuestionForm(forms.Form):
    question = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 4, 'cols': 90, 'placeholder': 'Enter your question...'}),
        label='Question'
    )
    k = forms.IntegerField(
        initial=5, min_value=1, max_value=20,
        label='Top-K Results',
        help_text='Number of chunks to retrieve (default: 5)'
    )


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ('title', 'created_at', 'updated_at', 'message_count', 'ask_link')
    search_fields = ('title',)
    readonly_fields = ('created_at', 'updated_at')
    inlines = [MessageInline]
    change_form_template = 'admin/qa/conversation/change_form.html'

    def get_urls(self):
        urls = super().get_urls()
        # Custom URL at the same level as change view: /<pk>/ask/
        custom_urls = [
            path('<int:object_id>/ask/', self.admin_site.admin_view(self.ask_question_view), name='qa_conversation_ask'),
        ]
        return custom_urls + urls

    def message_count(self, obj):
        return obj.messages.count()
    message_count.short_description = 'Messages'

    def ask_link(self, obj):
        return format_html('<a class="button" href="{}">Ask Question</a>', f'{obj.pk}/ask/')
    ask_link.short_description = 'Actions'

    def ask_question_view(self, request, object_id):
        conversation = self.get_object(request, object_id)
        if conversation is None:
            self.message_user(request, 'Conversation not found.', messages.ERROR)
            return redirect('..')

        change_url = f'../../{object_id}/change/'

        if request.method == 'POST':
            form = AskQuestionForm(request.POST)
            if form.is_valid():
                question = form.cleaned_data['question']
                k = form.cleaned_data['k']

                # Save user message
                Message.objects.create(
                    conversation=conversation,
                    role=Message.ROLE_USER,
                    content=question,
                )

                # Retrieve context
                retriever = RAGRetriever()
                contexts = retriever.retrieve_context(
                    query=question,
                    k=k,
                )

                # Generate answer
                try:
                    generator = OpenRouterGenerator()
                    answer = generator.generate_answer(query=question, contexts=contexts)
                except Exception as e:
                    self.message_user(request, f'Error generating answer: {e}', messages.ERROR)
                    return redirect(change_url)

                # Save assistant message
                Message.objects.create(
                    conversation=conversation,
                    role=Message.ROLE_ASSISTANT,
                    content=answer,
                    context_chunks=contexts if contexts else None,
                )

                # Auto-title
                if not conversation.title:
                    conversation.title = question[:255]
                    conversation.save(update_fields=['title'])

                self.message_user(request, 'Answer generated and saved successfully.', messages.SUCCESS)
                return redirect(change_url)

        return redirect(change_url)

    def change_view(self, request, object_id, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['show_ask_form'] = True
        return super().change_view(request, object_id, form_url, extra_context=extra_context)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('conversation', 'role', 'content_preview', 'created_at')
    list_filter = ('role', 'created_at')
    search_fields = ('content',)
    exclude = ('context_chunks',)  # Hide the editable JSON field
    readonly_fields = ('display_context_chunks', 'created_at')

    def content_preview(self, obj):
        return obj.content[:100] + ('...' if len(obj.content) > 100 else '')
    content_preview.short_description = 'Content'

    def display_context_chunks(self, obj):
        """Display context chunks safely, handling missing document references."""
        if not obj.context_chunks:
            return '-'

        import json
        from django.utils.html import format_html

        chunks = obj.context_chunks
        if isinstance(chunks, str):
            try:
                chunks = json.loads(chunks)
            except Exception:
                return format_html('<pre>{}</pre>', chunks)

        html_parts = ['<pre style="max-height: 300px; overflow: auto;">']
        for i, chunk in enumerate(chunks, 1):
            doc_id = chunk.get('document_id', 'N/A')
            is_parent = chunk.get('is_parent', False)
            distance = chunk.get('distance', 'N/A')
            text_preview = chunk.get('text', '')[:200]

            html_parts.append(
                f'Chunk {i}:\n'
                f'  Document ID: {doc_id}\n'
                f'  Parent: {is_parent}\n'
                f'  Distance: {distance}\n'
                f'  Text: {text_preview}...\n'
                f'{"-" * 50}\n'
            )
        html_parts.append('</pre>')

        return format_html(''.join(html_parts))
    display_context_chunks.short_description = 'Context Chunks'
