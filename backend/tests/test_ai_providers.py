"""AI provider factory + NVIDIA provider tests (no live API calls)."""

import httpx
import pytest

from app.core.config import settings
from app.services.ai.provider import (
    HeuristicProvider,
    NVIDIAProvider,
    get_provider,
)

pytestmark = pytest.mark.anyio


def test_default_provider_is_heuristic():
    p = get_provider()
    assert isinstance(p, HeuristicProvider)


def test_factory_selects_nvidia_when_configured(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "nvidia")
    monkeypatch.setattr(settings, "nvidia_api_key", "test-key")
    p = get_provider()
    assert isinstance(p, NVIDIAProvider)


def test_nvidia_requires_key(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "nvidia")
    monkeypatch.setattr(settings, "nvidia_api_key", None)
    p = get_provider()
    assert isinstance(p, HeuristicProvider)


def test_nvidia_provider_uses_nvidia_base_url():
    p = NVIDIAProvider(api_key="k")
    assert "integrate.api.nvidia.com" in p.base_url


def test_nvidia_classify_falls_back_to_heuristic(monkeypatch):
    """Live API failure must degrade gracefully to the heuristic result."""
    p = NVIDIAProvider(api_key="bad-key")

    def boom(*args, **kwargs):
        raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(httpx, "post", boom)

    result = p.classify("Printer jam error", "The printer keeps jamming", ["Hardware", "Other"])
    assert result.category == "Hardware"
    assert result.priority in ("high", "medium")


def test_nvidia_summarize_falls_back_to_heuristic(monkeypatch):
    p = NVIDIAProvider(api_key="bad-key")

    def boom(*args, **kwargs):
        raise httpx.ReadTimeout("timeout")

    monkeypatch.setattr(httpx, "post", boom)

    summary = p.summarize(
        {"ticket_number": "TMS-000001", "title": "Test", "status": "open", "priority": "high"},
        [],
    )
    assert "TMS-000001" in summary


def test_nvidia_uses_configured_model(monkeypatch):
    monkeypatch.setattr(settings, "nvidia_model", "qwen/qwen4-35b-a3b")
    p = NVIDIAProvider(api_key="k")
    assert p.model == "qwen/qwen4-35b-a3b"
