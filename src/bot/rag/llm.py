from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List

import google.generativeai as genai
from tenacity import retry, stop_after_attempt, wait_random_exponential


_SYSTEM_PROMPT = (
    "You are a helpful assistant that answers questions using only the provided context. "
    "If the context is insufficient, reply that you do not have enough information."
)


@dataclass
class RankedChunk:
    text: str
    metadata: dict[str, str]


class GeminiClient:
    """LLM client wrapper around Google Gemini models."""

    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model_name = model
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name=model)

    @retry(wait=wait_random_exponential(multiplier=1, max=8), stop=stop_after_attempt(3))
    def generate_answer(self, question: str, context_chunks: Iterable[RankedChunk]) -> str:
        context_sections: List[str] = []
        for chunk in context_chunks:
            source = chunk.metadata.get("source_name") or chunk.metadata.get("document_id", "source")
            context_sections.append(f"Source: {source}\n{chunk.text}")

        context_block = "\n\n".join(context_sections) if context_sections else ""
        prompt = _build_prompt(question, context_block)
        response = self.model.generate_content(prompt)
        return response.text.strip() if response.text else "I could not generate an answer."


def _build_prompt(question: str, context: str) -> str:
    if context:
        return (
            f"{_SYSTEM_PROMPT}\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {question}\n"
            "Answer in natural language without adding citations or extra annotations."
        )
    return (
        f"{_SYSTEM_PROMPT}\n\n"
        f"No context was supplied.\nQuestion: {question}\n"
        "Explain that there is insufficient information."
    )
