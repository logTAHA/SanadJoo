from rest_framework import viewsets, parsers
from .models import Document
from .serializers import DocumentSerializer

class DocumentViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows documents to be uploaded, viewed, deleted or managed.
    """
    queryset = Document.objects.all()
    serializer_class = DocumentSerializer

    parser_classes = [parsers.MultiPartParser, parsers.FormParser]
