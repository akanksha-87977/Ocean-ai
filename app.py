"""ForgeAI web UI (Streamlit) — factory runner + generated-agent chat.

Run: streamlit run app.py
"""
import json
from pathlib import Path

import streamlit as st

from forgeai.factory import run_factory
from forgeai.llm import LLM
from forgeai.runner import AgentRunner, load_definition

st.set_page_config(page_title="ForgeAI — Agent Factory", layout="wide")
st.title("ForgeAI — The Agent That Builds Agents")

tab1, tab2 = st.tabs(["🏭 Run Factory", "💬 Chat with Generated Agent"])

with tab1:
    brief = st.text_area("Brief (one paragraph)", height=100,
                         value="I need an assistant that answers HR policy questions for shore staff...")
    docs = st.text_input("Documents folder", value="demos/demo1_hr/docs")
    out = st.text_input("Output folder", value="artifacts/run1")
    if st.button("▶ Run Factory"):
        with st.spinner("Running intake → generate → eval → judge → optimise..."):
            res = run_factory(brief, docs, out)
        st.success(f"Done. Artifacts in `{out}`")
        st.json(res["scorecard"])
        st.markdown(res["report"])

with tab2:
    defn_path = st.text_input("Agent definition JSON", value="artifacts/run1/agent_definition.json")
    docs2 = st.text_input("Documents folder (for chat)", value="demos/demo1_hr/docs")
    if st.button("Load agent"):
        st.session_state["runner"] = AgentRunner(load_definition(defn_path), docs2, LLM())
        st.success("Agent loaded.")
    if "runner" in st.session_state:
        q = st.text_input("Ask the agent:")
        if st.button("Ask") and q:
            r = st.session_state["runner"].answer(q)
            st.write(r["answer"])
            st.caption(f"Sources: {r['sources']}")
