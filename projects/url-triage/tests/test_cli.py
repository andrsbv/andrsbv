import contextlib
import csv
import io
import json
import unittest
from unittest.mock import patch

from urltriage.cli import main
from urltriage.core import MAX_URL_LENGTH


class CLITests(unittest.TestCase):
    def run_cli(self, args, stdin=""):
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors), patch("sys.stdin", io.StringIO(stdin)):
            try:
                code = main(args)
            except SystemExit as exc:
                code = exc.code
        return code, output.getvalue(), errors.getvalue()

    def test_json_contract(self):
        code, output, _ = self.run_cli(["https://example.com", "--format", "json"])
        data = json.loads(output)
        self.assertEqual(code, 0)
        self.assertEqual(data["schema_version"], 1)
        self.assertEqual(len(data["reports"]), 1)
        self.assertEqual(data["reports"][0]["score"], 0)

    def test_text_is_defanged(self):
        code, output, _ = self.run_cli(["https://example.com"])
        self.assertEqual(code, 0)
        self.assertIn("hxxps://example[.]com", output)
        self.assertNotIn("https://example.com", output)

    def test_csv_round_trip_and_no_formula_injection(self):
        code, output, _ = self.run_cli(["https://=HYPERLINK.example/", "--format", "csv"])
        rows = list(csv.reader(io.StringIO(output)))
        self.assertEqual(code, 2)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(not cell.startswith(("=", "+", "-", "@", "\t", "\r")) for cell in rows[1]))

    def test_batch_stdin_and_blank_lines(self):
        code, output, _ = self.run_cli(["--file", "-", "--format", "json"], "https://example.com\r\n\nhttp://example.org\n")
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(output)["reports"]), 2)

    def test_invalid_row_does_not_prevent_valid_reports(self):
        code, output, _ = self.run_cli(["--file", "-", "--format", "json"], "invalid\nhttps://example.com\n")
        self.assertEqual(code, 2)
        reports = json.loads(output)["reports"]
        self.assertFalse(reports[0]["valid"])
        self.assertTrue(reports[1]["valid"])

    def test_review_does_not_fail_unless_requested(self):
        self.assertEqual(self.run_cli(["http://a@192.0.2.1/file.exe"])[0], 0)
        self.assertEqual(self.run_cli(["http://a@192.0.2.1/file.exe", "--fail-on", "review"])[0], 1)

    def test_invalid_input_takes_precedence_over_review(self):
        self.assertEqual(self.run_cli(["http://a@192.0.2.1/file.exe", "invalid", "--fail-on", "review"])[0], 2)

    def test_arguments_and_file_cannot_be_combined(self):
        self.assertEqual(self.run_cli(["https://example.com", "--file", "-"])[0], 2)

    def test_missing_input_and_empty_file(self):
        self.assertEqual(self.run_cli([])[0], 2)
        self.assertEqual(self.run_cli(["--file", "-"])[0], 2)

    def test_missing_file_is_not_echoed(self):
        code, output, errors = self.run_cli(["--file", "/missing/private-case-123.txt"])
        self.assertEqual(code, 2)
        self.assertEqual(output, "")
        self.assertNotIn("private-case-123", errors)

    def test_batch_limits_are_atomic(self):
        for data in ("https://example.com\n" * 1001, "https://example.com/" + "a" * MAX_URL_LENGTH):
            code, output, _ = self.run_cli(["--file", "-"], data)
            self.assertEqual(code, 2)
            self.assertEqual(output, "")

    def test_html_redaction_and_exit_codes(self):
        value = "https://name:private123@example.org/secret-path?token=private456"
        args = [value, "--format", "html", "--fail-on", "review"]
        code, text, _ = self.run_cli(args)
        self.assertEqual(code, 1)
        self.assertIn("example[.]org", text)
        self.assertIn("credentials-redacted", text)
        self.assertIn("Content-Security-Policy", text)
        for fragment in ("private123", "secret-path", "private456", "<a ", "href=", "src="):
            self.assertNotIn(fragment, text)
        code, report, _ = self.run_cli(["invalid", *args])
        self.assertEqual(code, 2)
        self.assertIn("N/A", report)

    def test_demo_matches_cli(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        code, text, _ = self.run_cli(["--file", str(root/"examples"/"urls.txt"), "--format", "html"])
        self.assertEqual(code, 0)
        self.assertEqual(text, (root/"docs"/"review.html").read_text(encoding="utf-8"))

    def test_version(self):
        code, output, _ = self.run_cli(["--version"])
        self.assertEqual(code, 0)
        self.assertIn("0.1.0", output)


if __name__ == "__main__":
    unittest.main()

