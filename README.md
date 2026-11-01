# dta-crag Â· Dutch Tax Advisor

A working Corrective RAG (CRAG) prototype for Dutch tax law Q&A, built with LangGraph, sentence-transformers, Chroma, and the Anthropic API.

## Pipeline

```
retrieve â†’ grade â†’ [rewrite â†’ retrieve]* â†’ generate â†’ critique â†’ answer
```

1. **Retrieve** â€” vector search over Dutch tax law corpus (sentence-transformers + Chroma)
2. **Grade** â€” LLM grades each chunk as RELEVANT or IRRELEVANT
3. **Rewrite** (conditional) â€” if majority irrelevant, rewrite the query and retry (max 2Ã—)
4. **Generate** â€” answer from relevant chunks using Claude
5. **Critique** â€” faithfulness score (0â€“1); below 0.70 triggers a safe fallback

## Sources

| Law | Coverage |
|-----|----------|
| Wet IB 2001 | Income tax: box 1/2/3, deductions, own home |
| Wet OB 1968 | VAT: rates, exemptions, input tax deduction, KOR |
| Wet VPB 1969 | Corporate tax: rates, participation exemption, fiscal unity, innovation box |
| Wet LB 1964 | Payroll tax: WKR, company car, brackets |
| AWR | Reassessment, penalties |
| Successiewet | Inheritance and gift tax |

## AI-Assisted Development

This prototype was built using an AI-assisted workflow with Claude Code as the primary development agent. The full methodology â€” including concept exploration, trade-off-driven decision making, adversarial design review, and document assembly â€” is described in the design document submitted alongside this prototype.

Key decisions where human judgment overrode AI defaults (technology selection, sovereignty constraints, evaluation escalation design) are documented there.

The `.claude/` directory contains skill files that governed agent behaviour during development:
- `retriever.md` â€” corpus coverage, API contract, index management rules
- `tax_expert.md` â€” citation requirements, faithfulness threshold, refusal policy

## Quick start

```bash
# 1. Install dependencies (uv recommended)
uv sync

# 2. Set your Anthropic API key
cp .env.example .env
# edit .env and add ANTHROPIC_API_KEY=sk-ant-...

# 3. Run a single query
uv run python main.py "Wat is BTW?"

# 4. Run the three-scenario demo
uv run python demo.py

# 5. Or launch the Streamlit UI
uv run streamlit run app.py
```

> **Alternative (pip):** `pip install -r requirements.txt`, then use `python` instead of `uv run python`.

## Tests

```bash
uv run pytest -q
```

157 tests, no real API key needed (LLM calls are mocked; `conftest.py` sets a dummy key). The
embedding model is loaded once per session and each test gets its own temporary Chroma directory,
so the suite stays around 2â€“3 GB RAM.
Runs on Linux/WSL (~20 s) and native Windows (~55 s).

## Project structure

```
dta-crag/
â”œâ”€â”€ src/
â”‚   â”œâ”€â”€ supervisor.py      # Supervisor agent â€” query classification & routing
â”‚   â”œâ”€â”€ nodes.py           # LangGraph nodes: retrieve, grade, rewrite, generate, critique
â”‚   â”œâ”€â”€ graph.py           # LangGraph state machine
â”‚   â”œâ”€â”€ retriever.py       # Chroma + sentence-transformers vector store
â”‚   â”œâ”€â”€ corpus.py          # 30+ Dutch tax law chunks
â”‚   â”œâ”€â”€ prompts.py         # All prompt templates (NL)
â”‚   â”œâ”€â”€ memory.py          # 3-tier memory (cache / session / episodic log)
â”‚   â””â”€â”€ logging_config.py  # Colored agent logging
â”œâ”€â”€ .claude/
â”‚   â””â”€â”€ skills/
â”‚       â”œâ”€â”€ retriever.md   # Corpus coverage, API, index management
â”‚       â””â”€â”€ tax_expert.md  # Citation rules, faithfulness threshold, refusal policy
â”œâ”€â”€ data/
â”‚   â”œâ”€â”€ chroma_db/         # Vector index (auto-created on first run)
â”‚   â””â”€â”€ episodic_log.json
â”œâ”€â”€ tests/                 # Pytest suite (157 tests)
â”œâ”€â”€ CLAUDE.md              # Architecture, agent roles, routing rules, memory layers
â”œâ”€â”€ main.py                # CLI: uv run python main.py "..."
â”œâ”€â”€ demo.py                # Three-scenario headless demo
â”œâ”€â”€ app.py                 # Streamlit UI
â”œâ”€â”€ pyproject.toml
â””â”€â”€ .env.example
```

## Configuration

| Variable | Description |
|----------|-------------|
| `ANTHROPIC_API_KEY` | Required. Your Anthropic API key. |
| `LANGCHAIN_TRACING_V2` | Optional. Set to `true` to enable LangSmith tracing. |
| `LANGCHAIN_API_KEY` | Required if tracing is enabled. |

## Notes

- The Chroma index is built on first run and persisted to `data/chroma_db/`. Subsequent startups are fast.
- To update the corpus, edit `src/corpus.py` and run `python -c "from src.retriever import reset_index; reset_index()"`.
- The embedding model (`paraphrase-multilingual-MiniLM-L12-v2`) is downloaded automatically on first run (~120 MB).

## Development

```bash
uv sync                        # install deps incl. dev tools (ruff, mypy, pytest, pre-commit)
uv run pre-commit install      # once per clone: ruff + basic checks on every commit
uv run ruff check .            # lint
uv run ruff format .           # format (CI runs `ruff format --check .`)
uv run mypy                    # type-check src/ (config in pyproject; also a pre-commit hook)
uv run pytest -q               # tests
uv run pytest --cov=src        # tests + coverage report (missing lines per module)
uv run pytest --cov=src --cov-fail-under=95   # what CI runs: fails below 95% coverage
```

CI (`.github/workflows/ci.yml`) runs the same lint, format check, type check and tests on every push and pull request; the test step fails if total coverage drops below 95%.
`uv run pre-commit run --all-files` runs all hooks by hand; `data/` is excluded from the hooks.
