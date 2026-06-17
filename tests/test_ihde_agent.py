import unittest
from pathlib import Path

from islamic_history_engine.agent import AgentMode, ResearchAgent
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")


class ResearchAgentTests(unittest.TestCase):
    def test_answer_mode_retrieves_evidence_before_answering(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What do sources say about the Muslim force count at Badr?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertIn("passage:ibn-ishaq-badr-count", response.evidence_passage_ids)
        self.assertIn("Muslim force", response.summary)

    def test_compare_mode_maps_disagreement_before_ranking(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("Compare the participant count reports for Badr")

        self.assertEqual(AgentMode.COMPARE, response.mode)
        self.assertTrue(response.disagreement_first)
        self.assertIn("claim:badr-muslim-count-313", response.claim_ids)
        self.assertIn("claim:badr-muslim-count-rounded-larger", response.claim_ids)

    def test_discovery_mode_returns_hypothesis_not_conclusion(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("Discover relationships around angelic support at Badr")

        self.assertEqual(AgentMode.DISCOVERY, response.mode)
        self.assertEqual("hypothesis", response.output_type)
        self.assertIn("Candidate relationship", response.summary)

    def test_agent_refuses_when_no_evidence_is_found(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What does this corpus say about the conquest of Andalusia?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertIn("insufficient evidence", response.summary.lower())
        self.assertEqual([], response.evidence_passage_ids)


if __name__ == "__main__":
    unittest.main()
