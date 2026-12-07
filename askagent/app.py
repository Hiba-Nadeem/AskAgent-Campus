"""Streamlit demo. Run with: streamlit run app.py"""
import sys
import re
import html
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import streamlit as st  # noqa: E402

from askagent.config import settings  # noqa: E402
from askagent.graph import ask  # noqa: E402
from ui_theme import apply_theme, citation_chips, hero, trace_step  # noqa: E402

st.set_page_config(page_title="AskAgent | FAST-NUCES", page_icon="🎓", layout="centered", initial_sidebar_state="expanded")
apply_theme()

with st.sidebar:
    logo_column = st.columns([1, 2, 1])[1]
    with logo_column:
        st.image(str(Path(__file__).parent / "Fast logo.png"), width=96)
    st.markdown("<div class='aa-sidebar-brand'>FAST<span>·</span>NUCES</div>", unsafe_allow_html=True)
    use_crag = st.toggle("Corrective RAG (V3)", value=settings.use_crag)
    show_trace = st.toggle("Show agent trace", value=True)
    st.markdown(
        "<div class='aa-sidebar-meta'><span>MODELS</span>"
        f"<div>Answer <b>{html.escape(settings.llm_model.split('/')[-1])}</b></div>"
        f"<div>Agents <b>{html.escape(settings.llm_model_fast.split('/')[-1])}</b></div>"
        "<div>Search <b>MiniLM-L6-v2</b></div>"
        f"<div>API <b>{html.escape(settings.llm_backend.title())}</b></div></div>",
        unsafe_allow_html=True,
    )

hero()

SAMPLE_QUESTIONS = [
    ("q01", "What is the deadline to withdraw from a course?", "Document answer in the saved evaluation"),
    ("q16", "I got A in a 3 credit course, B+ in a 3 credit course and C in a 4 credit course. What is my SGPA?", "Calculator question in the saved evaluation"),
    ("q27", "What will the tuition fee per credit hour be in 2028?", "The corpus cannot answer this future fee question"),
    ("q13", "Can I get a retake exam if I miss my final because I am going for Umrah?", "Known V3 failure case: the exclusion heading was lost"),
]


def choose_sample(sample_question):
    st.session_state["question_input"] = sample_question


st.markdown("<div class='aa-examples-title'>TRY A QUESTION</div>", unsafe_allow_html=True)
for left, right in ((SAMPLE_QUESTIONS[0], SAMPLE_QUESTIONS[1]),
                    (SAMPLE_QUESTIONS[2], SAMPLE_QUESTIONS[3])):
    columns = st.columns(2)
    for column, (sample_id, sample_question, hint) in zip(columns, (left, right)):
        with column:
            st.button(sample_question, key=f"sample_{sample_id}", help=hint,
                      on_click=choose_sample, args=(sample_question,), use_container_width=True)
st.markdown("<div class='aa-examples-note'>Select a question, choose V2 or V3 in the sidebar, then press Ask.</div>", unsafe_allow_html=True)

with st.form("askagent_question", clear_on_submit=False):
    col_question, col_ask = st.columns([5, 1], vertical_alignment="bottom")
    with col_question:
        question = st.text_input(
            "Your question",
            placeholder="Ask a question about FAST-NUCES rules, courses or deadlines...",
            label_visibility="collapsed",
            key="question_input",
        )
    with col_ask:
        submitted = st.form_submit_button("Ask", type="primary", use_container_width=True)

if submitted:
    if not question.strip():
        st.warning("Enter a question to get started.")
    else:
        with st.spinner("Checking FAST sources and preparing an answer..."):
            state = ask(question.strip(), use_crag=use_crag)

        st.markdown(f"<div class='aa-route'>Route · {state.get('route', 'unknown')}</div>", unsafe_allow_html=True)
        with st.container(border=True):
            # Citations are shown as source chips below the answer. Remove both document
            # markers ([1], [2]...) and tool markers ([T1], [T2]...) from answer prose.
            answer = re.sub(r"\s*\[\s*T?\d+[^\]]*\]", "", state.get("answer", "No answer was returned.")).strip()
            st.markdown(answer)
            chips = []
            for chunk in state.get("chunks", []):
                title = chunk.get("title", "FAST source")
                heading = chunk.get("heading", "")
                chips.append(f"{title} · {heading}" if heading else title)
            for result in state.get("tool_results", []):
                chips.append(f"Tool · {result.get('tool', 'calculation')}")
            if chips:
                citation_chips(chips)

        if state.get("chunks"):
            with st.expander(f"Source passages ({len(state['chunks'])})"):
                for i, chunk in enumerate(state["chunks"], 1):
                    st.markdown(f"**[{i}] {chunk.get('title', 'FAST source')}**")
                    if chunk.get("heading"):
                        st.caption(chunk["heading"])
                    st.write(chunk.get("text", ""))
                    details = " · ".join(
                        value for value in (chunk.get("document_date"), chunk.get("source_url")) if value
                    )
                    if details:
                        st.caption(details)
                    if i < len(state["chunks"]):
                        st.divider()

        if show_trace:
            with st.container(key="agent_trace"):
                st.markdown("**Agent trace**")
                for item in state.get("trace", []):
                    if "out_of_scope" in item or "give_up" in item:
                        status = "warn"
                    elif "error" in item.lower() or "unsupported" in item.lower():
                        status = "fail"
                    else:
                        status = "ok"
                    title, _, detail = item.partition(" -> ")
                    if not detail:
                        title, _, detail = item.partition(": ")
                    trace_step(title, detail, status)

st.markdown(
    "<div class='aa-footer'>FAST-NUCES Campus Assistant <span>·</span> "
    "Undergraduate rules and 2026 campus information</div>",
    unsafe_allow_html=True,
)
