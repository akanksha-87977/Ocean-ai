# Demo Document Synthesis Prompts

Demo documents were LLM-synthesised (no real company data) using these prompts,
then manually reviewed for internal consistency. Originals are committed under
`demos/*/docs/` as .txt (PDF-equivalent content; convert with pandoc if PDFs needed).

## Demo 1 — HR policies
> "Write a realistic 5-section HR policy document for a shipping company (OceanAI),
> shore staff, effective 2026. Include specific numbers (days, percentages, deadlines)
> so retrieval and eval generation can be tested. Sections: [leave / payroll / grievance]."

## Demo 2 — Ship spares
> "Write a realistic supplier terms document + maintenance guide for ship spares
> procurement, with specific prices, lead times, warranty periods and inspection
> intervals. Also produce a 12-row spares catalogue CSV with part numbers SP-XXXX."

## Factory generation prompts (executed by forgeai/)
See `forgeai/intake.py`, `forgeai/generator.py`, `forgeai/evalgen.py`, `forgeai/judge.py`
for the exact system/user prompts used at each stage. All prompts are logged per run
in `llm_log.jsonl` (hashed system prompt + full user prompt + response).
