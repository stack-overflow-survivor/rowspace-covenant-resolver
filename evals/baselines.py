from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from covenant_resolver.agent import CovenantAgent
from covenant_resolver.calculate import headroom_percent


def retrieval_only_answer(agent: CovenantAgent, question: dict, method: str) -> dict:
    """Answer from the top retrieved chunk with no resolver and no abstention.

    This baseline mirrors a plain retrieval pipeline. The top chunk wins,
    even when it is a stale deck, an unapproved waiver email, or a memo
    with an alternate definition.
    """
    started = time.perf_counter()
    records_by_source: dict[str, list] = {}
    for record in agent.records:
        records_by_source.setdefault(record.source_id, []).append(record)

    def top_value(field_type: str, query_text: str):
        hits = agent.index.search(query_text, limit=10, method=method)
        for chunk, _score in hits:
            if chunk.borrower_id != question["borrower_id"]:
                continue
            for record in records_by_source.get(chunk.source_id, []):
                if record.field_type == field_type and record.covenant_type == question["covenant_type"]:
                    return record
        return None

    ask = question["ask"]
    if ask in ("limit", "actual"):
        record = top_value(ask, question["text"])
        value = record.value if record else None
        source_id = record.source_id if record else None
    else:
        limit_record = top_value("limit", question["text"] + " covenant limit maximum")
        actual_record = top_value("actual", question["text"] + " reported ratio")
        if limit_record and actual_record:
            value = headroom_percent(limit_record.value, actual_record.value)
            source_id = limit_record.source_id
        else:
            value = None
            source_id = None
    return {
        "status": "answered" if value is not None else "abstained",
        "value": value,
        "source_id": source_id,
        "latency_ms": (time.perf_counter() - started) * 1000,
    }
