"""ForgeAI CLI: factory run + generic chat runner."""
from __future__ import annotations
import argparse, json
from pathlib import Path

from .factory import run_factory
from .llm import LLM
from .runner import AgentRunner, load_definition


def main():
    ap = argparse.ArgumentParser(prog="forgeai")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("run", help="Run the factory on a brief + docs folder")
    f.add_argument("--brief", required=True, help="Brief text or path to .txt")
    f.add_argument("--docs", required=True)
    f.add_argument("--out", required=True)
    f.add_argument("--interactive", action="store_true")
    c = sub.add_parser("chat", help="Chat with a generated agent")
    c.add_argument("--definition", required=True)
    c.add_argument("--docs", required=True)
    args = ap.parse_args()

    if args.cmd == "run":
        brief = Path(args.brief).read_text() if Path(args.brief).exists() else args.brief
        res = run_factory(brief, args.docs, args.out, args.interactive)
        print(json.dumps(res["scorecard"], indent=2))
        print(f"\nArtifacts in {res['out_dir']} — see report.md")
    else:
        defn = load_definition(args.definition)
        runner = AgentRunner(defn, args.docs, LLM())
        print(f"Forge agent v{defn['version']} ready. Type 'exit' to quit.")
        while True:
            q = input("You: ").strip()
            if q.lower() in {"exit", "quit"}:
                break
            if q:
                r = runner.answer(q)
                print(f"Agent: {r['answer']}\n  sources: {r['sources']}\n")


if __name__ == "__main__":
    main()
