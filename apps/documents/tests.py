from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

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

# Create your tests here.
