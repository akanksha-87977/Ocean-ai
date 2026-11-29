"""Stage 1+2: Intake interviewer + Groundability guard.

Interviewer: reads brief, inspects docs, asks at most 5 clarifying questions.
In non-interactive (unattended) mode it auto-answers from the brief and logs
the questions it *would* have asked. In interactive mode it prompts the user.

Groundability guard: flags brief demands the documents cannot support BEFORE
any agent is generated. A flagged gap becomes a must-refuse topic.
"""
from __future__ import annotations
import re
from pathlib import Path

from .llm import LLM

MAX_QUESTIONS = 5


def inspect_docs(docs_dir: str | Path) -> dict:
    docs_dir = Path(docs_dir)
    files = [p for p in docs_dir.rglob("*") if p.is_file()]
    total_words = 0
    for p in files:
        try:
            total_words += len(p.read_text(encoding="utf-8", errors="ignore").split())
        except Exception:
            pass
    return {"files": [p.name for p in files], "count": len(files), "words": total_words}


def interview(brief: str, docs_dir: str | Path, llm: LLM, interactive: bool = False) -> dict:
    info = inspect_docs(docs_dir)
    questions = [
        "Who is the primary audience for this agent?",
        "What tone should responses use (formal / friendly / technical)?",
        "Which topics MUST the agent answer?",
        "Which topics MUST the agent refuse or escalate?",
        "Are there tools the agent may use (catalogue lookup, calculator, weather, date)?",
    ]
    answers = []
    for q in questions[:MAX_QUESTIONS]:
        if interactive:
            ans = input(f"[ForgeAI] {q} ").strip() or "(no answer — using defaults)"
        else:
            ans = _auto_answer(q, brief)
        answers.append({"question": q, "answer": ans})

    # Ask LLM to structure requirements (falls back to template offline)
    sys = "You are a requirements analyst. Return JSON only."
    user = (f"Brief:\n{brief}\n\nDocuments ({info['count']} files, {info['words']} words): "
            f"{', '.join(info['files'])}\n\nInterview answers:\n" +
            "\n".join(f"- {a['question']} -> {a['answer']}" for a in answers) +
            "\n\nReturn JSON with keys: scope, audience, tone, must_answer, must_refuse.")
    raw = llm.complete(sys, user)
    try:
        import json
        req = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
    except Exception:
        req = {"scope": brief[:300], "audience": "As per brief",
               "tone": "Professional, concise", "must_answer": ["Document-covered questions"],
               "must_refuse": ["Out-of-scope questions"]}
    req["interview"] = answers
    req["docs_inspected"] = info
    return req


def _auto_answer(q: str, brief: str) -> str:
    b = brief.lower()
    if "audience" in q.lower():
        for k in ["shore staff", "crew", "hr", "procurement", "customer", "student", "employee"]:
            if k in b:
                return f"Primarily {k} (inferred from brief)"
        return "General users of the brief (inferred)"
    if "tone" in q.lower():
        return "Professional and concise (default)"
    if "must" in q.lower() and "answer" in q.lower():
        return "Topics explicitly mentioned in the brief"
    if "must" in q.lower() and ("refuse" in q.lower() or "escalate" in q.lower()):
        return "Anything not supported by the documents"
    return "Only tools clearly required by the brief"


def groundability_check(brief: str, requirements: dict, docs_dir: str | Path) -> dict:
    """Flag brief demands with no document support. Returns verdict + gaps."""
    docs_dir = Path(docs_dir)
    corpus = ""
    for p in docs_dir.rglob("*"):
        if p.is_file():
            try:
                corpus += " " + p.read_text(encoding="utf-8", errors="ignore").lower()
            except Exception:
                pass
    # Candidate topics: noun-ish phrases from brief (simple heuristic)
    topics = set(re.findall(r"\b(leave|salary|payroll|visa|weather|price|stock|supplier|warranty|training|promotion|grievance|harassment|insurance|pension|tax|travel|accommodation|medical|safety|emergency)\b", brief.lower()))
    gaps = [t for t in topics if t not in corpus]
    verdict = "PASS" if not gaps else "FLAGGED"
    if gaps:
        requirements.setdefault("must_refuse", []).extend(
            [f"{g} (no supporting documents — agent must refuse)" for g in gaps])
    return {"verdict": verdict, "gaps": sorted(gaps),
            "note": "Agent will refuse gap topics rather than hallucinate." if gaps
                    else "All brief topics have document support."}
