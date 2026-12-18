import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from covenant_resolver.agent import CovenantAgent
from covenant_resolver.calculate import headroom_percent
from covenant_resolver.verify import verify_claim


class CalculateVerifyTests(unittest.TestCase):
    def test_headroom_math(self):
        self.assertEqual(headroom_percent(4.50, 3.60), 20.0)

    def test_headroom_rejects_non_positive_limit(self):
        with self.assertRaises(ValueError):
            headroom_percent(0, 1.0)

    def test_verify_claim_requires_span_value(self):
        agent = CovenantAgent()
        record = agent.records[0]
        self.assertTrue(verify_claim(record.value, record)["supported"])
        self.assertFalse(verify_claim(record.value + 1, record)["supported"])

    def test_agent_headroom_answer_has_two_citations(self):
        agent = CovenantAgent()
        question = next(
            q for q in agent.dataset.questions if q["question_id"] == "borrower_01_q_headroom"
        )
        result = agent.answer(question)
        self.assertEqual(result["status"], "answered")
        self.assertEqual(result["value"], question["expected_value"])
        self.assertEqual(len(result["citations"]), 2)
        self.assertIn("calculate_headroom", result["tool_trace"])


if __name__ == "__main__":
    unittest.main()
