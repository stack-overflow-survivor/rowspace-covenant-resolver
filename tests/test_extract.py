import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from covenant_resolver.dataset import build_dataset
from covenant_resolver.extract import extract_all, extract_records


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

    def test_record_count(self):
        self.assertEqual(len(extract_all(self.dataset.documents)), 192)


if __name__ == "__main__":
    unittest.main()
