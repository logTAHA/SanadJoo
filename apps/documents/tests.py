from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase
from langchain_core.embeddings import Embeddings

from rag.chunking import chunk_text_semantic_flat
from rag.embeddings import OpenRouterEmbeddings
from rag.text_extraction import TextExtractionError, extract_text


class TextExtractionTests(SimpleTestCase):
    def test_extracts_and_combines_pdf_pages(self):
        with TemporaryDirectory() as directory:
            file_path = Path(directory) / 'example.pdf'
            file_path.touch()

            pages = [
                SimpleNamespace(page_content='First page'),
                SimpleNamespace(page_content='Second page'),
            ]
            with patch('rag.text_extraction.PyPDFLoader') as loader:
                loader.return_value.load.return_value = pages

                text = extract_text(file_path)

        self.assertEqual(text, 'First page\n\nSecond page')
        loader.assert_called_once_with(str(file_path))

    def test_rejects_an_unsupported_file_type(self):
        with TemporaryDirectory() as directory:
            file_path = Path(directory) / 'example.txt'
            file_path.touch()

            with self.assertRaises(TextExtractionError):
                extract_text(file_path)

    def test_rejects_a_document_without_text(self):
        with TemporaryDirectory() as directory:
            file_path = Path(directory) / 'empty.pdf'
            file_path.touch()

            with patch('rag.text_extraction.PyPDFLoader') as loader:
                loader.return_value.load.return_value = [
                    SimpleNamespace(page_content='   ')
                ]

                with self.assertRaises(TextExtractionError):
                    extract_text(file_path)


class FakeEmbeddings(Embeddings):
    def embed_documents(self, texts):
        return [[float(index), 1.0] for index, _ in enumerate(texts)]

    def embed_query(self, text):
        return [0.0, 1.0]


class EmbeddingTests(SimpleTestCase):
    def test_openrouter_embeddings_sorts_vectors_by_response_index(self):
        response = type('Response', (), {
            'raise_for_status': lambda self: None,
            'json': lambda self: {
                'data': [
                    {'index': 1, 'embedding': [2.0]},
                    {'index': 0, 'embedding': [1.0]},
                ]
            },
        })()

        with patch('rag.embeddings.requests.post', return_value=response) as post:
            embeddings = OpenRouterEmbeddings(
                endpoint='https://openrouter.ai/api/v1/embeddings',
                api_key='test-key',
                model='test-model',
            )
            vectors = embeddings.embed_documents(['first', 'second'])

        self.assertEqual(vectors, [[1.0], [2.0]])
        self.assertEqual(
            post.call_args.kwargs['json'],
            {'input': ['first', 'second'], 'model': 'test-model'},
        )

    def test_semantic_chunking_uses_the_provided_embeddings_client(self):
        chunks = chunk_text_semantic_flat(
            'First sentence. Second sentence. Third sentence.',
            embeddings=FakeEmbeddings(),
        )

        self.assertTrue(chunks)
        self.assertTrue(all(chunk.text for chunk in chunks))
