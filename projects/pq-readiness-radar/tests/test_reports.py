import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from pqradar import scan_directory
from pqradar.cli import main
from pqradar.report import html_report, sarif_report


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "keys.py").write_text("from cryptography.hazmat.primitives.asymmetric import rsa\nrsa.generate_private_key(65537, 3072)", encoding="utf-8")

    def cli(self, *args):
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            try:
                code = main(list(args))
            except SystemExit as exc:
                code = exc.code
        return code, output.getvalue(), errors.getvalue()

    def test_sarif_locations_and_rule_reference(self):
        report = sarif_report(scan_directory(self.root))
        self.assertEqual(report["version"], "2.1.0")
        run = report["runs"][0]
        result = run["results"][0]
        self.assertIn(result["ruleId"], {r["id"] for r in run["tool"]["driver"]["rules"]})
        self.assertEqual(result["locations"][0]["physicalLocation"]["region"]["startLine"], 2)
        self.assertEqual(run["columnKind"], "unicodeCodePoints")

    def test_sarif_uri_is_encoded(self):
        (self.root / "space # file.py").write_text("import hashlib\nhashlib.sha256(b'x')", encoding="utf-8")
        data = sarif_report(scan_directory(self.root))
        self.assertIn("space%20%23%20file.py", json.dumps(data))

    def test_html_escapes_untrusted_filenames(self):
        report = scan_directory(self.root)
        report["findings"][0]["file"] = '<img src=x onerror="alert(1)">.py'
        html = html_report(report)
        self.assertNotIn('<img src=x', html)
        self.assertIn('&lt;img src=x', html)
        self.assertIn("default-src 'none'", html)
        self.assertNotIn("<script src=", html)

    def test_empty_report_does_not_claim_security(self):
        (self.root / "keys.py").write_text("print('hello')", encoding="utf-8")
        html = html_report(scan_directory(self.root))
        self.assertIn("Sin coincidencias", html)
        self.assertIn("no demuestra seguridad", html)

    def test_html_exposes_bidi_characters_in_filenames(self):
        report = scan_directory(self.root)
        report["findings"][0]["file"] = "normal\u202etxt.py"
        html = html_report(report)
        self.assertNotIn("\u202e", html)
        self.assertIn("\\u202e", html)

    def test_json_cli_and_opt_in_gate(self):
        code, output, _ = self.cli("scan", str(self.root), "--format", "json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output)["summary"]["migration_candidate"], 1)
        self.assertEqual(self.cli("scan", str(self.root), "--fail-on-migration")[0], 1)

    def test_incomplete_scan_exit_takes_precedence(self):
        (self.root / "broken.py").write_text("def (: ", encoding="utf-8")
        self.assertEqual(self.cli("scan", str(self.root), "--fail-on-migration")[0], 2)

    def test_existing_report_is_not_overwritten_by_default(self):
        report = self.root / "report.html"
        report.write_text("keep me", encoding="utf-8")
        code, _, _ = self.cli("scan", str(self.root), "--format", "html", "--output", str(report))
        self.assertEqual(code, 2)
        self.assertEqual(report.read_text(), "keep me")
        self.assertEqual(self.cli("scan", str(self.root), "--format", "html", "--output", str(report), "--force")[0], 0)
        self.assertIn("<!doctype html>", report.read_text())

    def test_no_supported_files_has_nonzero_exit(self):
        empty = self.root / "empty"
        empty.mkdir()
        self.assertEqual(self.cli("scan", str(empty))[0], 2)

    def test_output_symlink_is_rejected(self):
        target = self.root / "original.txt"
        target.write_text("keep me", encoding="utf-8")
        link = self.root / "output.html"
        try:
            link.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks unavailable")
        self.assertEqual(self.cli("scan", str(self.root), "--output", str(link), "--force")[0], 2)
        self.assertEqual(target.read_text(), "keep me")


if __name__ == "__main__":
    unittest.main()

