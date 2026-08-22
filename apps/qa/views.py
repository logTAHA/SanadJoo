from drf_spectacular.utils import extend_schema
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Conversation, Message
from .serializers import (
    ConversationListSerializer,
    ConversationDetailSerializer,
    AskQuestionSerializer,
    AskResponseSerializer,
)
from rag.retrieval import RAGRetriever
from rag.generator import OpenRouterGenerator


class ConversationViewSet(viewsets.ModelViewSet):
    queryset = Conversation.objects.all()

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ConversationDetailSerializer
        return ConversationListSerializer

    @extend_schema(
        request=AskQuestionSerializer,
        responses={200: AskResponseSerializer},
        summary="Ask a question in a conversation",
        description="""
        Submit a question to an existing conversation.
        The system will:
        1. Save the user's question as a Message
        2. Retrieve relevant context from documents via ChromaDB
        3. Generate an AI response using the retrieved context
        4. Save the AI's response as a Message
        5. Return the answer along with the context chunks used
        """
    )
    @action(detail=True, methods=['post'], url_path='ask')
    def ask(self, request, pk=None):
        conversation = self.get_object()

        serializer = AskQuestionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        question = serializer.validated_data['question']
        k = serializer.validated_data['k']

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
        generator = OpenRouterGenerator()
        answer = generator.generate_answer(query=question, contexts=contexts)

        # Save assistant message
        assistant_message = Message.objects.create(
            conversation=conversation,
            role=Message.ROLE_ASSISTANT,
            content=answer,
            context_chunks=contexts if contexts else None,
        )

        if not conversation.title:
            conversation.title = question[:255]
            conversation.save(update_fields=['title'])

        return Response({
            'answer': assistant_message.content,
            'context_chunks': assistant_message.context_chunks,
            'message_id': assistant_message.id,
        }, status=status.HTTP_200_OK)
