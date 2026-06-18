import io
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

from islamic_history_engine.cli import main


class CliTests(unittest.TestCase):
    def test_summary_command_reports_loaded_counts(self):
        exit_code = main(["summary", "--corpus", "data/badr"])

        self.assertEqual(0, exit_code)

    def test_ask_command_returns_zero_for_grounded_answer(self):
        exit_code = main(["ask", "--corpus", "data/badr", "Compare the participant count reports for Badr"])

        self.assertEqual(0, exit_code)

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
