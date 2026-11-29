# ForgeAI — The Agent That Builds Agents

**OceanAI Jr. GenAI Engineer Campus Recruitment — GenAI Assignment**

ForgeAI takes a one-paragraph brief + a folder of documents and autonomously
produces a working, tested agent: system prompt, retrieval config, tool
selection, output contract, and an auto-generated evaluation set — then
improves itself through a critic–optimizer loop until evals pass or the
iteration budget (3 fixes) runs out. It ships with an honest quality report.

> Design principle: **distrust your own pipeline.** Every stage has a check
> that catches it lying — groundability guard, deterministic judge, tool
> over-attachment penalty, and a report that states what still fails.

## Quick start (works offline, no API keys)

```bash
pip install -r requirements.txt

# Run the factory on Demo 1 (HR assistant)
python -m forgeai.cli run --brief demos/demo1_hr/brief.txt \
  --docs demos/demo1_hr/docs --out artifacts/demo1_hr

# Chat with the generated agent
python -m forgeai.cli chat --definition artifacts/demo1_hr/agent_definition.json \
  --docs demos/demo1_hr/docs

# Web UI (factory + chat)
streamlit run app.py

# Tests
python -m pytest tests/ -v
```

**LLM backends** (auto-detected, in order): Ollama local model
(`OLLAMA_MODEL`, default `llama3.1:8b`) → OpenAI API (`OPENAI_API_KEY`) →
deterministic offline fallback (extractive, template-driven, never invents
facts). The factory runs unattended with zero keys — important for the
unseen-brief review. Every LLM call is logged to `llm_log.jsonl`.

## How the 9 requirements are met

| # | Requirement | Where |
|---|---|---|
| 1 | Intake interviewer (≤5 questions, structured requirements doc) | `forgeai/intake.py` → `requirements.json/.md` |
| 2 | Groundability guard (flags unsupported brief demands pre-generation) | `forgeai/intake.py::groundability_check` |
| 3 | Agent generator (declarative definition: prompt, retrieval, tools, contract) | `forgeai/generator.py` → `agent_definition.json` |
| 4 | Eval generator (≥20 generated cases: answerable + OOS + edge, with grounding) | `forgeai/evalgen.py` → `eval_set.json`; prompts in `prompts/` |
| 5 | Judge (deterministic-first, LLM-judge with bias defences) | `forgeai/judge.py` |
| 6 | Critic–optimizer loop (≤3 targeted fixes, full change log) | `forgeai/optimizer.py` → `iteration_log.json` |
| 7 | Honest reporting (scorecard + what-still-fails) | `forgeai/factory.py::_report` → `report.md` |
| 8 | Runnable product (generic chat runner loads ANY definition) | `forgeai/runner.py`, `forgeai/cli.py chat` |
| 9 | Two full demonstrations, artifacts committed | `demos/` + `artifacts/demo1_hr`, `artifacts/demo2_spares` |

### Judge bias defences (Req 5)
- **Position bias:** deterministic checks are order-invariant; LLM verdict is
  only a 30% tiebreaker, never the sole scorer.
- **Self-preference:** deterministic scorer shares no weights with the
  generator; LLM-judge verdict is capped and refusal cases are scored
  deterministically only.
- **Verbosity bias:** scoring rewards fact coverage + citation, penalises
  over-length answers — longer is not better.

### Failure taxonomy (Req 6)
`retrieval_miss` (right doc not retrieved) · `prompt_defect` (retrieved but
answer poor) · `hallucination` (ungrounded/invented) · `wrong_refusal`
(refused answerable / answered OOS). Each iteration applies ONE surgical fix
(e.g. `top_k`/`min_score` tuning, grounding rule) — never full regeneration.

### Tool registry (4 tools, attach only what's needed)
`csv_lookup` · `calculator` (sandboxed) · `weather` (keyless open-meteo) ·
`current_date`. Selection uses the brief only, with a negation guard:
"must refuse … weather forecasts" does **not** attach the weather tool.
Over-attachment is treated as a factory defect (see Demo 1: `tools: []`).

## Demo results (offline backend)

| Demo | Brief | Tools attached | Score trajectory |
|---|---|---|---|
| Demo 1 — HR policy assistant | Leave/payroll/grievance, no tools | `[]` ✓ | 76% → 76% → 81% → **90%** |
| Demo 2 — Ship-spares procurement | Catalogue lookup + totals | `[csv_lookup, calculator]` ✓ | 95% plateau (1 stubborn wrong-refusal) |

Demo 2's plateau is reported honestly: the loop keeps applying the same
fix with no gain — a known limitation of templated eval questions on short
docs. With a live LLM backend, scores typically improve; the loop is
backend-agnostic.

## Project layout

```
forgeai/      factory pipeline (intake, generator, evalgen, judge, optimizer, runner, factory, cli)
demos/        demo1_hr/ (3 policy docs) + demo2_spares/ (catalogue CSV + 2 docs), briefs
artifacts/    complete run artifacts for both demos (requirements, definitions, eval sets, logs, scorecards, reports)
prompts/      generation + synthesis prompts (committed per assignment)
tests/        smoke tests (tool selection, eval minimum, judge, optimizer)
app.py        Streamlit UI (stretch goal)
```

## Stretch goals attempted
- ✅ UI + hosting-ready (Streamlit app; deploy to Streamlit Cloud/HF Spaces)
- ✅ Budget enforcement (max 3 iterations, early stop on convergence)
- ✅ Human checkpoint available via `--interactive` (requester answers the
  5 interview questions before generation)

## Honest limitations
- Offline fallback answering is extractive (best sentences + citations) —
  fluent synthesis needs a live LLM backend.
- Eval questions are templated from chunk text, so scores are optimistic;
  the report says so. Real-world accuracy will differ.
- TF-IDF retrieval is lexical; semantic search (embeddings) would help
  paraphrased queries.
