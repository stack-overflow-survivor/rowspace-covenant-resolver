import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from covenant_resolver.dataset import build_dataset
from covenant_resolver.extract import extract_all, extract_records
from covenant_resolver.schemas import Document


class ExtractTests(unittest.TestCase):
    def setUp(self):
        self.dataset = build_dataset()

    def test_every_record_span_contains_value(self):
        for record in extract_all(self.dataset.documents):
            self.assertIn(f"{record.value:.2f}x", record.span_text)
            self.assertGreater(record.span_end, record.span_start)

    def test_certificate_yields_actual_and_stale_limit(self):
        cert = next(
            doc for doc in self.dataset.documents
            if doc.source_id == "borrower_01_certificate_2026q1"
        )
        fields = sorted(record.field_type for record in extract_records(cert))
        self.assertEqual(fields, ["actual", "limit"])

    def test_integer_and_short_decimal_ratios_extract(self):
        for written, expected in [("5x", 5.0), ("4.5x", 4.5), ("4.750x", 4.75)]:
            document = Document(
                source_id="doc_ratio", borrower_id="borrower_01",
                borrower_name="Northwind Software", source_type="amendment",
                document_date="2025-01-10", title="Amendment",
                text=(
                    "The maximum total net debt to EBITDA ratio is "
                    f"{written} effective 2025-01-15 under definition DEF_STD."
                ),
            )
            records = extract_records(document)
            self.assertEqual([record.value for record in records], [expected])

    def test_record_count(self):
        self.assertEqual(len(extract_all(self.dataset.documents)), 192)


if __name__ == "__main__":
    unittest.main()
