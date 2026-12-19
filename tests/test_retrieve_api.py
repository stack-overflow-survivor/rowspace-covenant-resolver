import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from covenant_resolver.agent import CovenantAgent
from covenant_resolver.store import CovenantStore


class RetrieveTests(unittest.TestCase):
    def setUp(self):
        self.agent = CovenantAgent()

    def test_hybrid_search_returns_evidence(self):
        hits = self.agent.search_documents(
            "Northwind covenant limit maximum total net debt to EBITDA ratio", limit=5
        )
        self.assertTrue(hits)
        self.assertTrue(all("source_id" in hit for hit in hits))

    def test_store_counts(self):
        store = CovenantStore()
        store.save(self.agent.dataset.documents, self.agent.records)
        counts = store.counts()
        self.assertEqual(counts["documents"], len(self.agent.dataset.documents))
        self.assertEqual(counts["records"], len(self.agent.records))

    def test_answer_text_keeps_period_and_as_of_dates_apart(self):
        result = self.agent.answer_text(
            "What is covenant headroom for Northwind Software "
            "for period ending 2026-03-31 as of 2026-06-30?"
        )
        self.assertEqual(result["status"], "answered")
        self.assertEqual(result["unit"], "percent")
        actual = self.agent.answer_text(
            "What was the reported actual ratio for Northwind Software "
            "for period ending 2026-03-31 as of 2026-06-30?"
        )
        self.assertEqual(actual["status"], "answered")

    def test_answer_text_uses_as_of_date_for_limit(self):
        result = self.agent.answer_text(
            "What was the covenant limit for Northwind Software as of 2024-06-30?"
        )
        self.assertEqual(result["status"], "answered")
        self.assertEqual(result["value"], 5.25)
        self.assertEqual(
            result["citation"]["source_id"], "borrower_01_agreement"
        )

    def test_answer_text_routes_headroom(self):
        result = self.agent.answer_text(
            "What is covenant headroom for Northwind Software for period ending 2026-03-31?"
        )
        self.assertEqual(result["status"], "answered")
        self.assertEqual(result["unit"], "percent")


if __name__ == "__main__":
    unittest.main()


class ChunkTests(unittest.TestCase):
    def test_decimal_values_do_not_split_chunks(self):
        from covenant_resolver.ingest import chunk_document
        from covenant_resolver.schemas import Document

        document = Document(
            source_id="doc_1", borrower_id="borrower_01", borrower_name="Northwind Software",
            source_type="amendment", document_date="2025-01-10", title="Amendment",
            text="Section 7.1 applies. The ratio is 4.75x effective 2025-01-15.",
        )
        chunks = chunk_document(document)
        self.assertEqual(len(chunks), 2)
        self.assertIn("4.75x", chunks[1].text)
