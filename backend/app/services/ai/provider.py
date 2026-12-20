"""AI provider abstraction.

Two implementations:
- HeuristicProvider: keyword/template based, offline, deterministic (default).
- OpenAIProvider: real LLM via OPENAI_API_KEY; any failure falls back to heuristic.
"""

import json
import logging
from dataclasses import dataclass

import httpx

from app.core.config import settings

logger = logging.getLogger("tms.ai")


@dataclass
class AISuggestion:
    category: str
    priority: str
    confidence: float
    reasoning: str = ""


class AIError(Exception):
    """Raised when the active provider fails and no fallback is available."""


class BaseProvider:
    def classify(self, title: str, description: str, categories: list[str]) -> AISuggestion:
        raise NotImplementedError

    def draft_reply(self, ticket_info: dict, comments: list[dict]) -> str:
        raise NotImplementedError

    def summarize(self, ticket_info: dict, comments: list[dict]) -> str:
        raise NotImplementedError


class HeuristicProvider(BaseProvider):
    def classify(self, title: str, description: str, categories: list[str]) -> AISuggestion:
        from app.services.ai.classifier import classify_heuristic

        return classify_heuristic(title, description, categories)

    def draft_reply(self, ticket_info: dict, comments: list[dict]) -> str:
        from app.services.ai.responder import draft_reply_heuristic

        return draft_reply_heuristic(ticket_info, comments)

    def summarize(self, ticket_info: dict, comments: list[dict]) -> str:
        from app.services.ai.summarizer import summarize_heuristic

        return summarize_heuristic(ticket_info, comments)


class OpenAICompatibleProvider(BaseProvider):
    """OpenAI Chat Completions-compatible client with JSON mode.

    Works with OpenAI, NVIDIA NIM (integrate.api.nvidia.com), Ollama, etc.
    Falls back to the heuristic provider on any error.
    """

    base_url = "https://api.openai.com/v1"
    default_model = "gpt-4o-mini"

    def __init__(
        self, api_key: str | None = None, model: str | None = None, base_url: str | None = None
    ) -> None:
        self._fallback = HeuristicProvider()
        self._api_key = api_key or ""
        self.model = model or self.default_model
        self.base_url = base_url or self.base_url

    def _chat(self, system: str, user: str) -> str:
        resp = httpx.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self._api_key}"},
            json={
                "model": self.model,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    def classify(self, title: str, description: str, categories: list[str]) -> AISuggestion:
        try:
            system = (
                "You classify IT helpdesk tickets. Respond with JSON: "
                '{"category": "<one of: ' + ", ".join(categories) + '>", '
                '"priority": "<low|medium|high|urgent>", '
                '"confidence": <0..1>, "reasoning": "<short>"}'
            )
            user = f"Title: {title}\nDescription: {description}"
            data = json.loads(self._chat(system, user))
            return AISuggestion(
                category=str(data["category"]),
                priority=str(data["priority"]),
                confidence=float(data.get("confidence", 0.5)),
                reasoning=str(data.get("reasoning", "")),
            )
        except Exception:
            logger.exception("OpenAI classification failed; using heuristic fallback")
            return self._fallback.classify(title, description, categories)

    def draft_reply(self, ticket_info: dict, comments: list[dict]) -> str:
        try:
            system = (
                "You write short, helpful IT helpdesk replies. "
                'Respond with JSON: {"draft": "<reply text>"}'
            )
            user = json.dumps({"ticket": ticket_info, "comments": comments})
            data = json.loads(self._chat(system, user))
            return str(data["draft"])
        except Exception:
            logger.exception("OpenAI draft failed; using heuristic fallback")
            return self._fallback.draft_reply(ticket_info, comments)

    def summarize(self, ticket_info: dict, comments: list[dict]) -> str:
        try:
            system = (
                "Summarize an IT helpdesk ticket thread in 2-3 sentences. "
                'Respond with JSON: {"summary": "<summary>"}'
            )
            user = json.dumps({"ticket": ticket_info, "comments": comments})
            data = json.loads(self._chat(system, user))
            return str(data["summary"])
        except Exception:
            logger.exception("OpenAI summarize failed; using heuristic fallback")
            return self._fallback.summarize(ticket_info, comments)


class OpenAIProvider(OpenAICompatibleProvider):
    base_url = "https://api.openai.com/v1"
    default_model = "gpt-4o-mini"

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        super().__init__(
            api_key=api_key or settings.openai_api_key,
            model=model or settings.openai_model,
        )


class NVIDIAProvider(OpenAICompatibleProvider):
    """NVIDIA NIM (build.nvidia.com) — OpenAI-compatible endpoint."""

    base_url = "https://integrate.api.nvidia.com/v1"
    default_model = "qwen/qwen4-35b-a3b"

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        super().__init__(
            api_key=api_key or settings.nvidia_api_key,
            model=model or settings.nvidia_model,
        )


def get_provider() -> BaseProvider:
    if settings.ai_provider == "nvidia" and settings.nvidia_api_key:
        return NVIDIAProvider()
    if settings.ai_provider == "openai" and settings.openai_api_key:
        return OpenAIProvider()
    return HeuristicProvider()
