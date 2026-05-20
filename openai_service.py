from __future__ import annotations

import json
from typing import Any

from openai import OpenAI

from config import OPENAI_API_KEY, OPENAI_MODEL
from utils.logger import get_logger

logger = get_logger(__name__)


class OpenAIService:
    def __init__(self, model: str = OPENAI_MODEL):
        self.model = model
        self.client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

    @property
    def enabled(self) -> bool:
        return self.client is not None

    def generate_text(self, prompt: str, instructions: str = "You are a helpful career automation agent.") -> str:
        if not self.client:
            raise RuntimeError("OPENAI_API_KEY is not configured. Add it to .env or environment variables.")
        response = self.client.responses.create(
            model=self.model,
            instructions=instructions,
            input=prompt,
        )
        return response.output_text.strip()

    def generate_json(self, prompt: str, instructions: str = "Return valid JSON only.") -> dict[str, Any]:
        text = self.generate_text(prompt=prompt, instructions=instructions)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            logger.warning("OpenAI returned non-JSON output; wrapping raw text.")
            return {"raw": text}
