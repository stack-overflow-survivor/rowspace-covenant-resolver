from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any


@dataclass
class Document:
    source_id: str
    borrower_id: str
    borrower_name: str
    source_type: str
    document_date: str
    title: str
    text: str
    page_number: int = 1
    supersedes_source_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Chunk:
    chunk_id: str
    source_id: str
    borrower_id: str
    source_type: str
    text: str
    span_start: int
    span_end: int
    page_number: int = 1


@dataclass
class CovenantRecord:
    borrower_id: str
    borrower_name: str
    covenant_type: str
    field_type: str
    value: float
    unit: str
    period_end: str | None
    effective_date: str
    definition_id: str
    source_type: str
    source_id: str
    page_number: int
    span_start: int
    span_end: int
    span_text: str
    supersedes_source_id: str | None = None
    confidence: float = 0.98

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def citation(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "source_type": self.source_type,
            "page_number": self.page_number,
            "span_start": self.span_start,
            "span_end": self.span_end,
            "span_text": self.span_text,
        }


@dataclass
class RejectedCandidate:
    record: CovenantRecord
    reason: str
    score: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "value": self.record.value,
            "unit": self.record.unit,
            "source_id": self.record.source_id,
            "source_type": self.record.source_type,
            "effective_date": self.record.effective_date,
            "period_end": self.record.period_end,
            "definition_id": self.record.definition_id,
            "reason": self.reason,
            "score": self.score,
        }


@dataclass
class Resolution:
    status: str
    accepted: CovenantRecord | None = None
    rejected: list[RejectedCandidate] = field(default_factory=list)
    confidence: float = 0.0
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "value": self.accepted.value if self.accepted else None,
            "unit": self.accepted.unit if self.accepted else None,
            "confidence": round(self.confidence, 4),
            "reason": self.reason,
            "citation": self.accepted.citation() if self.accepted else None,
            "rejected": [item.to_dict() for item in self.rejected],
        }


def parse_date(value: str) -> date:
    return date.fromisoformat(value)
