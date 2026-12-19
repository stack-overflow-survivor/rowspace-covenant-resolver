from __future__ import annotations

import re
import time

from .calculate import breach_distance, headroom_percent
from .dataset import COVENANT, DEFINITION, Dataset, build_dataset
from .extract import extract_all
from .ingest import chunk_documents
from .resolve import resolve_field
from .retrieve import HybridIndex
from .verify import verify_claim, verify_headroom

DATE_PATTERN = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})")
PERIOD_END_PATTERN = re.compile(r"period ending ([0-9]{4}-[0-9]{2}-[0-9]{2})", re.IGNORECASE)
AS_OF_PATTERN = re.compile(r"as of ([0-9]{4}-[0-9]{2}-[0-9]{2})", re.IGNORECASE)


class CovenantAgent:
    """Tool orchestrator with deterministic routing in offline mode.

    Tools run in a fixed order. Search documents, resolve the field,
    calculate headroom, verify claims. Optional model routing can call
    the same tools, but trust decisions and arithmetic stay in code.
    """

    def __init__(self, dataset: Dataset | None = None):
        self.dataset = dataset or build_dataset()
        self.records = extract_all(self.dataset.documents)
        self.chunks = chunk_documents(self.dataset.documents)
        self.index = HybridIndex(self.chunks)
        self.borrowers = {item["borrower_id"]: item for item in self.dataset.borrowers}

    def search_documents(self, query: str, limit: int = 5, method: str = "hybrid") -> list[dict]:
        return [
            {
                "source_id": chunk.source_id,
                "source_type": chunk.source_type,
                "score": round(score, 6),
                "span_start": chunk.span_start,
                "span_end": chunk.span_end,
                "text": chunk.text,
            }
            for chunk, score in self.index.search(query, limit=limit, method=method)
        ]

    def answer(self, question: dict) -> dict:
        started = time.perf_counter()
        trace: list[str] = []
        borrower_id = question["borrower_id"]
        covenant_type = question.get("covenant_type", COVENANT)
        query_date = question.get("query_date", "2026-06-30")
        period_end = question.get("period_end")
        definition_id = question.get("definition_id", DEFINITION)
        ask = question.get("ask", "limit")

        trace.append("search_documents")
        evidence = self.search_documents(question.get("text", ""), limit=5)

        if ask in ("limit", "actual"):
            trace.append("resolve_field")
            resolution = resolve_field(
                self.records, borrower_id, covenant_type, ask,
                query_date, period_end, definition_id,
            )
            verification = None
            if resolution.accepted:
                trace.append("verify_claim")
                verification = verify_claim(resolution.accepted.value, resolution.accepted)
                if not verification["supported"]:
                    resolution.status = "abstained"
                    resolution.reason = "Claim verification failed. Answer blocked."
            result = {
                "status": resolution.status,
                "ask": ask,
                "borrower_id": borrower_id,
                "value": resolution.accepted.value if resolution.accepted and resolution.status == "answered" else None,
                "unit": resolution.accepted.unit if resolution.accepted else None,
                "confidence": round(resolution.confidence, 4),
                "reason": resolution.reason,
                "citation": resolution.accepted.citation() if resolution.accepted else None,
                "rejected": [item.to_dict() for item in resolution.rejected],
                "verification": verification,
            }
        elif ask == "headroom":
            trace.append("resolve_field:limit")
            limit_resolution = resolve_field(
                self.records, borrower_id, covenant_type, "limit",
                query_date, None, definition_id,
            )
            trace.append("resolve_field:actual")
            actual_resolution = resolve_field(
                self.records, borrower_id, covenant_type, "actual",
                query_date, period_end, definition_id,
            )
            if limit_resolution.accepted and actual_resolution.accepted:
                trace.append("calculate_headroom")
                value = headroom_percent(
                    limit_resolution.accepted.value, actual_resolution.accepted.value
                )
                trace.append("verify_headroom")
                verification = verify_headroom(
                    limit_resolution.accepted, actual_resolution.accepted
                )
                status = "answered" if verification["supported"] else "abstained"
                result = {
                    "status": status,
                    "ask": ask,
                    "borrower_id": borrower_id,
                    "value": value if status == "answered" else None,
                    "unit": "percent",
                    "limit": limit_resolution.accepted.value,
                    "actual": actual_resolution.accepted.value,
                    "breach_distance": breach_distance(
                        limit_resolution.accepted.value, actual_resolution.accepted.value
                    ),
                    "confidence": round(min(
                        limit_resolution.confidence, actual_resolution.confidence
                    ), 4),
                    "reason": "Headroom computed in code from resolved limit and actual values.",
                    "citations": [
                        limit_resolution.accepted.citation(),
                        actual_resolution.accepted.citation(),
                    ],
                    "rejected": (
                        [item.to_dict() for item in limit_resolution.rejected]
                        + [item.to_dict() for item in actual_resolution.rejected]
                    ),
                    "verification": verification,
                }
            else:
                result = {
                    "status": "abstained",
                    "ask": ask,
                    "borrower_id": borrower_id,
                    "value": None,
                    "unit": "percent",
                    "confidence": 0.0,
                    "reason": "Limit or actual value could not be resolved with cited evidence.",
                    "citations": [],
                    "rejected": (
                        [item.to_dict() for item in limit_resolution.rejected]
                        + [item.to_dict() for item in actual_resolution.rejected]
                    ),
                    "verification": None,
                }
        else:
            raise ValueError(f"Unknown ask type: {ask}")

        result["evidence"] = evidence
        result["tool_trace"] = trace
        result["latency_ms"] = round((time.perf_counter() - started) * 1000, 3)
        return result

    def answer_text(self, text: str, query_date: str = "2026-06-30") -> dict:
        borrower = None
        lowered = text.lower()
        for item in self.dataset.borrowers:
            if item["name"].lower() in lowered or item["alias"].lower() in lowered:
                borrower = item
                break
        if borrower is None:
            return {
                "status": "abstained",
                "value": None,
                "reason": "No known borrower found in the question.",
                "tool_trace": [],
                "latency_ms": 0.0,
            }
        if "headroom" in lowered:
            ask = "headroom"
        elif "reported" in lowered or "actual" in lowered:
            ask = "actual"
        else:
            ask = "limit"
        covenant_type = "interest_coverage" if "interest coverage" in lowered else COVENANT
        # A question can carry both dates. The period end selects the
        # certificate and the as of date selects the governing amendment,
        # so the two must never be read as one another.
        period_match = PERIOD_END_PATTERN.search(text)
        as_of_match = AS_OF_PATTERN.search(text)
        if as_of_match:
            query_date = as_of_match.group(1)
        if period_match:
            period_end = period_match.group(1)
        elif ask in ("actual", "headroom"):
            other_dates = [
                value for value in DATE_PATTERN.findall(text)
                if not as_of_match or value != as_of_match.group(1)
            ]
            period_end = other_dates[-1] if other_dates else "2026-03-31"
        else:
            period_end = "2026-03-31"
        return self.answer({
            "borrower_id": borrower["borrower_id"],
            "ask": ask,
            "covenant_type": covenant_type,
            "query_date": query_date,
            "period_end": period_end,
            "definition_id": DEFINITION,
            "text": text,
        })
