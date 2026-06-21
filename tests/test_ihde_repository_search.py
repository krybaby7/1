import copy
import json
import shutil
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from islamic_history_engine.models import SourceFamily
from islamic_history_engine.repository import load_corpus
from islamic_history_engine.search import SearchEngine


FIXTURE_ROOT = Path("data/badr")


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, rows):
    path.write_text(json.dumps(rows), encoding="utf-8")


def _read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _write_jsonl(path: Path, rows):
    path.write_text("".join(f"{json.dumps(row)}\n" for row in rows), encoding="utf-8")


class RepositoryLoadingTests(unittest.TestCase):
    @contextmanager
    def copied_fixture_root(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "badr"
            shutil.copytree(FIXTURE_ROOT, root)
            yield root

    def test_load_corpus_reads_sources_witnesses_passages_and_assertions(self):
        with self.copied_fixture_root() as root:
            corpus = load_corpus(root)

        self.assertEqual(19, len(corpus.source_works))
        self.assertEqual(78, len(corpus.entities))
        self.assertEqual(19, len(corpus.witnesses))
        self.assertEqual(66, len(corpus.passages))
        self.assertEqual(83, len(corpus.assertions))
        self.assertIn("claim:badr-muslim-count-313", corpus.claims)

    def test_source_family_enum_is_preserved(self):
        with self.copied_fixture_root() as root:
            corpus = load_corpus(root)

        self.assertEqual(SourceFamily.CLASSICAL_MUSLIM, corpus.source_works["work:ibn-ishaq-sira"].family)

    def test_missing_witness_source_work_reference_is_rejected(self):
        with self.copied_fixture_root() as root:
            path = root / "witnesses.json"
            rows = _read_json(path)
            rows[0]["source_work_id"] = "work:missing-source"
            _write_json(path, rows)

            with self.assertRaisesRegex(ValueError, "missing source work"):
                load_corpus(root)

    def test_source_works_top_level_shape_must_be_list(self):
        with self.copied_fixture_root() as root:
            path = root / "source_works.json"
            _write_json(path, {"id": "work:not-a-list"})

            with self.assertRaisesRegex(ValueError, r"source_works\.json.*expected list"):
                load_corpus(root)

    def test_witnesses_top_level_shape_must_be_list(self):
        with self.copied_fixture_root() as root:
            path = root / "witnesses.json"
            _write_json(path, {"id": "wit:not-a-list"})

            with self.assertRaisesRegex(ValueError, r"witnesses\.json.*expected list"):
                load_corpus(root)

    def test_missing_required_source_work_field_reports_file_row_and_field(self):
        with self.copied_fixture_root() as root:
            path = root / "source_works.json"
            rows = _read_json(path)
            del rows[0]["title"]
            _write_json(path, rows)

            with self.assertRaisesRegex(
                ValueError,
                r"source_works\.json row 1.*missing required field title",
            ):
                load_corpus(root)

    def test_invalid_source_work_id_type_reports_value_error(self):
        with self.copied_fixture_root() as root:
            path = root / "source_works.json"
            rows = _read_json(path)
            rows[0]["id"] = ["work:bad-id"]
            _write_json(path, rows)

            with self.assertRaisesRegex(
                ValueError,
                r"source_works\.json row 1.*field id expected string",
            ):
                load_corpus(root)

    def test_missing_passage_witness_reference_is_rejected(self):
        with self.copied_fixture_root() as root:
            path = root / "passages.jsonl"
            rows = _read_jsonl(path)
            rows[0]["witness_id"] = "wit:missing-witness"
            _write_jsonl(path, rows)

            with self.assertRaisesRegex(ValueError, "missing witness"):
                load_corpus(root)

    def test_missing_assertion_passage_reference_is_rejected(self):
        with self.copied_fixture_root() as root:
            path = root / "assertions.jsonl"
            rows = _read_jsonl(path)
            rows[0]["passage_id"] = "passage:missing-passage"
            _write_jsonl(path, rows)

            with self.assertRaisesRegex(ValueError, "missing passage"):
                load_corpus(root)

    def test_assertions_jsonl_rows_must_be_objects(self):
        with self.copied_fixture_root() as root:
            path = root / "assertions.jsonl"
            path.write_text('"not an object"\n', encoding="utf-8")

            with self.assertRaisesRegex(ValueError, r"assertions\.jsonl line 1.*expected object"):
                load_corpus(root)

    def test_claim_subject_ids_must_be_strings(self):
        with self.copied_fixture_root() as root:
            path = root / "assertions.jsonl"
            rows = _read_jsonl(path)
            rows[0]["claim"]["subject_ids"] = ["event:badr", 313]
            _write_jsonl(path, rows)

            with self.assertRaisesRegex(
                ValueError,
                r"assertions\.jsonl line 1 claim.*field subject_ids expected list of strings",
            ):
                load_corpus(root)

    def test_invalid_assertion_passage_id_type_reports_value_error(self):
        with self.copied_fixture_root() as root:
            path = root / "assertions.jsonl"
            rows = _read_jsonl(path)
            rows[0]["passage_id"] = ["passage:bad-id"]
            _write_jsonl(path, rows)

            with self.assertRaisesRegex(
                ValueError,
                r"assertions\.jsonl line 1.*field passage_id expected string",
            ):
                load_corpus(root)

    def test_duplicate_ids_are_rejected(self):
        cases = [
            ("source_works.json", _read_json, _write_json, "work:ibn-ishaq-sira"),
            ("witnesses.json", _read_json, _write_json, "wit:ibn-ishaq-sira-en-sample"),
            ("passages.jsonl", _read_jsonl, _write_jsonl, "passage:ibn-ishaq-badr-count"),
            ("assertions.jsonl", _read_jsonl, _write_jsonl, "assertion:ibn-ishaq-count-313"),
        ]
        for file_name, reader, writer, duplicate_id in cases:
            with self.subTest(file_name=file_name):
                with self.copied_fixture_root() as root:
                    path = root / file_name
                    rows = reader(path)
                    rows.append(copy.deepcopy(rows[0]))
                    writer(path, rows)

                    with self.assertRaises(ValueError) as context:
                        load_corpus(root)

                message = str(context.exception)
                self.assertIn("duplicate", message)
                self.assertIn(duplicate_id, message)

    def test_conflicting_duplicate_claim_is_rejected(self):
        with self.copied_fixture_root() as root:
            path = root / "assertions.jsonl"
            rows = _read_jsonl(path)
            duplicate = copy.deepcopy(rows[0])
            duplicate["id"] = "assertion:conflicting-claim"
            duplicate["claim"]["text"] = "A conflicting claim with the same ID."
            rows.append(duplicate)
            _write_jsonl(path, rows)

            with self.assertRaises(ValueError) as context:
                load_corpus(root)

        message = str(context.exception)
        self.assertIn("conflicting claim", message)
        self.assertIn("claim:badr-muslim-count-313", message)

    def test_identical_duplicate_claim_is_allowed(self):
        with self.copied_fixture_root() as root:
            path = root / "assertions.jsonl"
            rows = _read_jsonl(path)
            duplicate = copy.deepcopy(rows[0])
            duplicate["id"] = "assertion:second-identical-claim"
            rows.append(duplicate)
            _write_jsonl(path, rows)

            corpus = load_corpus(root)

        self.assertEqual(83, len(corpus.claims))
        self.assertIn("assertion:second-identical-claim", corpus.assertions)


class SearchEngineTests(unittest.TestCase):
    def test_search_returns_relevant_badr_count_passage(self):
        corpus = load_corpus(FIXTURE_ROOT)
        engine = SearchEngine(corpus)

        results = engine.search("Muslim force count at Badr", limit=4)

        self.assertGreaterEqual(len(results), 1)
        result_ids = {result.passage.id for result in results}
        self.assertTrue(
            {
                "passage:ibn-ishaq-badr-count",
                "passage:ibn-hisham-badr-muslim-count-314",
                "passage:tabari-badr-count-variants",
                "passage:muslim-1763-badr-counts-prisoners",
            }
            & result_ids
        )
        self.assertGreater(results[0].score, 0)

    def test_search_can_filter_by_source_family(self):
        corpus = load_corpus(FIXTURE_ROOT)
        engine = SearchEngine(corpus)

        results = engine.search("participant counts vary", source_families={SourceFamily.MODERN_ACADEMIC})

        self.assertEqual(["passage:modern-badr-variant"], [result.passage.id for result in results])

    def test_search_returns_empty_for_empty_query(self):
        corpus = load_corpus(FIXTURE_ROOT)
        engine = SearchEngine(corpus)

        self.assertEqual([], engine.search(""))

    def test_search_returns_empty_for_stopword_only_query(self):
        corpus = load_corpus(FIXTURE_ROOT)
        engine = SearchEngine(corpus)

        for query in ["this", "What does this corpus say?"]:
            with self.subTest(query=query):
                self.assertEqual([], engine.search(query))

    def test_search_with_empty_source_family_filter_returns_no_results(self):
        corpus = load_corpus(FIXTURE_ROOT)
        engine = SearchEngine(corpus)

        self.assertEqual([], engine.search("Badr", source_families=set()))

    def test_search_respects_non_positive_limits(self):
        corpus = load_corpus(FIXTURE_ROOT)
        engine = SearchEngine(corpus)

        for limit in [0, -1]:
            with self.subTest(limit=limit):
                self.assertEqual([], engine.search("Badr", limit=limit))

    def test_search_matches_plural_variants(self):
        corpus = load_corpus(FIXTURE_ROOT)
        engine = SearchEngine(corpus)

        results = engine.search("participant count")

        self.assertIn("passage:modern-badr-variant", [result.passage.id for result in results])

    def test_search_order_is_deterministic_for_ties(self):
        corpus = load_corpus(FIXTURE_ROOT)
        engine = SearchEngine(corpus)

        first_ids = [result.passage.id for result in engine.search("Badr")]
        second_ids = [result.passage.id for result in engine.search("Badr")]

        self.assertEqual(first_ids, second_ids)
        self.assertEqual(sorted(first_ids), first_ids)

    def test_search_handles_non_string_topic_metadata(self):
        corpus = load_corpus(FIXTURE_ROOT)
        corpus.passages["passage:ibn-ishaq-badr-count"].metadata["topic"] = 313
        engine = SearchEngine(corpus)

        results = engine.search("Badr")

        self.assertGreaterEqual(len(results), 1)


if __name__ == "__main__":
    unittest.main()
