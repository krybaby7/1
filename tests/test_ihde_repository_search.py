import unittest
from pathlib import Path

from islamic_history_engine.models import SourceFamily
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")


class RepositoryLoadingTests(unittest.TestCase):
    def test_load_corpus_reads_sources_witnesses_passages_and_assertions(self):
        corpus = load_corpus(FIXTURE_ROOT)

        self.assertEqual(3, len(corpus.source_works))
        self.assertEqual(3, len(corpus.witnesses))
        self.assertEqual(3, len(corpus.passages))
        self.assertEqual(4, len(corpus.assertions))
        self.assertIn("claim:badr-muslim-count-313", corpus.claims)

    def test_source_family_enum_is_preserved(self):
        corpus = load_corpus(FIXTURE_ROOT)

        self.assertEqual(SourceFamily.CLASSICAL_MUSLIM, corpus.source_works["work:ibn-ishaq-sira"].family)


if __name__ == "__main__":
    unittest.main()
