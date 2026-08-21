"""LangChain-compatible embeddings client for OpenRouter."""

import os

import requests
from langchain_core.embeddings import Embeddings


class EmbeddingError(Exception):
    """Raised when OpenRouter cannot generate an embedding."""


class OpenRouterEmbeddings(Embeddings):
    """Generate embeddings through OpenRouter's OpenAI-compatible endpoint."""

    def __init__(
        self,
        endpoint: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
    ):
        endpoint_env = os.environ.get('EMBEDDING_BASE_URL')
        self.endpoint: str = endpoint or (endpoint_env if endpoint_env is not None else "")
        if not self.endpoint:
            raise EmbeddingError('EMBEDDING_BASE_URL is not configured in .env.')

        api_key_env = os.environ.get('EMBEDDING_API_KEY') or os.environ.get('AI_API_KEY')
        self.api_key: str = api_key or (api_key_env if api_key_env is not None else "")
        if not self.api_key:
            raise EmbeddingError('Neither EMBEDDING_API_KEY nor AI_API_KEY is configured in .env.')

        model_env = os.environ.get('EMBEDDING_MODEL_NAME')
        self.model: str = model or (model_env if model_env is not None else "")
        if not self.model:
            raise EmbeddingError('EMBEDDING_MODEL_NAME is not configured in .env.')

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        try:
            response = requests.post(
                self.endpoint,
                headers={
                    'Authorization': f'Bearer {self.api_key}',
                    'Content-Type': 'application/json',
                },
                json={'input': texts, 'model': self.model},
                timeout=60,
            )
            response.raise_for_status()
            payload = response.json()
            data = sorted(payload['data'], key=lambda item: item['index'])
            vectors = [item['embedding'] for item in data]
        except (KeyError, TypeError, requests.RequestException, ValueError) as exc:
            raise EmbeddingError('OpenRouter failed to generate embeddings.') from exc

        if len(vectors) != len(texts):
            raise EmbeddingError('OpenRouter returned an incomplete embeddings response.')

        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]
