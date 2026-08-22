from rest_framework import serializers
from .models import Conversation, Message


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ['id', 'role', 'content', 'context_chunks', 'created_at']
        read_only_fields = ['role', 'content', 'context_chunks', 'created_at']


class ConversationListSerializer(serializers.ModelSerializer):
    message_count = serializers.IntegerField(source='messages.count', read_only=True)

    class Meta:
        model = Conversation
        fields = ['id', 'title', 'message_count', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class ConversationDetailSerializer(serializers.ModelSerializer):
    messages = MessageSerializer(many=True, read_only=True)

    class Meta:
        model = Conversation
        fields = ['id', 'title', 'messages', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class AskQuestionSerializer(serializers.Serializer):
    question = serializers.CharField(required=True, min_length=1)
    k = serializers.IntegerField(required=False, default=5, min_value=1, max_value=20)


class AskResponseSerializer(serializers.Serializer):
    answer = serializers.CharField(help_text="The AI-generated answer to the user's question.")
    context_chunks = serializers.ListField(
        child=serializers.DictField(),
        allow_null=True,
        help_text="The document chunks retrieved from ChromaDB that were used to answer the question."
    )
    message_id = serializers.UUIDField(help_text="The unique identifier of the generated assistant message.")
