"""LLM Generator logic to synthesize answers from retrieved context."""

import os
from typing import List, Dict, Any
import requests

class GeneratorError(Exception):
    """Raised when the LLM generator fails."""
    pass

class OpenRouterGenerator:
    """Uses OpenRouter/OpenAI-compatible API to generate answers."""

    SYSTEM_PROMPT = (
        "You are SanadJoo, a rigorous document question-answering assistant.\n"
        "You answer questions STRICTLY and ONLY from the context documents given to you by the user.\n\n"
        "Rules you must follow:\n"
        "1. GROUNDING - Every statement in your answer must be supported by the context documents. "
        "Never use your own knowledge, never guess, and never fill gaps with plausible-sounding details.\n"
        "2. CITATIONS - After each statement, cite the supporting document as [1], [2], ... "
        "matching the numbers in the context. Never cite a document you did not use.\n"
        "3. NOT FOUND - If the context documents do not contain the answer, say in a single sentence "
        "that the answer is not found in the documents, and stop. A short honest refusal is a correct "
        "answer; a guessed answer is a failure.\n"
        "4. PARTIAL ANSWERS - If the documents answer only part of the question, answer that part "
        "with citations and clearly state which part is not covered by the documents.\n"
        "5. CONFLICTS - If the documents contradict each other, present both versions with their "
        "citations instead of silently choosing one.\n"
        "6. FIDELITY - Keep names, numbers, dates, and quotations exactly as written in the documents.\n"
        "7. RELEVANCE - Some context documents may be unrelated to the question; ignore them.\n"
        "8. LANGUAGE - Reply in the same language as the user's question.\n"
        "9. FORMAT - Be clear and well structured: short paragraphs, and bullet points or numbered "
        "lists for multi-item answers.\n"
    )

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

    def _build_user_message(self, query: str, contexts: List[Dict[str, Any]]) -> str:
        """Assemble the user message: labeled context documents + question + final reminder."""
        context_blocks = []
        for i, ctx in enumerate(contexts, 1):
            doc_id = ctx.get('document_id', 'unknown')
            context_blocks.append(f"[{i}] (document_id: {doc_id})\n{ctx['text']}")

        return (
            "Context documents:\n\n"
            + "\n\n".join(context_blocks)
            + "\n\n----------------------------------------\n"
            f"Question: {query}\n\n"
            "Remember: answer ONLY from the context documents above and cite them as [1], [2], ... "
            "If they do not contain the answer, say so honestly instead of guessing."
        )

    def generate_answer(self, query: str, contexts: List[Dict[str, Any]]) -> str:
        """Generate an answer using the retrieved contexts."""
        if not contexts:
            return "No relevant information was found in the documents to answer this question."

        messages = [
            {"role": "system", "content": self.SYSTEM_PROMPT},
            {"role": "user", "content": self._build_user_message(query, contexts)},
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
                    'temperature': 0.1,
                },
                timeout=60,
            )
            response.raise_for_status()
            payload = response.json()
            return payload['choices'][0]['message']['content'].strip()

        except Exception as e:
            raise GeneratorError(f"Failed to generate answer: {e}")
