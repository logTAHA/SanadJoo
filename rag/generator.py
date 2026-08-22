"""LLM Generator logic to synthesize answers from retrieved context."""

import os
from typing import List, Dict, Any
import requests

class GeneratorError(Exception):
    """Raised when the LLM generator fails."""
    pass

class OpenRouterGenerator:
    """Uses OpenRouter/OpenAI-compatible API to generate answers."""
    def __init__(
        self,
        endpoint: str | None = None,
        api_key: str | None = None,
        model: str | None = None
    ):
        endpoint_env = os.environ.get('AI_BASE_URL')
        self.endpoint = endpoint or (endpoint_env if endpoint_env is not None else "https://openrouter.ai/api/v1/chat/completions")

        api_key_env = os.environ.get('AI_API_KEY')
        self.api_key = api_key or (api_key_env if api_key_env is not None else "")
        if not self.api_key:
            raise GeneratorError("AI_API_KEY is not configured in .env.")

        model_env = os.environ.get('AI_MODEL_NAME')
        self.model = model or (model_env if model_env is not None else "meta-llama/llama-3-8b-instruct:free")

    def generate_answer(self, query: str, contexts: List[Dict[str, Any]]) -> str:
        """Generate an answer using the retrieved contexts."""
        if not contexts:
            return "Based on the documents, no information was found to answer this question."

        # Prepare context text
        context_texts = []
        for i, ctx in enumerate(contexts, 1):
            context_texts.append(f"Document {i}:\n{ctx['text']}")

        combined_context = "\n\n".join(context_texts)

        # The system prompt instructs the AI to answer based on context
        system_prompt = (
            "You are a precise AI assistant that answers questions based on the provided documents.\n"
            "Only answer based on the information in the documents below. If the answer is not in the documents, "
            "directly state that 'UNANSWERABLE'.\n"
            "Answers should be in language that sent document is.\n\n"
            f"Documents:\n{combined_context}"
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": query}
        ]

        endpoint_url = self.endpoint
        if not endpoint_url.endswith("/chat/completions"):
            endpoint_url = f"{endpoint_url.rstrip('/')}/chat/completions"

        try:
            response = requests.post(
                endpoint_url,
                headers={
                    'Authorization': f'Bearer {self.api_key}',
                    'Content-Type': 'application/json',
                },
                json={
                    'model': self.model,
                    'messages': messages,
                },
                timeout=60,
            )
            response.raise_for_status()
            payload = response.json()
            return payload['choices'][0]['message']['content'].strip()

        except Exception as e:
            raise GeneratorError(f"Failed to generate answer: {e}")
