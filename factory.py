"""ForgeAI orchestrator — runs the full factory pipeline end-to-end.

Pipeline: intake -> groundability -> generate -> evalgen -> [run -> judge ->
critic -> fix] x<=3 -> honest report. All artifacts written to out_dir.
"""
from __future__ import annotations
import json
from pathlib import Path

from . import intake, generator, evalgen, judge, optimizer
from .llm import LLM
from .runner import AgentRunner


def run_factory(brief: str, docs_dir: str | Path, out_dir: str | Path,
                interactive: bool = False, max_iters: int = optimizer.MAX_ITERS) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    llm = LLM(run_dir=out_dir)

    # 1-2. Intake + groundability
    req = intake.interview(brief, docs_dir, llm, interactive)
    guard = intake.groundability_check(brief, req, docs_dir)
    req["groundability"] = guard
    (out_dir / "requirements.json").write_text(json.dumps(req, indent=2))
    (out_dir / "requirements.md").write_text(_req_md(req, guard))

    # 3. Generate agent
    defn = generator.generate(req, brief, docs_dir, llm, version=1)
    generator.save_definition(defn, out_dir / "agent_definition.json")

    # 4. Eval set
    cases = evalgen.generate_eval_set(docs_dir, req)
    (out_dir / "eval_set.json").write_text(json.dumps(cases, indent=2))

    # 5-6. Judge + critic loop
    scorecard, log = [], []
    for it in range(1, max_iters + 2):  # initial run + up to max_iters fixes
        runner = AgentRunner(defn, docs_dir, llm)
        results, failures = [], []
        for case in cases:
            res = runner.answer(case["question"])
            v = judge.judge_case(res["answer"], case, res["sources"], llm)
            cat = optimizer.classify_failure(case, v)
            if cat:
                failures.append(cat)
            results.append({"case_id": case["id"], "type": case["type"],
                            "question": case["question"], "answer": res["answer"][:600],
                            "sources": res["sources"], **v, "failure_category": cat})
        passed = sum(1 for r in results if r["passed"])
        score = round(passed / max(1, len(results)), 3)
        entry = {"iteration": it, "version": defn["version"], "passed": passed,
                 "total": len(results), "score": score,
                 "failures_by_category": {f: failures.count(f) for f in set(failures)},
                 "tools": defn["tools"], "retrieval": defn["retrieval"]}
        scorecard.append(entry)
        (out_dir / f"eval_results_iter{it}.json").write_text(json.dumps(results, indent=2))
        if it > max_iters or not failures:
            log.append({"iteration": it, "change": "none (converged or budget reached)"})
            break
        defn, desc = optimizer.apply_fix(defn, failures)
        generator.save_definition(defn, out_dir / f"agent_definition_v{defn['version']}.json")
        log.append({"iteration": it, "change": desc, "score_before": score})
        entry["fix_applied"] = desc

    generator.save_definition(defn, out_dir / "agent_definition.json")
    (out_dir / "scorecard.json").write_text(json.dumps(scorecard, indent=2))
    (out_dir / "iteration_log.json").write_text(json.dumps(log, indent=2))
    report = _report(req, guard, defn, scorecard, log, llm)
    (out_dir / "report.md").write_text(report)
    (out_dir / "report.json").write_text(json.dumps(
        {"requirements": req, "groundability": guard, "final_definition": defn,
         "scorecard": scorecard, "iteration_log": log,
         "llm_backend": llm.backend, "llm_calls": llm.calls}, indent=2))
    return {"out_dir": str(out_dir), "scorecard": scorecard, "report": report}


def _req_md(req, guard) -> str:
    lines = ["# Requirements Document", "", f"**Scope:** {req.get('scope')}",
             f"**Audience:** {req.get('audience')}", f"**Tone:** {req.get('tone')}", "",
             "## Must answer", *[f"- {x}" for x in req.get("must_answer", [])], "",
             "## Must refuse", *[f"- {x}" for x in req.get("must_refuse", [])], "",
             f"## Groundability: {guard['verdict']}", guard["note"],
             f"Gaps: {guard['gaps'] or 'none'}", "", "## Interview log",
             *[f"- Q: {a['question']} A: {a['answer']}" for a in req.get("interview", [])]]
    return "\n".join(lines)


def _report(req, guard, defn, scorecard, log, llm) -> str:
    final = scorecard[-1]
    lines = ["# ForgeAI Quality Report", "",
             f"**LLM backend:** {llm.backend} | **Calls:** {llm.calls}",
             f"**Groundability:** {guard['verdict']} — {guard['note']}",
             f"**Tools attached:** {defn['tools'] or 'none'}",
             f"**Final score:** {final['passed']}/{final['total']} ({final['score']:.0%})", "",
             "## Scorecard", "| Iter | Version | Passed | Score | Failures |",
             "|---|---|---|---|---|"]
    for s in scorecard:
        lines.append(f"| {s['iteration']} | v{s['version']} | {s['passed']}/{s['total']} | "
                     f"{s['score']:.0%} | {s['failures_by_category']} |")
    lines += ["", "## Iteration log", *[f"- {e}" for e in log], "",
              "## What still fails (honest assessment)", ""]
    last_fail = final.get("failures_by_category", {})
    if not last_fail:
        lines.append("No failures in final iteration on the generated eval set. "
                     "Note: eval set is auto-generated; real-world accuracy will differ.")
    else:
        for cat, n in last_fail.items():
            lines.append(f"- **{cat}** x{n}: see `eval_results_iter{final['iteration']}.json` for per-case detail.")
        lines.append("")
        lines.append("Likely causes: retrieval limits of TF-IDF on short docs, extractive "
                     "answering without a live LLM, and eval questions templated from chunk text. "
                     "With a live LLM backend (Ollama/OpenAI) scores typically improve; "
                     "the loop above is backend-agnostic.")
    lines += ["", "## How to run the generated agent", "",
              "```bash", "python -m forgeai.cli chat --definition <out>/agent_definition.json --docs <docs_dir>", "```"]
    return "\n".join(lines)
