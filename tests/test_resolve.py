import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from covenant_resolver.agent import CovenantAgent
from covenant_resolver.dataset import COVENANT
from covenant_resolver.resolve import resolve_field


class ResolveTests(unittest.TestCase):
    def setUp(self):
        self.agent = CovenantAgent()

    def test_amendment_wins_over_deck_and_email(self):
        result = resolve_field(
            self.agent.records, "borrower_01", COVENANT, "limit", "2026-06-30"
        )
        self.assertEqual(result.status, "answered")
        self.assertEqual(result.accepted.source_id, "borrower_01_amendment_2025")
        reasons = " ".join(item.reason for item in result.rejected)
        self.assertIn("Not yet effective", reasons)
        self.assertIn("Superseded", reasons)

    def test_point_in_time_limit_before_amendment(self):
        result = resolve_field(
            self.agent.records, "borrower_01", COVENANT, "limit", "2024-06-30"
        )
        self.assertEqual(result.accepted.source_id, "borrower_01_agreement")

    def test_certificate_wins_actual_and_definition_filter_applies(self):
        result = resolve_field(
            self.agent.records, "borrower_01", COVENANT, "actual",
            "2026-06-30", period_end="2026-03-31",
        )
        self.assertEqual(result.accepted.source_id, "borrower_01_certificate_2026q1")
        reasons = " ".join(item.reason for item in result.rejected)
        self.assertIn("Definition mismatch", reasons)
        self.assertIn("Period mismatch", reasons)

    def test_tie_abstains(self):
        result = resolve_field(
            self.agent.records, "tie_borrower_01", COVENANT, "actual",
            "2026-06-30", period_end="2026-03-31",
        )
        self.assertEqual(result.status, "abstained")
        self.assertIsNone(result.accepted)

    def test_unsupported_covenant_abstains(self):
        result = resolve_field(
            self.agent.records, "borrower_01", "interest_coverage", "limit", "2026-06-30"
        )
        self.assertEqual(result.status, "abstained")


if __name__ == "__main__":
    unittest.main()
