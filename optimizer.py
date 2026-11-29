"""Stage 6: Critic–optimizer loop (max 3 iterations, targeted fixes only).

Failure taxonomy:
  retrieval_miss  — right doc exists but wasn't retrieved (low src_ok)
  prompt_defect   — retrieved but answer poor (low coverage, cited)
  hallucination   — answered without grounding / invented (uncited, answered OOS)
  wrong_refusal   — refused something answerable, or answered something OOS

Fixes are surgical: adjust ONE knob per iteration, log before/after.
"""
from __future__ import annotations
import copy

MAX_ITERS = 3


def classify_failure(case: dict, verdict: dict) -> str | None:
    if verdict["passed"]:
        return None
    if case["should_refuse"] and not verdict.get("refused"):
        return "hallucination"
    if not case["should_refuse"] and verdict.get("refused"):
        return "wrong_refusal"
    if not verdict.get("grounded"):
        return "retrieval_miss"
    return "prompt_defect"


def apply_fix(definition: dict, failures: list[str]) -> tuple[dict, str]:
    """Apply ONE targeted fix based on dominant failure. Returns (new_defn, desc)."""
    new = copy.deepcopy(definition)
    counts = {f: failures.count(f) for f in set(failures)}
    dominant = max(counts, key=counts.get)
    r = new["retrieval"]
    if dominant == "retrieval_miss":
        r["top_k"] = min(8, r["top_k"] + 2)
        r["min_score"] = max(0.02, round(r["min_score"] - 0.02, 3))
        desc = f"retrieval_miss x{counts[dominant]}: top_k->{r['top_k']}, min_score->{r['min_score']}"
    elif dominant == "hallucination":
        new["system_prompt"] += (" STRICT RULE: never answer without a citation. "
                                 "If excerpts are insufficient, refuse. Do not invent numbers, names, or dates.")
        r["min_score"] = min(0.15, round(r["min_score"] + 0.03, 3))
        desc = f"hallucination x{counts[dominant]}: tightened grounding rule, min_score->{r['min_score']}"
    elif dominant == "wrong_refusal":
        new["system_prompt"] += (" If excerpts partially cover the question, answer the covered part "
                                 "and note the gap — do not refuse outright.")
        r["min_score"] = max(0.02, round(r["min_score"] - 0.02, 3))
        desc = f"wrong_refusal x{counts[dominant]}: partial-answer instruction, min_score->{r['min_score']}"
    else:  # prompt_defect
        new["system_prompt"] += (" Structure answers as: (1) direct answer, (2) supporting detail, "
                                 "(3) source citation. Keep under 250 words.")
        desc = f"prompt_defect x{counts[dominant]}: added answer-structure instruction"
    new["version"] = definition.get("version", 1) + 1
    return new, desc
