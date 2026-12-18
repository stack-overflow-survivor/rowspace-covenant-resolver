from __future__ import annotations

from .schemas import CovenantRecord


def verify_claim(value: float, record: CovenantRecord, tolerance: float = 0.005) -> dict:
    """Check one numeric claim against its accepted record and span."""
    checks = {
        "value_matches_record": abs(value - record.value) <= tolerance,
        "span_contains_value": f"{record.value:.2f}x" in record.span_text,
        "span_has_offsets": record.span_end > record.span_start >= 0,
        "definition_present": bool(record.definition_id),
    }
    return {"supported": all(checks.values()), "checks": checks}


def verify_headroom(limit_record: CovenantRecord, actual_record: CovenantRecord) -> dict:
    checks = {
        "same_borrower": limit_record.borrower_id == actual_record.borrower_id,
        "same_covenant": limit_record.covenant_type == actual_record.covenant_type,
        "same_definition": limit_record.definition_id == actual_record.definition_id,
        "limit_span_contains_value": f"{limit_record.value:.2f}x" in limit_record.span_text,
        "actual_span_contains_value": f"{actual_record.value:.2f}x" in actual_record.span_text,
    }
    return {"supported": all(checks.values()), "checks": checks}
