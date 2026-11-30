"""
Tests for src/logging_config.py: formatter, setup_logging idempotency, agent adapter.
"""

from __future__ import annotations

import logging

import pytest

from src.logging_config import _COLORS, _RESET, _AgentFormatter, get_agent_logger, setup_logging


@pytest.fixture
def clean_logger():
    """Give each test a dutch_tax_crag logger without handlers, restore afterwards."""
    root = logging.getLogger("dutch_tax_crag")
    saved = (root.handlers[:], root.level, root.propagate)
    root.handlers.clear()
    yield root
    root.handlers[:] = saved[0]
    root.setLevel(saved[1])
    root.propagate = saved[2]


def _record(msg: str, agent: str | None = None) -> logging.LogRecord:
    rec = logging.LogRecord("dutch_tax_crag.x", logging.INFO, __file__, 1, msg, None, None)
    if agent is not None:
        rec.agent = agent
    return rec


class TestAgentFormatter:
    def test_known_agent_gets_color_and_tag(self):
        out = _AgentFormatter().format(_record("hallo", "GRADER"))
        assert out.startswith(_COLORS["GRADER"])
        assert "[GRADER    ]" in out
        assert _RESET in out
        assert out.endswith(" hallo")

    def test_missing_agent_defaults_to_system_without_color(self):
        out = _AgentFormatter().format(_record("start"))
        assert out == f"[SYSTEM    ]{_RESET} start"

    def test_unknown_agent_has_no_color(self):
        out = _AgentFormatter().format(_record("x", "OTHER"))
        assert out.startswith("[OTHER     ]")


class TestSetupLogging:
    def test_adds_one_stdout_handler(self, clean_logger):
        setup_logging(logging.DEBUG)
        assert len(clean_logger.handlers) == 1
        handler = clean_logger.handlers[0]
        assert isinstance(handler, logging.StreamHandler)
        assert isinstance(handler.formatter, _AgentFormatter)
        assert clean_logger.level == logging.DEBUG
        assert clean_logger.propagate is False

    def test_second_call_is_noop(self, clean_logger):
        setup_logging()
        setup_logging(logging.WARNING)
        assert len(clean_logger.handlers) == 1
        assert clean_logger.level == logging.INFO

    def test_output_goes_to_stdout(self, clean_logger, capsys):
        setup_logging()
        get_agent_logger("CRITIC").info("score 0.9")
        out = capsys.readouterr().out
        assert "[CRITIC    ]" in out
        assert "score 0.9" in out


class TestGetAgentLogger:
    def test_adapter_name_and_extra(self):
        adapter = get_agent_logger("RETRIEVER")
        assert isinstance(adapter, logging.LoggerAdapter)
        assert adapter.logger.name == "dutch_tax_crag.retriever"
        assert adapter.extra == {"agent": "RETRIEVER"}
