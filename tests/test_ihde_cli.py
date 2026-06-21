import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from islamic_history_engine.cli import main


class CliTests(unittest.TestCase):
    def test_summary_command_reports_loaded_counts(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = main(["summary", "--corpus", "data/badr"])

        self.assertEqual(0, exit_code)
        self.assertIn("Source works: 19", stdout.getvalue())
        self.assertIn("Entities: 78", stdout.getvalue())
        self.assertIn("Witnesses: 19", stdout.getvalue())
        self.assertIn("Passages: 47", stdout.getvalue())
        self.assertIn("Claims: 60", stdout.getvalue())
        self.assertIn("Assertions: 60", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_ask_command_returns_zero_for_grounded_answer(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = main(["ask", "--corpus", "data/badr", "Compare the participant count reports for Badr"])

        self.assertEqual(0, exit_code)
        self.assertIn("# Research Response", stdout.getvalue())
        self.assertIn("## Disagreement First", stdout.getvalue())
        self.assertIn("## Evidence", stdout.getvalue())
        self.assertIn("claim:badr-muslim-count-313", stdout.getvalue())
        self.assertIn("passage:ibn-ishaq-badr-count", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_summary_command_reports_load_errors_without_traceback(self):
        stderr = io.StringIO()

        with patch("islamic_history_engine.cli.load_corpus", side_effect=ValueError("invalid seeded corpus")):
            with redirect_stderr(stderr):
                exit_code = main(["summary", "--corpus", "data/broken"])

        self.assertNotEqual(0, exit_code)
        self.assertIn("failed to load corpus data/broken: invalid seeded corpus", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_ask_command_reports_render_errors_without_traceback(self):
        stderr = io.StringIO()

        with patch(
            "islamic_history_engine.cli.render_response",
            side_effect=ValueError("missing claim in corpus: claim:missing"),
        ):
            with redirect_stderr(stderr):
                exit_code = main(
                    ["ask", "--corpus", "data/badr", "Compare the participant count reports for Badr"]
                )

        self.assertNotEqual(0, exit_code)
        self.assertIn("missing claim in corpus: claim:missing", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
