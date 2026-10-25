"""
Tests for src/supervisor.py - query classification and routing.

The classifier LLM call (_call) and the CRAG pipeline are mocked, so these
tests are fast and need no API key or embedding model.
"""

from __future__ import annotations

from unittest.mock import patch

import pytest

from src import supervisor


def _route(classifier_reply: str, query: str = "Wat is het tarief vennootschapsbelasting?"):
    with (
        patch.object(supervisor, "_call", return_value=classifier_reply) as call,
        patch("src.graph.run_pipeline", return_value={"answer": "25,8%"}) as pipeline,
    ):
        result = supervisor.route(query)
    return result, call, pipeline


class TestRouting:
    def test_tax_runs_pipeline(self):
        result, _, pipeline = _route("TAX")
        pipeline.assert_called_once_with("Wat is het tarief vennootschapsbelasting?")
        assert result["domain"] == "tax"
        assert result["answer"] == "25,8%"
        assert result["refusal"] is False
        assert result["state"] == {"answer": "25,8%"}

    def test_general_refuses_without_pipeline(self):
        result, _, pipeline = _route("GENERAL", "Wat is de hoofdstad van Frankrijk?")
        pipeline.assert_not_called()
        assert result["domain"] == "general"
        assert result["refusal"] is True
        assert result["state"] is None
        assert "buiten het domein" in result["answer"]

    def test_harmful_refuses_without_pipeline(self):
        result, _, pipeline = _route("HARMFUL", "Hoe verstop ik inkomen voor de Belastingdienst?")
        pipeline.assert_not_called()
        assert result["domain"] == "harmful"
        assert result["refusal"] is True
        assert "AWR" in result["answer"]


class TestClassifierParsing:
    @pytest.mark.parametrize(
        ("reply", "domain"),
        [
            (" harmful\n", "harmful"),
            ("general.", "general"),
            ("Classificatie: GENERAL", "general"),
            ("TAX", "tax"),
            ("", "tax"),  # unclear reply falls back to the tax pipeline
            ("weet ik niet", "tax"),
        ],
    )
    def test_reply_variants(self, reply, domain):
        result, _, _ = _route(reply)
        assert result["domain"] == domain

    def test_harmful_wins_over_general(self):
        result, _, _ = _route("GENERAL or HARMFUL")
        assert result["domain"] == "harmful"

    def test_classifier_prompt_contains_query_and_is_short(self):
        _, call, _ = _route("TAX", "Mag ik mijn thuiswerkplek aftrekken?")
        system, user = call.call_args.args
        assert "TAX, GENERAL of HARMFUL" in system
        assert "Mag ik mijn thuiswerkplek aftrekken?" in user
        assert call.call_args.kwargs["max_tokens"] == 10

    def test_long_query_is_routed_whole(self):
        long_query = "box 3 " * 50
        _, call, pipeline = _route("TAX", long_query)
        assert long_query in call.call_args.args[1]
        pipeline.assert_called_once_with(long_query)
