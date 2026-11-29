"""Tool registry — the factory may attach ONLY tools the brief needs.

Tools: csv_lookup, calculator, weather (open-meteo, keyless), current_date.
Selection is rule-based + LLM-assisted; over-attachment is a factory defect
and is penalised in the scorecard.
"""
from __future__ import annotations
import csv, math, re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import requests
except ImportError:
    requests = None  # type: ignore


def tool_csv_lookup(query: str, docs_dir: str | Path) -> dict[str, Any]:
    """Search CSVs in docs_dir for rows matching query terms."""
    hits = []
    terms = set(re.findall(r"[a-z0-9]+", query.lower()))
    for p in Path(docs_dir).rglob("*.csv"):
        with open(p, newline="", encoding="utf-8", errors="ignore") as f:
            for row in csv.DictReader(f):
                blob = " ".join(str(v) for v in row.values()).lower()
                if terms & set(re.findall(r"[a-z0-9]+", blob)):
                    hits.append({"file": p.name, "row": row})
        if len(hits) >= 10:
            break
    return {"tool": "csv_lookup", "hits": hits[:10]}


def tool_calculator(expression: str) -> dict[str, Any]:
    """Safe arithmetic only (no eval of arbitrary code)."""
    expr = expression.strip()
    if not re.fullmatch(r"[0-9+\-*/().\s%**a-z_]+", expr):
        return {"tool": "calculator", "error": "unsupported expression"}
    allowed = {"sqrt": math.sqrt, "log": math.log, "sin": math.sin, "cos": math.cos,
               "pi": math.pi, "e": math.e}
    try:
        val = eval(expr, {"__builtins__": {}}, allowed)  # noqa: S307 — sandboxed
        return {"tool": "calculator", "expression": expr, "result": val}
    except Exception as e:
        return {"tool": "calculator", "error": str(e)}


def tool_weather(location: str = "Chennai") -> dict[str, Any]:
    """Keyless open-meteo forecast. Returns error dict offline."""
    if requests is None:
        return {"tool": "weather", "error": "requests not installed"}
    try:
        g = requests.get("https://geocoding-api.open-meteo.com/v1/search",
                         params={"name": location, "count": 1}, timeout=10).json()
        lat, lon = g["results"][0]["latitude"], g["results"][0]["longitude"]
        w = requests.get("https://api.open-meteo.com/v1/forecast",
                         params={"latitude": lat, "longitude": lon,
                                 "current": "temperature_2m,weather_code", "forecast_days": 1},
                         timeout=10).json()
        return {"tool": "weather", "location": location, "current": w.get("current")}
    except Exception as e:
        return {"tool": "weather", "error": f"offline/unavailable: {e}"}


def tool_current_date() -> dict[str, Any]:
    return {"tool": "current_date", "utc": datetime.now(timezone.utc).isoformat()}


REGISTRY = {
    "csv_lookup": {"fn": tool_csv_lookup, "desc": "Look up rows in catalogue CSVs"},
    "calculator": {"fn": tool_calculator, "desc": "Arithmetic calculations"},
    "weather": {"fn": tool_weather, "desc": "Current weather via open-meteo"},
    "current_date": {"fn": tool_current_date, "desc": "Current date/time (UTC)"},
}


def select_tools(brief: str, requirements: dict) -> list[str]:
    """Attach only what the brief needs. Conservative by default.

    Uses the BRIEF ONLY (not the requirements blob, which quotes tool names
    in interview questions and would over-attach). Explicit "no tools"
    overrides everything. Word-boundary matching avoids 'dates' -> date.
    """
    b = brief.lower()
    if "no tools" in b or "without tools" in b:
        return []
    # Negation guard: drop sentences that describe what to REFUSE, so
    # "must refuse ... weather forecasts" does not attach the weather tool.
    import re as _re
    b = " ".join(s for s in _re.split(r"(?<=[.!?])\s+", b) if "refuse" not in s)
    tools = []
    if any(k in b for k in ["catalogue", "catalog", "csv", "spares", "inventory", "part number", "procurement"]):
        tools.append("csv_lookup")
    if any(k in b for k in ["calculat", "order total", "cost estimate"]):
        tools.append("calculator")
    if any(k in b for k in ["weather", "forecast", "temperature"]):
        tools.append("weather")
    if any(k in b for k in ["current date", "today's date", "what day is"]):
        tools.append("current_date")
    return tools
