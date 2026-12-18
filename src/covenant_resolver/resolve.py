from __future__ import annotations

from .schemas import CovenantRecord, RejectedCandidate, Resolution, parse_date

# Authority depends on field type. The agreement governs the limit.
# The compliance certificate governs the reported actual value.
AUTHORITY = {
    "limit": {
        "amendment": 100.0,
        "credit_agreement": 95.0,
        "compliance_certificate": 55.0,
        "lender_email": 45.0,
        "borrower_deck": 30.0,
        "internal_memo": 25.0,
    },
    "actual": {
        "compliance_certificate": 100.0,
        "lender_email": 50.0,
        "borrower_deck": 40.0,
        "internal_memo": 35.0,
        "amendment": 20.0,
        "credit_agreement": 20.0,
    },
}

TIE_MARGIN = 0.01


def _score(record: CovenantRecord, query_date: str) -> float:
    authority = AUTHORITY[record.field_type].get(record.source_type, 10.0)
    age_days = (parse_date(query_date) - parse_date(record.effective_date)).days
    recency = max(0.0, 5.0 - age_days / 365.0)
    return authority + recency + record.confidence


def resolve_field(
    records: list[CovenantRecord],
    borrower_id: str,
    covenant_type: str,
    field_type: str,
    query_date: str,
    period_end: str | None = None,
    definition_id: str = "DEF_STD",
) -> Resolution:
    """Resolve one covenant field with hard filters before scoring.

    Scoring never rescues a record with the wrong borrower, wrong period,
    wrong definition, or a future effective date. A tie at the top returns
    an abstention with both candidates surfaced.
    """
    relevant = [
        record for record in records
        if record.borrower_id == borrower_id
        and record.covenant_type == covenant_type
        and record.field_type == field_type
    ]
    if not relevant:
        return Resolution(
            status="abstained",
            reason="No records match the borrower, covenant, and field type.",
        )

    effective_superseded = {
        record.supersedes_source_id
        for record in relevant
        if record.supersedes_source_id
        and parse_date(record.effective_date) <= parse_date(query_date)
    }

    survivors: list[tuple[float, CovenantRecord]] = []
    rejected: list[RejectedCandidate] = []
    for record in relevant:
        if parse_date(record.effective_date) > parse_date(query_date):
            rejected.append(RejectedCandidate(record, "Not yet effective on the query date."))
            continue
        if record.definition_id != definition_id:
            rejected.append(RejectedCandidate(
                record, f"Definition mismatch. Record uses {record.definition_id}."
            ))
            continue
        if field_type == "actual" and period_end and record.period_end != period_end:
            rejected.append(RejectedCandidate(
                record, f"Period mismatch. Record covers {record.period_end}."
            ))
            continue
        if record.source_id in effective_superseded:
            rejected.append(RejectedCandidate(
                record, "Superseded by a later effective amendment."
            ))
            continue
        survivors.append((_score(record, query_date), record))

    if not survivors:
        return Resolution(
            status="abstained",
            rejected=rejected,
            reason="Every candidate failed a hard filter.",
        )

    survivors.sort(key=lambda item: item[0], reverse=True)
    top_score, top_record = survivors[0]
    if len(survivors) > 1:
        second_score, second_record = survivors[1]
        if abs(top_score - second_score) <= TIE_MARGIN and top_record.value != second_record.value:
            rejected.extend(
                RejectedCandidate(record, "Tied at the top with equal authority.", score)
                for score, record in survivors[:2]
            )
            rejected.extend(
                RejectedCandidate(record, "Lower authority than the tied candidates.", score)
                for score, record in survivors[2:]
            )
            return Resolution(
                status="abstained",
                rejected=rejected,
                reason="Top candidates tie with different values. Human review required.",
            )

    for score, record in survivors[1:]:
        rejected.append(RejectedCandidate(
            record, "Lower field aware authority than the accepted source.", score
        ))
    margin = top_score - survivors[1][0] if len(survivors) > 1 else top_score
    confidence = min(0.99, 0.70 + margin / 100.0)
    return Resolution(
        status="answered",
        accepted=top_record,
        rejected=rejected,
        confidence=confidence,
        reason="Accepted by field aware authority after hard filters.",
    )
