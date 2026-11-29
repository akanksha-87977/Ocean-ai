"""Smoke tests — run with: python -m pytest tests/ -v"""
from forgeai import evalgen, judge, optimizer
from forgeai.tools import REGISTRY, select_tools


def test_tool_selection_hr_has_no_weather():
    tools = select_tools("HR policy assistant for shore staff", {})
    assert "weather" not in tools
    assert "csv_lookup" not in tools


def test_tool_selection_spares():
    tools = select_tools("spares catalogue lookup and calculator", {})
    assert "csv_lookup" in tools and "calculator" in tools


def test_calculator_safe():
    r = REGISTRY["calculator"]["fn"]("2+3*4")
    assert r["result"] == 14


def test_eval_set_minimum(tmp_path):
    (tmp_path / "a.txt").write_text("Leave is 24 days per year. " * 20)
    cases = evalgen.generate_eval_set(tmp_path, {"must_refuse": []})
    assert len(cases) >= 20
    assert any(c["should_refuse"] for c in cases)


def test_judge_refusal():
    case = {"should_refuse": True, "key_facts": [], "expected_source": "none", "question": "q"}
    v = judge.deterministic_score("I can't answer that from the available documents.", case, [])
    assert v["passed"] if "passed" in v else v["score"] == 1.0


def test_optimizer_fix_increments_version():
    defn = {"version": 1, "retrieval": {"top_k": 4, "min_score": 0.05}, "system_prompt": "x"}
    new, desc = optimizer.apply_fix(defn, ["retrieval_miss"] * 3)
    assert new["version"] == 2 and "retrieval" in desc
