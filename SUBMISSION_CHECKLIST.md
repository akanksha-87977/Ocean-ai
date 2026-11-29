# Submission Checklist — ForgeAI (Deadline: Mon 30 Nov 2026, 8:00 AM)

## Deliverables required
- [ ] GitHub repository link (this project, pushed)
- [ ] Recorded demo video link (3–8 mins) — script in DEMO_VIDEO_SCRIPT.md
- [ ] Hosted app link (if any) — Streamlit app in app.py

## Before pushing to GitHub
- [ ] `pip install -r requirements.txt` works on a fresh machine
- [ ] `python -m pytest tests/ -v` — all pass
- [ ] Both demo factories re-run cleanly:
  - `python -m forgeai.cli run --brief demos/demo1_hr/brief.txt --docs demos/demo1_hr/docs --out artifacts/demo1_hr`
  - `python -m forgeai.cli run --brief demos/demo2_spares/brief.txt --docs demos/demo2_spares/docs --out artifacts/demo2_spares`
- [ ] Chat runner works for both agents
- [ ] Artifacts present: requirements, agent_definition (+v2–v4), eval_set,
      eval_results_iter1–4, iteration_log, scorecard, report.md/json, llm_log
- [ ] Prompts committed (prompts/ + code prompts + llm_log.jsonl)
- [ ] README.md, DEMO_VIDEO_SCRIPT.md present
- [ ] No API keys / secrets in repo (offline mode needs none)

## Hosting (stretch goal — pick one free tier)
- Streamlit Community Cloud: push to GitHub → share.streamlit.io → app.py
- Hugging Face Spaces: Streamlit SDK space with app.py + requirements.txt
- Record the hosted URL here: ______________________

## Originality note (per assignment instructions)
- Code and docs were written for this assignment; demo documents are
  LLM-synthesised fictional policies (no real company data).
- Do not copy-paste AI output verbatim into any report — rewrite in your
  own words, and personalise the demo video narration.

## Review-day readiness (unseen brief)
- [ ] Factory runs with zero API keys (deterministic fallback)
- [ ] `--interactive` available if reviewers want to answer interview Qs
- [ ] Generic runner loads any agent_definition.json
