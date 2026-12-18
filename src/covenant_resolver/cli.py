from __future__ import annotations

import argparse
import json

from .agent import CovenantAgent


def main() -> None:
    parser = argparse.ArgumentParser(prog="covenant-resolver")
    parser.add_argument("question", help="Natural language covenant question")
    parser.add_argument("--query-date", default="2026-06-30")
    args = parser.parse_args()
    agent = CovenantAgent()
    print(json.dumps(agent.answer_text(args.question, args.query_date), indent=2))


if __name__ == "__main__":
    main()
