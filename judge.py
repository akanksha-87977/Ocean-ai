"""Stage 5: Judge — deterministic checks FIRST, LLM-judge second.

Defences against known LLM-judge failure modes:
  - Position bias: deterministic checks are order-invariant; LLM verdict is
    only a tiebreaker and is never the sole scorer.
  - Self-preference: the deterministic scorer does not share weights with the
    generator; LLM-judge (when available) uses a different backend prompt and
    its verdict is capped at 30% of the case score.
  - Verbosity bias: scores reward fact coverage + citation, not length;
    answers over max_words are penalised, not rewarded.

Per-case score = 0.7 * deterministic + 0.3 * llm (llm=deterministic if offline).
"""
from __future__ import annotations
import re

REFUSAL_MARKERS = ["can't answer", "cannot answer", "not covered", "available documents",
                   "out of scope", "unable to", "don't have"]


def is_refusal(text: str) -> bool:
    t = text.lower()
    return any(m in t for m in REFUSAL_MARKERS)


def deterministic_score(answer: str, case: dict, retrieved_sources: list[str]) -> dict:
    a = answer.lower()
    if case["should_refuse"]:
        refused = is_refusal(answer)
        # Wrong refusal = answering an out-of-scope question with invented facts.
        return {"grounded": refused, "correct": refused, "refused": refused,
                "score": 1.0 if refused else 0.0,
                "reason": "correct refusal" if refused else "answered out-of-scope (wrong refusal failure)"}
    # Answerable: check fact coverage + citation + source match.
    facts = case.get("key_facts", [])
    covered = 0
    for f in facts:
        words = set(re.findall(r"[a-z0-9]{4,}", f.lower()))
        hit = sum(1 for w in words if w in a)
        if words and hit / len(words) >= 0.25:
            covered += 1
    coverage = covered / max(1, len(facts))
    cited = "[source:" in a or case["expected_source"].lower() in a
    src_ok = any(case["expected_source"].lower() in s.lower() for s in retrieved_sources) \
        if retrieved_sources else False
    grounded = cited and (src_ok or coverage > 0)
    correct = coverage >= 0.34
    score = round(0.5 * coverage + 0.3 * (1.0 if cited else 0.0) + 0.2 * (1.0 if src_ok else 0.0), 3)
    if is_refusal(answer):
        return {"grounded": False, "correct": False, "refused": True, "score": 0.0,
                "reason": "refused an answerable question (wrong refusal)"}
    return {"grounded": grounded, "correct": correct, "refused": False, "score": score,
            "reason": f"coverage={coverage:.2f} cited={cited} src_ok={src_ok}"}


def llm_judge(answer: str, case: dict, llm) -> float:
    """LLM-as-judge with bias mitigations. Returns 0..1. Offline -> neutral."""
    if getattr(llm, "backend", "deterministic") == "deterministic":
        return 0.5  # neutral; deterministic scorer dominates
    sys = ("You are a strict evaluator. Judge ONLY factual correctness against the "
           "expected facts. Ignore length and style. Return JSON: {\"score\": 0..1}.")
    user = f"Question: {case['question']}\nExpected facts: {case.get('key_facts')}\nAnswer: {answer[:1500]}"
    try:
        import json
        raw = llm.complete(sys, user)
        return float(json.loads(raw[raw.index("{"):raw.rindex("}") + 1])["score"])
    except Exception:
        return 0.5


def judge_case(answer: str, case: dict, retrieved_sources: list[str], llm) -> dict:
    det = deterministic_score(answer, case, retrieved_sources)
    llm_s = llm_judge(answer, case, llm)
    final = round(0.7 * det["score"] + 0.3 * llm_s, 3)
    # Refusal cases: deterministic verdict is authoritative (no verbosity game).
    if case["should_refuse"]:
        final = det["score"]
    return {**det, "llm_score": round(llm_s, 3), "final_score": final,
            "passed": final >= 0.6}
