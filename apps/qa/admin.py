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
    readonly_fields = ('role', 'content', 'context_chunks', 'created_at')
    can_delete = False


class AskQuestionForm(forms.Form):
    question = forms.CharField(widget=forms.Textarea(attrs={'rows': 3, 'cols': 80}), label='سوال')
    k = forms.IntegerField(initial=5, min_value=1, max_value=20, label='تعداد نتایج (k)')
    max_distance = forms.FloatField(initial=0.5, min_value=0.0, max_value=2.0, label='حداکثر فاصله (max_distance)')


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ('title', 'created_at', 'updated_at', 'message_count', 'ask_link')
    search_fields = ('title',)
    readonly_fields = ('created_at', 'updated_at', 'ask_form')
    inlines = [MessageInline]
    change_form_template = 'admin/qa/conversation/change_form.html'

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('<path:object_id>/ask/', self.admin_site.admin_view(self.ask_question_view), name='qa_conversation_ask'),
        ]
        return custom_urls + urls

    def message_count(self, obj):
        return obj.messages.count()
    message_count.short_description = 'تعداد پیام‌ها'

    def ask_link(self, obj):
        return format_html('<a class="button" href="{}">پرسیدن سوال</a>', f'{obj.pk}/ask/')
    ask_link.short_description = 'عملیات'

    def ask_form(self, obj):
        if obj.pk:
            form = AskQuestionForm()
            return format_html(
                '<form method="post" action="{}/ask/">{}<input type="submit" class="button" value="ارسال سوال" /></form>',
                obj.pk,
                form.as_p()
            )
        return 'ابتدا مکالمه را ذخیره کنید.'
    ask_form.short_description = 'پرسیدن سوال جدید'

    def ask_question_view(self, request, object_id):
        conversation = self.get_object(request, object_id)
        if conversation is None:
            self.message_user(request, 'مکالمه یافت نشد.', messages.ERROR)
            return redirect('..')

        if request.method == 'POST':
            form = AskQuestionForm(request.POST)
            if form.is_valid():
                question = form.cleaned_data['question']
                k = form.cleaned_data['k']
                max_distance = form.cleaned_data['max_distance']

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
                    max_distance=max_distance,
                )

                # Generate answer
                try:
                    generator = OpenRouterGenerator()
                    answer = generator.generate_answer(query=question, contexts=contexts)
                except Exception as e:
                    self.message_user(request, f'خطا در تولید جواب: {e}', messages.ERROR)
                    return redirect('.')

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

                self.message_user(request, 'جواب با موفقیت تولید و ذخیره شد.', messages.SUCCESS)
                return redirect('.')

        return redirect('.')

    def change_view(self, request, object_id, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['show_ask_form'] = True
        return super().change_view(request, object_id, form_url, extra_context=extra_context)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('conversation', 'role', 'content_preview', 'created_at')
    list_filter = ('role', 'created_at')
    search_fields = ('content',)
    readonly_fields = ('context_chunks', 'created_at')

    def content_preview(self, obj):
        return obj.content[:100] + ('...' if len(obj.content) > 100 else '')
    content_preview.short_description = 'متن'
