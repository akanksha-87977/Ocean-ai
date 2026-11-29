"""Stage 8: Generic chat runner — loads ANY agent definition and runs it.

Retrieval-grounded answering: retrieve excerpts, then answer extractively
(offline) or via LLM (when a backend is available). Tools in the definition
are invoked when the question matches their trigger.
"""
from __future__ import annotations
import json, re
from pathlib import Path

from .llm import LLM
from .retrieval import Retriever, load_documents
from .tools import REGISTRY


class AgentRunner:
    def __init__(self, definition: dict, docs_dir: str | Path, llm: LLM | None = None):
        self.defn = definition
        self.docs_dir = Path(docs_dir)
        self.llm = llm or LLM()
        r = definition.get("retrieval", {})
        self.chunks, _ = load_documents(docs_dir, r.get("chunk_size", 600), r.get("overlap", 80))
        self.retriever = Retriever(self.chunks)
        self.top_k = r.get("top_k", 4)
        self.min_score = r.get("min_score", 0.05)

    def answer(self, question: str) -> dict:
        hits = self.retriever.search(question, self.top_k, self.min_score)
        sources = [c.source for c, _ in hits]
        tool_results = self._maybe_use_tools(question)
        if not hits and not tool_results:
            return {"answer": self.defn["output_contract"]["refusal_template"],
                    "sources": [], "tool_results": [], "refused": True}
        context = "\n\n".join(f"[{c.source}] {c.text[:900]}" for c, _ in hits)
        if self.llm.backend == "deterministic":
            ans = self._extractive_answer(question, hits)
        else:
            sys = self.defn["system_prompt"]
            user = f"Question: {question}\n\nExcerpts:\n{context}\n\nTool results: {tool_results}\n\nAnswer with citations [source: filename]."
            ans = self.llm.complete(sys, user)
        return {"answer": ans, "sources": sources, "tool_results": tool_results,
                "refused": "can't answer" in ans.lower() or "cannot answer" in ans.lower()}

    def _extractive_answer(self, question: str, hits) -> str:
        # Extractive: return top sentences from best chunk(s) + citations.
        lines = []
        for c, s in hits[:2]:
            # CSV chunks: prefer rows matching query terms (e.g. part numbers).
            if c.source.endswith(".csv"):
                qwords = set(re.findall(r"[a-z0-9\-]+", question.lower()))
                rows = [ln for ln in c.text.splitlines() if ln.strip()]
                ranked = sorted(rows, key=lambda x: -len(qwords & set(re.findall(r"[a-z0-9\-]+", x.lower()))))
                for ln in ranked[:2]:
                    if ln.strip():
                        lines.append(f"{ln.strip()} [source: {c.source}]")
                continue
            sents = re.split(r"(?<=[.!?])\s+", c.text.replace("\n", " "))
            qwords = set(re.findall(r"[a-z0-9]{4,}", question.lower()))
            ranked = sorted(sents, key=lambda x: -len(qwords & set(re.findall(r"[a-z0-9]{4,}", x.lower()))))
            for s in ranked[:2]:
                if len(s.strip()) > 20:
                    lines.append(f"{s.strip()} [source: {c.source}]")
        if not lines:
            return self.defn["output_contract"]["refusal_template"]
        return "\n".join(lines[:3])

    def _maybe_use_tools(self, question: str) -> list[dict]:
        out = []
        tools = self.defn.get("tools", [])
        q = question.lower()
        if "csv_lookup" in tools and any(k in q for k in ["price", "stock", "part", "supplier", "cost", "lookup"]):
            out.append(REGISTRY["csv_lookup"]["fn"](question, self.docs_dir))
        if "calculator" in tools and re.search(r"\d+\s*[+\-*/]\s*\d+", question):
            expr = re.search(r"[\d\s+\-*/().]+", question).group(0)
            out.append(REGISTRY["calculator"]["fn"](expr))
        if "weather" in tools and "weather" in q:
            out.append(REGISTRY["weather"]["fn"]("Chennai"))
        if "current_date" in tools and any(k in q for k in ["today", "date", "deadline"]):
            out.append(REGISTRY["current_date"]["fn"]())
        return out


def load_definition(path: str | Path) -> dict:
    return json.loads(Path(path).read_text())
