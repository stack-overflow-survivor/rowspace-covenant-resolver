from __future__ import annotations

import re

from .dataset import COVENANT
from .schemas import CovenantRecord, Document

LIMIT_PATTERN = re.compile(
    r"maximum total net debt to EBITDA ratio (?:is|was|of) ([0-9]+(?:\.[0-9]+)?)\s*x\b",
    re.IGNORECASE,
)
ACTUAL_PATTERN = re.compile(
    r"reported total net debt to EBITDA ratio (?:is|was) ([0-9]+(?:\.[0-9]+)?)\s*x\b",
    re.IGNORECASE,
)
DEFINITION_PATTERN = re.compile(r"definition (DEF_[A-Z]+)")
PERIOD_PATTERN = re.compile(r"period ending ([0-9]{4}-[0-9]{2}-[0-9]{2})")
EFFECTIVE_PATTERN = re.compile(r"effective ([0-9]{4}-[0-9]{2}-[0-9]{2})")

SOURCE_CONFIDENCE = {
    "credit_agreement": 0.99,
    "amendment": 0.99,
    "compliance_certificate": 0.97,
    "lender_email": 0.85,
    "borrower_deck": 0.88,
    "internal_memo": 0.90,
}


def _sentence_span(text: str, start: int, end: int) -> tuple[int, int, str]:
    left = text.rfind(". ", 0, start)
    left = 0 if left < 0 else left + 2
    right = text.find(".", end)
    right = len(text) if right < 0 else right + 1
    return left, right, text[left:right].strip()


def _field_after(pattern: re.Pattern, text: str, start: int, fallback: str | None) -> str | None:
    window = text[start:start + 220]
    match = pattern.search(window)
    return match.group(1) if match else fallback


def extract_records(document: Document) -> list[CovenantRecord]:
    """Extract covenant records with exact source spans.

    Pattern extraction keeps the benchmark reproducible offline. A model
    adapter can sit behind this interface for messier phrasing, but every
    record still needs a span before it enters the store.
    """
    records: list[CovenantRecord] = []
    for field_type, pattern in [("limit", LIMIT_PATTERN), ("actual", ACTUAL_PATTERN)]:
        for match in pattern.finditer(document.text):
            span_start, span_end, span_text = _sentence_span(
                document.text, match.start(), match.end()
            )
            definition_id = _field_after(DEFINITION_PATTERN, document.text, match.start(), "DEF_STD")
            period_end = _field_after(PERIOD_PATTERN, document.text, match.start(), None)
            effective_date = _field_after(
                EFFECTIVE_PATTERN, document.text, match.start(), document.document_date
            )
            records.append(CovenantRecord(
                borrower_id=document.borrower_id,
                borrower_name=document.borrower_name,
                covenant_type=COVENANT,
                field_type=field_type,
                value=float(match.group(1)),
                unit="x",
                period_end=period_end if field_type == "actual" else None,
                effective_date=effective_date or document.document_date,
                definition_id=definition_id or "DEF_STD",
                source_type=document.source_type,
                source_id=document.source_id,
                page_number=document.page_number,
                span_start=span_start,
                span_end=span_end,
                span_text=span_text,
                supersedes_source_id=document.supersedes_source_id,
                confidence=SOURCE_CONFIDENCE.get(document.source_type, 0.80),
            ))
    return records


def extract_all(documents: list[Document]) -> list[CovenantRecord]:
    records: list[CovenantRecord] = []
    for document in documents:
        records.extend(extract_records(document))
    return records
