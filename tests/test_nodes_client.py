"""
Tests for the Claude client helpers in src/nodes.py (_get_client, _call).
The anthropic SDK is mocked; no network calls and no real key needed.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

import src.nodes as nodes


@pytest.fixture(autouse=True)
def reset_client():
    """Every test starts without a cached client."""
    saved = nodes._client
    nodes._client = None
    yield
    nodes._client = saved


class TestGetClient:
    def test_missing_key_raises(self, monkeypatch):
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        with pytest.raises(OSError, match="ANTHROPIC_API_KEY not set"):
            nodes._get_client()

    def test_empty_key_raises(self, monkeypatch):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "")
        with pytest.raises(OSError):
            nodes._get_client()

    def test_creates_client_with_key_and_caches_it(self, monkeypatch):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
        with patch("src.nodes.anthropic.Anthropic") as ctor:
            first = nodes._get_client()
            second = nodes._get_client()
        ctor.assert_called_once_with(api_key="sk-test")
        assert first is second is ctor.return_value


class TestCall:
    def _fake_client(self, text: str) -> MagicMock:
        client = MagicMock()
        client.messages.create.return_value = SimpleNamespace(content=[SimpleNamespace(text=text)])
        return client

    def test_returns_stripped_text(self):
        client = self._fake_client("  RELEVANT \n")
        with patch("src.nodes._get_client", return_value=client):
            assert nodes._call("sys", "user") == "RELEVANT"

    def test_skips_non_text_blocks(self):
        client = MagicMock()
        thinking = SimpleNamespace(type="thinking", thinking="...")
        client.messages.create.return_value = SimpleNamespace(
            content=[thinking, SimpleNamespace(text=" GENERAL ")]
        )
        with patch("src.nodes._get_client", return_value=client):
            assert nodes._call("sys", "user") == "GENERAL"

    def test_no_text_block_gives_empty_string(self):
        client = MagicMock()
        client.messages.create.return_value = SimpleNamespace(
            content=[SimpleNamespace(type="tool_use")]
        )
        with patch("src.nodes._get_client", return_value=client):
            assert nodes._call("sys", "user") == ""

    def test_passes_system_user_and_max_tokens(self):
        client = self._fake_client("ok")
        with patch("src.nodes._get_client", return_value=client):
            nodes._call("SYSTEM PROMPT", "vraag", max_tokens=64)
        kwargs = client.messages.create.call_args.kwargs
        assert kwargs["system"] == "SYSTEM PROMPT"
        assert kwargs["max_tokens"] == 64
        assert kwargs["messages"] == [{"role": "user", "content": "vraag"}]
        assert kwargs["model"].startswith("claude-")

    def test_default_max_tokens(self):
        client = self._fake_client("ok")
        with patch("src.nodes._get_client", return_value=client):
            nodes._call("s", "u")
        assert client.messages.create.call_args.kwargs["max_tokens"] == 512

    def test_missing_key_surfaces_through_call(self, monkeypatch):
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        with pytest.raises(OSError):
            nodes._call("s", "u")
