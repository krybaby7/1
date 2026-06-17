import unittest

from muqattaat_theory.validation_sprint import build_validation_sprint, render_validation_report


class ValidationSprintReportTests(unittest.TestCase):
    def test_validation_sprint_compares_blind_and_source_streams(self):
        sprint = build_validation_sprint()
        stream_names = {row["stream"] for row in sprint["score_rows"]}

        self.assertIn("Sad blind major", stream_names)
        self.assertIn("Nun blind major", stream_names)
        self.assertIn("Sad source: IslamReligion", stream_names)
        self.assertIn("Nun source: Maulana/Al-Islam", stream_names)

    def test_validation_sprint_verdict_weakens_hypothesis(self):
        sprint = build_validation_sprint()

        self.assertEqual("failed", sprint["overall_rating"])
        self.assertIn("weakens", sprint["verdict"].lower())

    def test_rendered_report_contains_required_sections(self):
        report = render_validation_report(build_validation_sprint())

        self.assertIn("# Sad/Nun Recursive Branching Validation Report", report)
        self.assertIn("## Pre-Registered Predictions", report)
        self.assertIn("## Blind Annotation Results", report)
        self.assertIn("## Source-Backed Structures", report)
        self.assertIn("## Scoring Results", report)
        self.assertIn("## Verdict", report)


if __name__ == "__main__":
    unittest.main()
