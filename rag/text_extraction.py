"""Text extraction helpers for files stored by the documents app."""

from pathlib import Path

from langchain_community.document_loaders import Docx2txtLoader, PyPDFLoader


class TextExtractionError(Exception):
    """Raised when a supported document doesn't have readable text."""


def extract_text(file_path: str | Path) -> str:
    """Extract text from a local PDF or DOCX file using LangChain loaders."""
    path = Path(file_path)
    if not path.is_file():
        raise TextExtractionError(f"Document file does not exist: {path}")

    loaders = {
        '.pdf': PyPDFLoader,
        '.docx': Docx2txtLoader,
    }
    loader_class = loaders.get(path.suffix.lower())
    if loader_class is None:
        raise TextExtractionError(
            f"Unsupported document type: {path.suffix or 'unknown'}"
        )

    try:
        pages = loader_class(str(path)).load()
    except Exception as exc:
        raise TextExtractionError(f"Could not extract text from {path.name}") from exc

    text = '\n\n'.join(page.page_content.strip() for page in pages).strip()
    if not text:
        raise TextExtractionError(
            f"No extractable text was found in {path.name}."
        )

    return text
