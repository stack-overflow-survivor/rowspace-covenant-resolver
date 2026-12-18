from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .schemas import CovenantRecord, Document


class CovenantStore:
    """SQLite store for documents and extracted covenant records."""

    def __init__(self, path: str | Path = ":memory:"):
        self.connection = sqlite3.connect(str(path))
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS documents (source_id TEXT PRIMARY KEY, payload TEXT)"
        )
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS records (source_id TEXT, field_type TEXT, payload TEXT)"
        )

    def save(self, documents: list[Document], records: list[CovenantRecord]) -> None:
        self.connection.executemany(
            "INSERT OR REPLACE INTO documents VALUES (?, ?)",
            [(doc.source_id, json.dumps(doc.to_dict())) for doc in documents],
        )
        self.connection.executemany(
            "INSERT INTO records VALUES (?, ?, ?)",
            [(rec.source_id, rec.field_type, json.dumps(rec.to_dict())) for rec in records],
        )
        self.connection.commit()

    def counts(self) -> dict[str, int]:
        documents = self.connection.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        records = self.connection.execute("SELECT COUNT(*) FROM records").fetchone()[0]
        return {"documents": documents, "records": records}
