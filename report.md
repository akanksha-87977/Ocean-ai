# ForgeAI Quality Report

**LLM backend:** deterministic | **Calls:** 2
**Groundability:** PASS — All brief topics have document support.
**Tools attached:** none
**Final score:** 19/21 (90%)

## Scorecard
| Iter | Version | Passed | Score | Failures |
|---|---|---|---|---|
| 1 | v1 | 16/21 | 76% | {'wrong_refusal': 1, 'hallucination': 4} |
| 2 | v2 | 16/21 | 76% | {'wrong_refusal': 1, 'hallucination': 4} |
| 3 | v3 | 17/21 | 81% | {'wrong_refusal': 1, 'hallucination': 3} |
| 4 | v4 | 19/21 | 90% | {'wrong_refusal': 1, 'hallucination': 1} |

## Iteration log
- {'iteration': 1, 'change': 'hallucination x4: tightened grounding rule, min_score->0.08', 'score_before': 0.762}
- {'iteration': 2, 'change': 'hallucination x4: tightened grounding rule, min_score->0.11', 'score_before': 0.762}
- {'iteration': 3, 'change': 'hallucination x3: tightened grounding rule, min_score->0.14', 'score_before': 0.81}
- {'iteration': 4, 'change': 'none (converged or budget reached)'}

## What still fails (honest assessment)

- **wrong_refusal** x1: see `eval_results_iter4.json` for per-case detail.
- **hallucination** x1: see `eval_results_iter4.json` for per-case detail.

Likely causes: retrieval limits of TF-IDF on short docs, extractive answering without a live LLM, and eval questions templated from chunk text. With a live LLM backend (Ollama/OpenAI) scores typically improve; the loop above is backend-agnostic.

## How to run the generated agent

```bash
python -m forgeai.cli chat --definition <out>/agent_definition.json --docs <docs_dir>
```