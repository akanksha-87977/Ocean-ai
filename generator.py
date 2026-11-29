"""Stage 3: Agent generator — produces a declarative agent definition.

Definition is plain YAML/JSON: system prompt, retrieval params, tool list,
output contract, guardrails. The generic runner loads ANY such definition.
"""
from __future__ import annotations
import json
from pathlib import Path

from .llm import LLM
from .tools import select_tools

REFUSAL = ("I can't answer that from the available documents. "
           "Please ask about a topic covered in the documents, or contact the relevant team.")


def generate(requirements: dict, brief: str, docs_dir: str | Path, llm: LLM,
             version: int = 1) -> dict:
    tools = select_tools(brief, requirements)
    sys = "You are an agent designer. Return a system prompt only, no JSON."
    user = (f"Requirements: {json.dumps(requirements)}\nBrief: {brief}\n"
            f"Tools available: csv_lookup, calculator, weather, current_date. "
            f"Selected tools: {tools or 'none'}. Write a system prompt that: answers only "
            f"from retrieved excerpts, cites sources, refuses out-of-scope, uses tools only if listed.")
    prompt = llm.complete(sys, user).strip()
    if len(prompt) < 40:  # deterministic fallback sanity
        prompt = ("You are a helpful assistant. Answer ONLY from the retrieved document "
                  "excerpts below. Cite the source document for every claim. If the "
                  "excerpts do not cover the question, refuse politely. Be concise "
                  f"({requirements.get('tone', 'professional')} tone).")
    definition = {
        "name": "forge-agent",
        "version": version,
        "system_prompt": prompt,
        "retrieval": {"chunk_size": 600, "overlap": 80, "top_k": 4, "min_score": 0.05},
        "tools": tools,
        "output_contract": {
            "format": "plain text with source citations like [source: filename]",
            "max_words": 250,
            "require_citations": True,
            "refusal_template": REFUSAL,
        },
        "guardrails": {
            "grounded_only": True,
            "refuse_out_of_scope": True,
            "must_refuse_topics": requirements.get("must_refuse", []),
        },
        "requirements_ref": requirements.get("scope", "")[:200],
    }
    return definition


def save_definition(definition: dict, path: str | Path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(definition, indent=2))
