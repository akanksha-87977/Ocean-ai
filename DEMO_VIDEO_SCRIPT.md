# Demo Video Script (target: 5–6 minutes)

Record with OBS / screen recorder. Show terminal + Streamlit UI. Keep it
live — run everything, don't fake it.

## [0:00–0:40] Intro — the problem
"Hi, I'm [name]. ForgeAI is a factory that builds agents. You give it a
one-paragraph brief and a folder of documents. It interviews you, drafts an
agent, generates its own tests, judges the results, fixes failures, and
ships the agent with an honest quality report. I built it to distrust its
own pipeline — every stage has a check that catches it lying."

## [0:40–1:30] Demo 1 — HR assistant (factory run, live)
Run:
```
python -m forgeai.cli run --brief demos/demo1_hr/brief.txt --docs demos/demo1_hr/docs --out artifacts/demo1_hr
```
Narrate while it runs:
- "Stage 1: intake interviewer inspects 3 policy docs, asks 5 questions
  (auto-answered here, interactive with --interactive)."
- "Stage 2: groundability guard — PASS, all brief topics supported."
- "Stage 3: generator attaches NO tools — correct, the brief says no tools."
- "Stage 4: eval generator creates 21 cases from the docs themselves."
- "Stages 5–6: judge + critic loop. Watch the score: 76 → 81 → 90."
Open `report.md`: "And here's the honest part — 2 cases still fail:
one wrong refusal, one hallucination. The factory explains why instead of
claiming 100%."

## [1:30–2:30] Demo 1 — chat with the generated agent
```
python -m forgeai.cli chat --definition artifacts/demo1_hr/agent_definition.json --docs demos/demo1_hr/docs
```
Ask: "How many days of annual leave do I get?" → grounded answer with
[source: leave_policy.txt]. Ask: "What's the weather?" → clean refusal.
"Same definition format runs any agent — that's the generic runner."

## [2:30–3:45] Demo 2 — ship spares (different brief, different tools)
Run factory on demo2_spares. Key talking point:
"Notice the brief says 'must refuse weather forecasts' — and the factory
correctly does NOT attach the weather tool. It attaches only csv_lookup
and calculator. Tool over-attachment is a factory defect, and my negation
guard catches it. Score plateaus at 95% — the loop is honest about that
too; the same fix stops paying, so the budget stops it."

Chat: "What is the price of SP-1001?" → catalogue row with citation.

## [3:45–4:45] Under the hood (code tour, fast)
- `judge.py`: deterministic-first scoring; LLM-judge capped at 30% with
  position/self-preference/verbosity defences.
- `optimizer.py`: 4 failure categories, one surgical fix per iteration.
- `llm.py`: Ollama → OpenAI → offline fallback. "No API keys needed —
  that's deliberate, so it runs unattended at review."
- `evalgen.py`: eval set generated from chunks, not hand-written.

## [4:45–5:30] Streamlit UI + close
`streamlit run app.py` — run factory + chat in browser.
Close: "Two full demo runs with complete artifacts are in the repo.
ForgeAI is built for the unseen brief: generic pipeline, offline-capable,
honest about its failures. Thank you."

## Recording checklist
- [ ] Terminal font large enough to read
- [ ] Run BOTH factories live (don't pre-record results)
- [ ] Show report.md for both demos
- [ ] Show at least one refusal + one grounded answer per agent
- [ ] Total length 3–8 minutes
