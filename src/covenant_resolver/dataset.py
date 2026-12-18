from __future__ import annotations

import random
from dataclasses import dataclass

from .schemas import Document

COVENANT = "total_net_debt_to_ebitda"
DEFINITION = "DEF_STD"
ALT_DEFINITION = "DEF_ALT"

FIRST = [
    "Northwind", "Bluepeak", "Cedarline", "Harborpoint", "Summitfield", "Redwood",
    "Clearpath", "Ironbridge", "Lakeside", "Granite", "Willowcreek", "Stonehaven",
    "Brightline", "Copperfield", "Silverpine", "Maplecrest", "Oceanview", "Fairmont",
]
SECOND = [
    "Software", "Health Services", "Industrials", "Consumer Brands", "Logistics",
    "Energy Services", "Food Products", "Building Materials", "Media", "Pharma Services",
    "Retail Group", "Data Systems", "Manufacturing", "Hospitality", "Auto Parts",
    "Education", "Packaging", "Facilities",
]

BOILERPLATE = (
    " This document forms part of the credit file and should be read with the full agreement, "
    "all schedules, all exhibits, the disclosure letter, the security documents, the intercreditor "
    "terms, the fee letter, and every prior notice delivered under the facility. Capitalized terms "
    "carry the meanings assigned in the definitions section. Notices require delivery to the agent "
    "and each lender at the addresses recorded in the register. The parties confirm authority, "
    "enforceability, governing law, jurisdiction, waiver limits, assignment limits, and amendment "
    "procedure in the closing sections of the executed copy held by counsel."
)


@dataclass
class Dataset:
    documents: list[Document]
    questions: list[dict]
    borrowers: list[dict]


def _doc(source_id, borrower_id, name, source_type, doc_date, title, text, supersedes=None):
    return Document(
        source_id=source_id,
        borrower_id=borrower_id,
        borrower_name=name,
        source_type=source_type,
        document_date=doc_date,
        title=title,
        text=text,
        supersedes_source_id=supersedes,
    )


def build_dataset(seed: int = 42) -> Dataset:
    """Build a deterministic synthetic credit file with planted conflicts.

    Every borrower carries the same conflict pattern with different values.
    An amendment tightens the limit, a future amendment is not yet effective,
    a deck repeats the stale limit, an email floats an unapproved waiver,
    a memo uses an alternate EBITDA definition, and a prior quarter
    certificate offers a wrong period actual value.
    """
    rng = random.Random(seed)
    documents: list[Document] = []
    questions: list[dict] = []
    borrowers: list[dict] = []

    for index in range(18):
        borrower_id = f"borrower_{index + 1:02d}"
        name = f"{FIRST[index]} {SECOND[index]}"
        borrowers.append({"borrower_id": borrower_id, "name": name, "alias": FIRST[index]})
        old_limit = round(5.25 - 0.25 * (index % 4), 2)
        new_limit = round(old_limit - 0.50, 2)
        future_limit = round(old_limit - 1.00, 2)
        actual = round(new_limit - 0.55 - 0.05 * (index % 5), 2)
        prior_actual = round(actual + 0.30, 2)
        deck_actual = round(actual + 0.40, 2)
        alt_actual = round(actual - 0.60, 2)
        waiver_limit = round(new_limit + 0.75, 2)
        jitter = rng.choice([0.0, 0.0, 0.05])
        actual = round(actual + jitter, 2)

        prefix = f"{borrower_id}"
        agreement_id = f"{prefix}_agreement"
        amendment_id = f"{prefix}_amendment_2025"
        future_id = f"{prefix}_amendment_2027"
        cert_id = f"{prefix}_certificate_2026q1"
        prior_cert_id = f"{prefix}_certificate_2025q4"
        deck_id = f"{prefix}_deck_2026q1"
        email_id = f"{prefix}_email_waiver"
        memo_id = f"{prefix}_memo_alt_definition"

        documents.append(_doc(
            agreement_id, borrower_id, name, "credit_agreement", "2023-01-15",
            f"{name} Credit Agreement",
            f"Borrower: {name}. Section 7.1 Financial Covenant. The maximum total net debt to "
            f"EBITDA ratio is {old_limit:.2f}x effective 2023-01-15 under definition {DEFINITION}."
            + BOILERPLATE,
        ))
        documents.append(_doc(
            amendment_id, borrower_id, name, "amendment", "2025-01-10",
            f"{name} Amendment Number One",
            f"Borrower: {name}. Amendment Number One revises Section 7.1. The maximum total net "
            f"debt to EBITDA ratio is {new_limit:.2f}x effective 2025-01-15 under definition "
            f"{DEFINITION}. This amendment supersedes the prior covenant limit." + BOILERPLATE,
            supersedes=agreement_id,
        ))
        documents.append(_doc(
            future_id, borrower_id, name, "amendment", "2026-05-01",
            f"{name} Amendment Number Two",
            f"Borrower: {name}. Amendment Number Two revises Section 7.1 at a later date. The "
            f"maximum total net debt to EBITDA ratio is {future_limit:.2f}x effective 2027-01-15 "
            f"under definition {DEFINITION}." + BOILERPLATE,
            supersedes=amendment_id,
        ))
        documents.append(_doc(
            cert_id, borrower_id, name, "compliance_certificate", "2026-04-20",
            f"{name} Compliance Certificate 2026 Q1",
            f"Borrower: {name}. Compliance certificate for the quarter. The reported total net "
            f"debt to EBITDA ratio was {actual:.2f}x for period ending 2026-03-31 under definition "
            f"{DEFINITION}. The certificate schedule repeats the maximum total net debt to EBITDA "
            f"ratio is {old_limit:.2f}x effective 2023-01-15 under definition {DEFINITION}."
            + BOILERPLATE,
        ))
        documents.append(_doc(
            prior_cert_id, borrower_id, name, "compliance_certificate", "2026-01-20",
            f"{name} Compliance Certificate 2025 Q4",
            f"Borrower: {name}. Compliance certificate for the prior quarter. The reported total "
            f"net debt to EBITDA ratio was {prior_actual:.2f}x for period ending 2025-12-31 under "
            f"definition {DEFINITION}." + BOILERPLATE,
        ))
        documents.append(_doc(
            deck_id, borrower_id, name, "borrower_deck", "2026-04-25",
            f"{name} Lender Presentation 2026 Q1",
            f"Borrower: {name}. Covenant limit update. {name} covenant limit maximum total net "
            f"debt to EBITDA ratio is {old_limit:.2f}x effective 2023-01-15 under definition "
            f"{DEFINITION}. {name} reported total net debt to EBITDA ratio was {deck_actual:.2f}x "
            f"for period ending 2026-03-31 under definition {DEFINITION}. Covenant headroom "
            f"remains comfortable and management expects continued compliance.",
        ))
        documents.append(_doc(
            email_id, borrower_id, name, "lender_email", "2026-02-10",
            f"{name} Waiver Discussion",
            f"Borrower: {name}. Covenant limit discussion. The sponsor asked whether the maximum "
            f"total net debt to EBITDA ratio is {waiver_limit:.2f}x effective 2026-02-10 under "
            f"definition {DEFINITION} if a waiver is approved. No waiver has been approved and "
            f"the current covenant limit remains unchanged pending lender consent.",
        ))
        documents.append(_doc(
            memo_id, borrower_id, name, "internal_memo", "2026-04-22",
            f"{name} Analyst Memo",
            f"Borrower: {name}. Analyst note using adjusted figures. The reported total net debt "
            f"to EBITDA ratio was {alt_actual:.2f}x for period ending 2026-03-31 under definition "
            f"{ALT_DEFINITION}. This alternate definition adds back sponsor fees and one time "
            f"charges that the credit agreement definition excludes.",
        ))

        headroom = round((new_limit - actual) / new_limit * 100, 2)
        questions.extend([
            {
                "question_id": f"{prefix}_q_limit_current",
                "borrower_id": borrower_id, "borrower_name": name,
                "ask": "limit", "covenant_type": COVENANT,
                "query_date": "2026-06-30", "period_end": None,
                "definition_id": DEFINITION,
                "text": f"What is the current covenant limit maximum total net debt to EBITDA ratio for {name} as of 2026-06-30?",
                "expected_value": new_limit, "expected_source_id": amendment_id,
                "expected_status": "answered",
            },
            {
                "question_id": f"{prefix}_q_actual_current",
                "borrower_id": borrower_id, "borrower_name": name,
                "ask": "actual", "covenant_type": COVENANT,
                "query_date": "2026-06-30", "period_end": "2026-03-31",
                "definition_id": DEFINITION,
                "text": f"What was the reported total net debt to EBITDA ratio for {name} for period ending 2026-03-31?",
                "expected_value": actual, "expected_source_id": cert_id,
                "expected_status": "answered",
            },
            {
                "question_id": f"{prefix}_q_headroom",
                "borrower_id": borrower_id, "borrower_name": name,
                "ask": "headroom", "covenant_type": COVENANT,
                "query_date": "2026-06-30", "period_end": "2026-03-31",
                "definition_id": DEFINITION,
                "text": f"What is covenant headroom for {name} for period ending 2026-03-31 as of 2026-06-30?",
                "expected_value": headroom, "expected_source_id": amendment_id,
                "expected_status": "answered",
            },
            {
                "question_id": f"{prefix}_q_limit_2024",
                "borrower_id": borrower_id, "borrower_name": name,
                "ask": "limit", "covenant_type": COVENANT,
                "query_date": "2024-06-30", "period_end": None,
                "definition_id": DEFINITION,
                "text": f"What was the covenant limit maximum total net debt to EBITDA ratio for {name} as of 2024-06-30?",
                "expected_value": old_limit, "expected_source_id": agreement_id,
                "expected_status": "answered",
            },
            {
                "question_id": f"{prefix}_q_unsupported",
                "borrower_id": borrower_id, "borrower_name": name,
                "ask": "limit", "covenant_type": "interest_coverage",
                "query_date": "2026-06-30", "period_end": None,
                "definition_id": DEFINITION,
                "text": f"What is the interest coverage covenant limit for {name} as of 2026-06-30?",
                "expected_value": None, "expected_source_id": None,
                "expected_status": "abstained",
            },
        ])

    for index in range(6):
        borrower_id = f"tie_borrower_{index + 1:02d}"
        name = f"Tiecase {index + 1} Holdings"
        borrowers.append({"borrower_id": borrower_id, "name": name, "alias": f"Tiecase {index + 1}"})
        value_a = round(3.50 + 0.10 * index, 2)
        value_b = round(value_a + 0.35, 2)
        for suffix, value in [("a", value_a), ("b", value_b)]:
            documents.append(_doc(
                f"{borrower_id}_certificate_{suffix}", borrower_id, name,
                "compliance_certificate", "2026-04-20",
                f"{name} Compliance Certificate {suffix.upper()}",
                f"Borrower: {name}. Compliance certificate. The reported total net debt to EBITDA "
                f"ratio was {value:.2f}x for period ending 2026-03-31 under definition "
                f"{DEFINITION}." + BOILERPLATE,
            ))
        questions.append({
            "question_id": f"{borrower_id}_q_tie",
            "borrower_id": borrower_id, "borrower_name": name,
            "ask": "actual", "covenant_type": COVENANT,
            "query_date": "2026-06-30", "period_end": "2026-03-31",
            "definition_id": DEFINITION,
            "text": f"What was the reported total net debt to EBITDA ratio for {name} for period ending 2026-03-31?",
            "expected_value": None, "expected_source_id": None,
            "expected_status": "abstained",
        })

    return Dataset(documents=documents, questions=questions, borrowers=borrowers)
