"""Streamlit demo.   streamlit run app.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import streamlit as st  # noqa: E402

from askagent.config import settings  # noqa: E402
from askagent.graph import ask  # noqa: E402

st.set_page_config(page_title="AskAgent: FAST Campus Assistant", page_icon="🎓")
st.title("AskAgent")
st.caption("Answers from FAST-NUCES rules, handbooks, fees, programmes and the 2026 calendars, with citations.")

use_crag = st.sidebar.toggle("Corrective RAG (V3)", value=settings.use_crag)
show_trace = st.sidebar.toggle("Show agent trace", value=True)
st.sidebar.write(f"Backend: `{settings.llm_backend}` · model: `{settings.llm_model}`")

question = st.text_input("Your question", placeholder="Can I still withdraw from a course on 9 December 2026?")
if question:
    with st.spinner("Thinking..."):
        state = ask(question, use_crag=use_crag)
    st.markdown(f"**Route:** `{state.get('route')}`")
    st.write(state["answer"])
    if state.get("chunks"):
        st.subheader("Sources")
        for i, c in enumerate(state["chunks"], 1):
            with st.expander(f"[{i}] {c['title']} - {c.get('heading', '')} (score {c['score']})"):
                st.write(c["text"])
                st.caption(f"{c['source_url']} · {c['document_date']}")
    for i, r in enumerate(state.get("tool_results", []), 1):
        st.info(f"[T{i}] {r['tool']}: {r.get('result', r.get('error'))}")
    if show_trace:
        st.subheader("Trace")
        st.code("\n".join(state.get("trace", [])))
