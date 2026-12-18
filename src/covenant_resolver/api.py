from __future__ import annotations

try:
    from fastapi import FastAPI
    from pydantic import BaseModel
except ImportError as error:  # pragma: no cover
    raise ImportError(
        "API extras are not installed. Run pip install -e '.[api]' first."
    ) from error

from .agent import CovenantAgent

agent = CovenantAgent()
app = FastAPI(title="Covenant Conflict Resolver", version="0.1.0")


class QueryRequest(BaseModel):
    text: str
    query_date: str = "2026-06-30"


class StructuredQuery(BaseModel):
    borrower_id: str
    ask: str = "limit"
    covenant_type: str = "total_net_debt_to_ebitda"
    query_date: str = "2026-06-30"
    period_end: str | None = None
    definition_id: str = "DEF_STD"
    text: str = ""


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "documents": len(agent.dataset.documents),
        "records": len(agent.records),
        "borrowers": len(agent.dataset.borrowers),
    }


@app.post("/query")
def query(request: QueryRequest) -> dict:
    return agent.answer_text(request.text, request.query_date)


@app.post("/query/structured")
def structured_query(request: StructuredQuery) -> dict:
    return agent.answer(request.model_dump())


@app.get("/borrowers/{borrower_id}/covenants")
def borrower_covenants(borrower_id: str) -> dict:
    records = [record.to_dict() for record in agent.records if record.borrower_id == borrower_id]
    return {"borrower_id": borrower_id, "records": records}
