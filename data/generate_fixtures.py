from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from covenant_resolver.dataset import build_dataset
from covenant_resolver.extract import extract_all


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )


def main() -> None:
    dataset = build_dataset()
    fixtures = ROOT / "data" / "fixtures"
    fixtures.mkdir(parents=True, exist_ok=True)
    write_jsonl(fixtures / "documents.jsonl", [doc.to_dict() for doc in dataset.documents])
    write_jsonl(fixtures / "questions.jsonl", dataset.questions)
    write_jsonl(
        fixtures / "ground_truth.jsonl",
        [record.to_dict() for record in extract_all(dataset.documents)],
    )
    print(f"Wrote {len(dataset.documents)} documents and {len(dataset.questions)} questions.")


if __name__ == "__main__":
    main()
