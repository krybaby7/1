import unittest
from collections import Counter

from muqattaat_theory.branching import (
    BranchingModel,
    compare_ranges,
    qaf_branching_model,
    standard_single_letter_model,
)
from muqattaat_theory.qaf_audit import (
    build_provisional_single_letter_predictions,
    build_qaf_audit,
    render_markdown,
)


class QafRecursiveBranchingTests(unittest.TestCase):
    def setUp(self):
        self.model = qaf_branching_model()

    def test_qaf_level_five_has_claimed_length_and_counts(self):
        expanded = self.model.expand(["Qaf"], levels=5)

        self.assertEqual(151, len(expanded.sequence))
        self.assertEqual(
            Counter({"Alif": 50, "Fa": 37, "Lam": 32, "Mim": 24, "Ya": 7, "Qaf": 1}),
            Counter(expanded.sequence),
        )

    def test_qaf_mechanical_boundaries_follow_parent_runs(self):
        expanded = self.model.expand(["Qaf"], levels=5)

        self.assertEqual([(1, 21), (22, 43), (44, 45)], expanded.runs(parent_level=2, limit=45))
        self.assertEqual(
            [(1, 8), (9, 16), (17, 21), (22, 29), (30, 38), (39, 43), (44, 45)],
            expanded.runs(parent_level=3, limit=45),
        )
        self.assertEqual(
            [
                (1, 3),
                (4, 6),
                (7, 8),
                (9, 11),
                (12, 14),
                (15, 16),
                (17, 18),
                (19, 21),
                (22, 24),
                (25, 27),
                (28, 29),
                (30, 32),
                (33, 35),
                (36, 38),
                (39, 40),
                (41, 43),
                (44, 45),
            ],
            expanded.runs(parent_level=4, limit=45),
        )

    def test_supplied_qaf_group_table_has_two_non_mechanical_groups(self):
        computed = self.model.expand(["Qaf"], levels=5).runs(parent_level=4, limit=45)
        supplied = [
            (1, 3),
            (4, 6),
            (7, 8),
            (9, 11),
            (12, 14),
            (15, 16),
            (17, 18),
            (19, 21),
            (22, 23),
            (24, 27),
            (28, 29),
            (30, 32),
            (33, 35),
            (36, 38),
            (39, 40),
            (41, 43),
            (44, 45),
        ]

        self.assertEqual(
            [
                (9, (22, 24), (22, 23)),
                (10, (25, 27), (24, 27)),
            ],
            compare_ranges(computed, supplied),
        )


class BranchingModelValidationTests(unittest.TestCase):
    def test_missing_branching_rule_is_reported_with_letter_name(self):
        model = BranchingModel({"Qaf": ("Qaf", "Alif", "Fa")})

        with self.assertRaisesRegex(KeyError, "Alif"):
            model.expand(["Qaf"], levels=2)


class QafAuditTests(unittest.TestCase):
    def test_audit_reports_mechanical_matches_and_group_mismatches(self):
        audit = build_qaf_audit()

        self.assertEqual(151, audit["level_5_length"])
        self.assertEqual([], audit["major_mismatches"])
        self.assertEqual([], audit["subsection_mismatches"])
        self.assertEqual(
            [
                (9, (22, 24), (22, 23)),
                (10, (25, 27), (24, 27)),
            ],
            audit["group_mismatches"],
        )
        self.assertIn("algorithmic mismatch", audit["verdict"].lower())

    def test_provisional_single_letter_predictions_include_sad_and_nun(self):
        predictions = build_provisional_single_letter_predictions()

        self.assertEqual(207, predictions["Sad"]["level_5_length"])
        self.assertEqual([(1, 26), (27, 48), (49, 74), (75, 88)], predictions["Sad"]["major_sections"])
        self.assertEqual(234, predictions["Nun"]["level_5_length"])
        self.assertEqual([(1, 27), (28, 52)], predictions["Nun"]["major_sections"])

    def test_rendered_report_cites_provisional_spelling_sources(self):
        markdown = render_markdown(build_qaf_audit())

        self.assertIn("OpenLearn", markdown)
        self.assertIn("Kalimah Center", markdown)


class StandardSingleLetterModelTests(unittest.TestCase):
    def test_standard_model_expands_sad_and_nun_with_provisional_rules(self):
        model = standard_single_letter_model()

        self.assertEqual(207, len(model.expand(["Sad"], levels=5).sequence))
        self.assertEqual(234, len(model.expand(["Nun"], levels=5).sequence))


if __name__ == "__main__":
    unittest.main()
