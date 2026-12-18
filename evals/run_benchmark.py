from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "evals"))

from baselines import retrieval_only_answer
from covenant_resolver.agent import CovenantAgent


def percentile(values: list[float], fraction: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round(fraction * (len(ordered) - 1))))
    return round(ordered[index], 3)


def score_variant(agent: CovenantAgent, variant: str) -> dict:
    answered_total = 0
    answered_correct = 0
    citation_total = 0
    citation_correct = 0
    abstain_expected = 0
    abstain_correct = 0
    false_answers = 0
    latencies: list[float] = []

    for question in agent.dataset.questions:
        if variant == "full_system":
            started = time.perf_counter()
            result = agent.answer(question)
            latency = (time.perf_counter() - started) * 1000
            citation = result.get("citation") or {}
            if not citation and result.get("citations"):
                citation = result["citations"][0]
            source_id = citation.get("source_id")
            status = result["status"]
            value = result["value"]
        else:
            method = {"vector_only": "tfidf", "bm25_only": "bm25", "hybrid_no_resolver": "hybrid"}[variant]
            result = retrieval_only_answer(agent, question, method)
            latency = result["latency_ms"]
            source_id = result["source_id"]
            status = result["status"]
            value = result["value"]
        latencies.append(latency)

        if question["expected_status"] == "abstained":
            abstain_expected += 1
            if status == "abstained":
                abstain_correct += 1
            else:
                false_answers += 1
            continue
        answered_total += 1
        if status == "answered" and value is not None and abs(value - question["expected_value"]) <= 0.01:
            answered_correct += 1
        if status == "answered":
            citation_total += 1
            if source_id == question["expected_source_id"]:
                citation_correct += 1

    return {
        "conflict_resolution_accuracy": round(answered_correct / max(answered_total, 1), 4),
        "answered_correct": answered_correct,
        "answered_total": answered_total,
        "citation_source_precision": round(citation_correct / max(citation_total, 1), 4),
        "abstention_recall": round(abstain_correct / max(abstain_expected, 1), 4),
        "false_answer_rate_on_unsupported": round(false_answers / max(abstain_expected, 1), 4),
        "latency_p50_ms": percentile(latencies, 0.50),
        "latency_p95_ms": percentile(latencies, 0.95),
        "latency_mean_ms": round(statistics.mean(latencies), 3) if latencies else 0.0,
    }


def main() -> None:
    agent = CovenantAgent()
    report = {
        "dataset": {
            "borrowers": len(agent.dataset.borrowers),
            "documents": len(agent.dataset.documents),
            "extracted_records": len(agent.records),
            "chunks": len(agent.chunks),
            "questions": len(agent.dataset.questions),
            "answered_questions": sum(
                1 for q in agent.dataset.questions if q["expected_status"] == "answered"
            ),
            "abstention_questions": sum(
                1 for q in agent.dataset.questions if q["expected_status"] == "abstained"
            ),
        },
        "variants": {
            variant: score_variant(agent, variant)
            for variant in ["vector_only", "bm25_only", "hybrid_no_resolver", "full_system"]
        },
    }
    output = ROOT / "evals" / "report.json"
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
