"""
dutch-tax-crag · Streamlit UI

Run with:
    uv run streamlit run app.py
"""

from __future__ import annotations

import logging
import math
import os
import time

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# ── Page config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="dutch-tax-crag · Dutch Tax Advisor",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Styling ───────────────────────────────────────────────────────────────────

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Crimson+Text:ital,wght@0,400;0,600;1,400&family=JetBrains+Mono:wght@400;500&display=swap');

/* ── Typography ── */
h1, h2, h3, h4 {
    font-family: 'Crimson Text', Georgia, serif !important;
}
h1 { font-size: 2.6rem !important; letter-spacing: -0.01em; }

[data-testid="stChatMessageContent"] p,
[data-testid="stMarkdownContainer"] p {
    font-family: 'Crimson Text', Georgia, serif;
    font-size: 1.05rem;
    line-height: 1.75;
}

pre, code, .stCode {
    font-family: 'JetBrains Mono', monospace !important;
}

/* ── Agent log ── */
.agent-line {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.8rem;
    padding: 2px 0;
    line-height: 1.5;
}
.tag-supervisor { color: #c678dd; font-weight: 600; }
.tag-retriever  { color: #56b6c2; font-weight: 600; }
.tag-grader     { color: #e5c07b; font-weight: 600; }
.tag-rewriter   { color: #61afef; font-weight: 600; }
.tag-generator  { color: #98c379; font-weight: 600; }
.tag-critic     { color: #e06c75; font-weight: 600; }

/* ── Pipeline stepper ── */
.pipeline-stepper {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0;
    margin: 0.5rem 0 1rem;
    padding: 0.75rem 0.5rem;
    background: #161925;
    border-radius: 8px;
    border: 1px solid #2d3148;
}
.step-node {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 5px;
    min-width: 58px;
}
.step-icon {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.9rem;
    line-height: 1;
}
.step-pending .step-icon {
    background: #1a1d2e;
    border: 2px solid #2d3148;
    color: #3a3f5c;
}
.step-active .step-icon {
    background: #1a2a4a;
    border: 2px solid #4a9eff;
    color: #4a9eff;
    box-shadow: 0 0 10px rgba(74,158,255,0.25);
}
.step-complete .step-icon {
    background: #1a2d1a;
    border: 2px solid #5cb85c;
    color: #5cb85c;
}
.step-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.58rem;
    text-align: center;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #3a3f5c;
    white-space: nowrap;
}
.step-active .step-label  { color: #4a9eff; }
.step-complete .step-label { color: #5cb85c; }
.step-connector {
    flex: 1;
    height: 2px;
    background: #2d3148;
    min-width: 6px;
    max-width: 28px;
    margin-bottom: 20px;
}
.step-connector.done { background: #5cb85c; }

/* ── Rewrite delta ── */
.rewrite-delta {
    background: #141929;
    border: 1px solid #2d3a5c;
    border-left: 3px solid #61afef;
    border-radius: 6px;
    padding: 0.75rem 1rem;
    margin: 0.4rem 0;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.8rem;
}
.rewrite-header {
    color: #61afef;
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    font-weight: 600;
    margin-bottom: 0.5rem;
}
.rewrite-before {
    color: #e06c75;
    background: rgba(224,108,117,0.08);
    padding: 3px 7px;
    border-radius: 3px;
    margin: 2px 0;
}
.rewrite-arrow {
    color: #555;
    padding: 2px 7px;
    font-size: 1rem;
}
.rewrite-after {
    color: #98c379;
    background: rgba(152,195,121,0.08);
    padding: 3px 7px;
    border-radius: 3px;
    margin: 2px 0;
}

/* ── Chunk cards ── */
.chunk-box {
    background: #1e2030;
    border: 1px solid #2d3148;
    border-radius: 6px;
    padding: 0.6rem 0.9rem;
    margin: 0.3rem 0;
    font-size: 0.85rem;
}

/* ── Score colours ── */
.score-good { color: #98c379; font-weight: bold; font-size: 1.1rem; }
.score-warn { color: #e5c07b; font-weight: bold; font-size: 1.1rem; }
.score-bad  { color: #e06c75; font-weight: bold; font-size: 1.1rem; }
</style>
""",
    unsafe_allow_html=True,
)

# ── Pipeline stepper ──────────────────────────────────────────────────────────

_PIPELINE_STEPS = [
    ("SUPERVISOR", "🎯", "Supervisor"),
    ("RETRIEVER", "🔍", "Retriever"),
    ("GRADER", "⚖", "Grader"),
    ("REWRITER", "✏", "Rewriter"),
    ("GENERATOR", "📝", "Generator"),
    ("CRITIC", "🔬", "Critic"),
]

_AGENT_ICONS = {
    "SUPERVISOR": ("🎯", "tag-supervisor"),
    "RETRIEVER": ("🔍", "tag-retriever"),
    "GRADER": ("⚖️", "tag-grader"),
    "REWRITER": ("✏️", "tag-rewriter"),
    "GENERATOR": ("📝", "tag-generator"),
    "CRITIC": ("🔬", "tag-critic"),
}


def _render_stepper(completed: set[str], current: str) -> str:
    parts: list[str] = []
    for i, (agent, icon, label) in enumerate(_PIPELINE_STEPS):
        if agent in completed:
            cls, display = "step-complete", "✓"
        elif agent == current:
            cls, display = "step-active", icon
        else:
            cls, display = "step-pending", icon

        aria = "completed" if agent in completed else ("active" if agent == current else "pending")
        parts.append(
            f'<div class="step-node {cls}">'
            f'<div class="step-icon" aria-label="{label}: {aria}">{display}</div>'
            f'<div class="step-label">{label}</div>'
            f"</div>"
        )
        if i < len(_PIPELINE_STEPS) - 1:
            done = "done" if agent in completed else ""
            parts.append(f'<div class="step-connector {done}"></div>')

    return (
        '<nav class="pipeline-stepper" role="progressbar" aria-label="Pipeline progress">'
        + "".join(parts)
        + "</nav>"
    )


# ── Faithfulness gauge ────────────────────────────────────────────────────────


def _render_gauge(score: float, is_flagged: bool) -> str:
    pct = int(score * 100)
    color = "#e06c75" if is_flagged else ("#e5c07b" if score < 0.85 else "#98c379")

    r = 72
    cx, cy = 100, 90
    arc_len = math.pi * r  # semicircle length ≈ 226.2
    filled = score * arc_len

    # Needle: angle 180° (score=0, left) → 0° (score=1, right)
    angle_rad = math.radians((1.0 - score) * 180.0)
    needle_r = r - 10
    nx = cx + needle_r * math.cos(angle_rad)
    ny = cy - needle_r * math.sin(angle_rad)

    flag_line = (
        f'<text x="{cx}" y="{cy - 42}" text-anchor="middle" '
        f'font-family="JetBrains Mono,monospace" font-size="9" fill="#e06c75">⚠ FLAGGED</text>'
        if is_flagged
        else ""
    )

    return (
        '<div style="display:flex;justify-content:center;">'
        f'<svg width="200" height="112" viewBox="0 0 200 112" xmlns="http://www.w3.org/2000/svg"'
        f' role="img" aria-label="Faithfulness score: {pct}%">'
        # track
        f'<path d="M {cx - r},{cy} A {r},{r} 0 0,1 {cx + r},{cy}"'
        f' fill="none" stroke="#2d3148" stroke-width="13" stroke-linecap="round"/>'
        # score arc
        f'<path d="M {cx - r},{cy} A {r},{r} 0 0,1 {cx + r},{cy}"'
        f' fill="none" stroke="{color}" stroke-width="13" stroke-linecap="round"'
        f' stroke-dasharray="{filled:.1f} {arc_len:.1f}"/>'
        # needle
        f'<line x1="{cx}" y1="{cy}" x2="{nx:.1f}" y2="{ny:.1f}"'
        f' stroke="{color}" stroke-width="3" stroke-linecap="round"/>'
        # pivot
        f'<circle cx="{cx}" cy="{cy}" r="5" fill="{color}"/>'
        # score number
        f'<text x="{cx}" y="{cy - 22}" text-anchor="middle"'
        f' font-family="JetBrains Mono,monospace" font-size="24" font-weight="bold" fill="{color}">{pct}%</text>'
        + flag_line
        +
        # axis labels
        f'<text x="{cx - r + 4}" y="{cy + 14}" text-anchor="middle"'
        f' font-family="JetBrains Mono,monospace" font-size="8" fill="#444">0%</text>'
        f'<text x="{cx + r - 4}" y="{cy + 14}" text-anchor="middle"'
        f' font-family="JetBrains Mono,monospace" font-size="8" fill="#444">100%</text>'
        # caption
        f'<text x="{cx}" y="{cy + 14}" text-anchor="middle"'
        f' font-family="JetBrains Mono,monospace" font-size="8" letter-spacing="2" fill="#555">FAITHFULNESS</text>'
        "</svg></div>"
    )


# ── Agent log handler ─────────────────────────────────────────────────────────


class _StreamlitHandler(logging.Handler):
    """Streams agent log records into Streamlit placeholders as HTML."""

    def __init__(
        self,
        log_ph: st.delta_generator.DeltaGenerator,
        stepper_ph: st.delta_generator.DeltaGenerator,
    ) -> None:
        super().__init__()
        self._log_ph = log_ph
        self._stepper_ph = stepper_ph
        self._html_lines: list[str] = []
        self._completed: set[str] = set()
        self._current: str = ""

    def emit(self, record: logging.LogRecord) -> None:
        agent = getattr(record, "agent", "SYSTEM")

        if agent != self._current:
            if self._current:
                self._completed.add(self._current)
            self._current = agent
            self._stepper_ph.markdown(
                _render_stepper(self._completed, self._current),
                unsafe_allow_html=True,
            )

        icon, css = _AGENT_ICONS.get(agent, ("•", ""))
        msg = self.format(record)
        line = (
            f'<div class="agent-line">{icon} <span class="{css}">[{agent:<10}]</span> {msg}</div>'
        )
        self._html_lines.append(line)
        self._log_ph.markdown("\n".join(self._html_lines), unsafe_allow_html=True)

    def finalize(self) -> None:
        if self._current:
            self._completed.add(self._current)
        self._stepper_ph.markdown(_render_stepper(self._completed, ""), unsafe_allow_html=True)


def _run_with_live_log(query: str) -> dict:
    """Run supervisor.route() while streaming the stepper and agent logs."""
    from src.supervisor import route

    stepper_ph = st.empty()
    stepper_ph.markdown(_render_stepper(set(), ""), unsafe_allow_html=True)
    log_ph = st.empty()

    handler = _StreamlitHandler(log_ph, stepper_ph)
    handler.setFormatter(logging.Formatter("%(message)s"))

    root = logging.getLogger("dutch_tax_crag")
    root.setLevel(logging.INFO)
    root.addHandler(handler)
    try:
        result = route(query)
    finally:
        handler.finalize()
        root.removeHandler(handler)

    return result


# ── Session state ─────────────────────────────────────────────────────────────

if "history" not in st.session_state:
    st.session_state.history = []
if "api_key_ok" not in st.session_state:
    st.session_state.api_key_ok = bool(os.environ.get("ANTHROPIC_API_KEY"))

# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## ⚖️ dutch-tax-crag")
    st.caption("Dutch Tax Advisor · Corrective RAG")
    st.divider()

    api_key_input = st.text_input(
        "Anthropic API key",
        type="password",
        value=os.environ.get("ANTHROPIC_API_KEY", ""),
        help="Required. Set in .env or paste here.",
    )
    if api_key_input:
        os.environ["ANTHROPIC_API_KEY"] = api_key_input
        st.session_state.api_key_ok = True

    st.divider()
    st.markdown("**Agent pipeline**")
    st.markdown(
        """
<div style="font-size:0.8rem;line-height:1.9;font-family:'JetBrains Mono',monospace;">
🎯 <b>Supervisor</b> — classify &amp; route<br>
🔍 <b>Retriever</b> — vector search<br>
⚖️ <b>Grader</b> — relevance per chunk<br>
✏️ <b>Rewriter</b> — query refinement<br>
📝 <b>Generator</b> — answer synthesis<br>
🔬 <b>Critic</b> — faithfulness score
</div>
""",
        unsafe_allow_html=True,
    )

    st.divider()

    if st.button("🗑️ Clear history"):
        st.session_state.history = []
        st.rerun()

    st.divider()

    try:
        from src.memory import get_stats

        stats = get_stats()
        if stats["total_queries"] > 0:
            st.markdown("**Session stats**")
            c1, c2 = st.columns(2)
            c1.metric("Queries", stats["total_queries"])
            c2.metric("Flagged", stats["flagged"])
            st.metric("Avg faithfulness", f"{stats['avg_faithfulness']:.0%}")
    except Exception:
        pass

    st.divider()
    st.caption("Wet IB 2001 · Wet OB 1968 · Wet VPB 1969 · Wet LB 1964 · AWR")

# ── Main ──────────────────────────────────────────────────────────────────────

st.title("⚖️ Dutch Tax Advisor")
st.caption("Multi-agent CRAG · Supervisor · Retriever · Generator · Critic")

with st.expander("💡 Example questions", expanded=False):
    examples = [
        "Wat zijn de btw-tarieven in Nederland?",
        "Hoe werkt de deelnemingsvrijstelling voor een bv?",
        "Wanneer is er sprake van een aanmerkelijk belang?",
        "Wat is de bijtelling voor een elektrische auto van de zaak?",
        "Hoe werkt de werkkostenregeling en wat is de vrije ruimte?",
        "Hoe wordt box 3 belast na het Kerstarrest?",
        "Wat zijn de regels voor de kleineondernemersregeling?",
        "Wat is het tarief voor vennootschapsbelasting in 2024?",
    ]
    cols = st.columns(2)
    for i, ex in enumerate(examples):
        if cols[i % 2].button(ex, key=f"ex_{i}", use_container_width=True):
            st.session_state["prefill"] = ex

query = st.chat_input("Stel uw belastingvraag… / Ask your tax question…")
if "prefill" in st.session_state:
    query = st.session_state.pop("prefill")

# ── Run pipeline ──────────────────────────────────────────────────────────────

if query:
    if not st.session_state.api_key_ok:
        st.error("Set your Anthropic API key in the sidebar first.")
        st.stop()

    from src.memory import cache_get, cache_put, log_query, session_add

    cached = cache_get(query)

    with st.chat_message("user"):
        st.write(query)

    with st.chat_message("assistant"):
        if cached:
            st.info("📦 Returning cached answer")
            result = {
                "answer": cached["answer"],
                "refusal": False,
                "state": cached,
                "domain": "tax",
            }
        else:
            with st.status("Running agent pipeline…", expanded=True) as status:
                t0 = time.time()
                try:
                    result = _run_with_live_log(query)
                    elapsed = time.time() - t0
                    label = "Refused" if result["refusal"] else f"Done in {elapsed:.1f}s"
                    status.update(label=label, state="complete", expanded=False)
                except Exception as e:
                    status.update(label="Pipeline error", state="error")
                    st.error(str(e))
                    st.stop()

            if not result["refusal"] and result.get("state"):
                state = result["state"]
                cache_put(query, state)
                log_query(state)
                session_add(query, state["answer"])

        # ── Answer ────────────────────────────────────────────────────────────

        st.markdown(result["answer"])

        if not result["refusal"] and result.get("state"):
            state = result["state"]
            score = state["hallucination_score"]
            is_flagged = state["is_flagged"]

            # ── Rewrite delta ─────────────────────────────────────────────────

            rewrites = state.get("rewrites") or []
            if rewrites:
                st.divider()
                for i, rw in enumerate(rewrites, 1):
                    header = f"✏️ Query rewrite {i}" if len(rewrites) > 1 else "✏️ Query rewritten"
                    st.markdown(
                        f'<div class="rewrite-delta">'
                        f'<div class="rewrite-header">{header}</div>'
                        f'<div class="rewrite-before">"{rw["original"]}"</div>'
                        f'<div class="rewrite-arrow">↓</div>'
                        f'<div class="rewrite-after">"{rw["rewritten"]}"</div>'
                        f"</div>",
                        unsafe_allow_html=True,
                    )

            # ── Faithfulness gauge ────────────────────────────────────────────

            st.divider()
            col_gauge, col_meta = st.columns([1, 1])

            with col_gauge:
                st.markdown(_render_gauge(score, is_flagged), unsafe_allow_html=True)

            with col_meta:
                st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
                if is_flagged:
                    st.warning(
                        "⚠️ Below faithfulness threshold — answer substituted with safe fallback."
                    )
                else:
                    st.success("Faithfulness verified ✓")

                meta = []
                if state.get("rewrite_count", 0):
                    meta.append(f"✏️ {state['rewrite_count']} rewrite(s)")
                if cached:
                    meta.append("📦 cached")
                if meta:
                    st.caption("  ·  ".join(meta))

            # ── Chunks expander ───────────────────────────────────────────────

            if state.get("chunks"):
                with st.expander(f"Retrieved chunks ({len(state['chunks'])})", expanded=False):
                    for chunk, grade in zip(state["chunks"], state.get("grades", []), strict=False):
                        is_rel = grade == "RELEVANT"
                        badge = "🟢 RELEVANT" if is_rel else "🔴 IRRELEVANT"
                        st.markdown(
                            f'<div class="chunk-box">'
                            f"<b>{chunk['source']} – {chunk['article']}</b>"
                            f"&nbsp; {badge}"
                            f'&nbsp; <span style="color:#666">sim={chunk["score"]:.3f}</span>'
                            f'<br/><em style="color:#aaa">{chunk["title"]}</em>'
                            f'<p style="margin-top:0.4rem;color:#ccc">{chunk["text"][:350]}…</p>'
                            f"</div>",
                            unsafe_allow_html=True,
                        )

        st.session_state.history.append({"query": query, "result": result})

# ── Previous exchanges ────────────────────────────────────────────────────────

if len(st.session_state.history) > 1:
    st.divider()
    st.caption(f"Previous exchanges this session ({len(st.session_state.history) - 1})")
    for item in reversed(st.session_state.history[:-1]):
        with st.expander(item["query"][:80], expanded=False):
            st.write(item["result"]["answer"])
