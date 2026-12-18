from __future__ import annotations

import re

from .schemas import CovenantRecord

RATIO_IN_SPAN = re.compile(r"([0-9]+(?:\.[0-9]+)?)\s*x\b")


def _span_contains_value(record: CovenantRecord) -> bool:
    # Source documents write the same ratio as 5x, 4.5x, or 4.750x, so
    # compare parsed numbers instead of one fixed text format.
    return any(
        abs(float(match.group(1)) - record.value) <= 0.005
        for match in RATIO_IN_SPAN.finditer(record.span_text)
    )


def verify_claim(value: float, record: CovenantRecord, tolerance: float = 0.005) -> dict:
    """Check one numeric claim against its accepted record and span."""
    checks = {
        "value_matches_record": abs(value - record.value) <= tolerance,
        "span_contains_value": _span_contains_value(record),
        "span_has_offsets": record.span_end > record.span_start >= 0,
        "definition_present": bool(record.definition_id),
    }
    return {"supported": all(checks.values()), "checks": checks}


def verify_headroom(limit_record: CovenantRecord, actual_record: CovenantRecord) -> dict:
    checks = {
        "same_borrower": limit_record.borrower_id == actual_record.borrower_id,
        "same_covenant": limit_record.covenant_type == actual_record.covenant_type,
        "same_definition": limit_record.definition_id == actual_record.definition_id,
        "limit_span_contains_value": _span_contains_value(limit_record),
        "actual_span_contains_value": _span_contains_value(actual_record),
    }
    return {"supported": all(checks.values()), "checks": checks}
