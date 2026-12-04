import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pqradar import scan_directory, scan_source
from pqradar.scanner import MAX_FILE_BYTES


class SourceTests(unittest.TestCase):
    def test_python_import_alias_and_real_location(self):
        result = scan_source("from cryptography.hazmat.primitives.asymmetric import rsa as r\nkey = r.generate_private_key(65537, 3072)\n", "auth.py")
        self.assertEqual(len(result), 1)
        self.assertEqual((result[0].rule_id, result[0].line, result[0].column), ("PQR001", 2, 7))

    def test_direct_function_alias(self):
        result = scan_source("from cryptography.hazmat.primitives.asymmetric.rsa import generate_private_key as make\nmake(65537,3072)", "a.py")
        self.assertEqual(result[0].algorithm, "RSA")

    def test_full_module_alias(self):
        result = scan_source("import cryptography.hazmat.primitives.asymmetric.rsa as r\nr.generate_private_key(65537,3072)", "a.py")
        self.assertEqual(result[0].rule_id, "PQR001")

    def test_relative_import_is_not_treated_as_external_library(self):
        self.assertEqual(scan_source("from .cryptography.hazmat.primitives.asymmetric import rsa\nrsa.generate_private_key()", "a.py"), [])

    def test_comments_strings_and_imports_alone_are_not_calls(self):
        source = '''from cryptography.hazmat.primitives.asymmetric import rsa
# rsa.generate_private_key(65537, 3072)
example = "rsa.generate_private_key(65537, 3072)"
'''
        self.assertEqual(scan_source(source, "a.py"), [])

    def test_unknown_rsa_variable_is_not_a_library(self):
        self.assertEqual(scan_source("rsa.generate_private_key()", "a.py"), [])

    def test_non_ascii_prefix_uses_unicode_columns(self):
        result = scan_source('import hashlib\nx="é"; hashlib.sha256(b"x")', "a.py")
        self.assertEqual(result[0].column, 8)

    def test_unicode_separator_in_literal_is_not_a_source_newline(self):
        result = scan_source('import hashlib\r\nx="\u2028"; hashlib.sha256(b"x")', "a.py")
        self.assertEqual((result[0].line, result[0].column), (2, 8))

    def test_ecdh_and_ecdsa_have_different_migration_paths(self):
        source = "from cryptography.hazmat.primitives.asymmetric import ec\nec.ECDH()\nec.ECDSA(hashes)"
        result = scan_source(source, "a.py")
        self.assertEqual([f.purpose for f in result], ["key_agreement", "signature"])
        self.assertIn("ML-KEM", result[0].recommendation)
        self.assertIn("ML-DSA", result[1].recommendation)

    def test_modern_classical_curve_still_needs_migration(self):
        source = "from cryptography.hazmat.primitives.asymmetric import ed25519\ned25519.Ed25519PrivateKey.generate()"
        self.assertEqual(scan_source(source, "a.py")[0].category, "migration_candidate")

    def test_aes_and_sha_are_not_classified_as_rsa_ecc(self):
        result = scan_source("import hashlib\nfrom cryptography.hazmat.primitives.ciphers.aead import AESGCM\nhashlib.sha256(b'')\nAESGCM(key)", "a.py")
        self.assertTrue(all(f.category == "context_review" for f in result))

    def test_pq_algorithm_name_is_only_candidate(self):
        result = scan_source("from pqcrypto.kem.ml_kem_768 import generate_keypair\ngenerate_keypair()", "a.py")
        self.assertEqual(result[0].category, "pqc_candidate")
        self.assertIn("not evidence", result[0].explanation)

    def test_js_multiline_literal_api(self):
        result = scan_source("import * as crypto from 'node:crypto';\ncrypto.generateKeyPairSync(\n 'rsa', {}\n);", "a.ts")
        self.assertEqual((result[0].rule_id, result[0].line), ("PQR001", 2))
        self.assertEqual(result[0].detector, "javascript_literal_candidate")

    def test_js_comments_strings_and_templates_are_excluded(self):
        source = '''// generateKeyPairSync('rsa', {})
/* createECDH('secp256k1') */
const a = "generateKeyPairSync('rsa', {})";
const b = `createECDH('secp256k1')`;
'''
        self.assertEqual(scan_source(source, "a.js"), [])

    def test_js_dynamic_algorithms_are_not_guessed(self):
        self.assertEqual(scan_source("crypto.generateKeyPairSync(algorithm, {})", "a.ts"), [])

    def test_secp256k1_does_not_claim_wallet_exposure(self):
        result = scan_source("crypto.createECDH('secp256k1');", "a.js")
        self.assertEqual(result[0].rule_id, "PQR006")
        self.assertIn("does not establish wallet", result[0].explanation)

    def test_js_unknown_pq_parameters_not_recognized(self):
        self.assertEqual(scan_source("generateKeyPairSync('ml-kem-fake')", "a.js"), [])

    def test_node_pq_parameter_names(self):
        result = scan_source("generateKeyPairSync('ml-kem-768');generateKeyPairSync('ml-dsa-65');generateKeyPairSync('slh-dsa-sha2-128s');", "a.js")
        self.assertEqual([f.rule_id for f in result], ["PQR009", "PQR010", "PQR011"])

    def test_malformed_python_reports_parse_failure(self):
        with self.assertRaises(SyntaxError):
            scan_source("def broken(:", "a.py")

    def test_unsupported_language_is_not_guessed(self):
        self.assertEqual(scan_source("rsa.generate_private_key()", "a.md"), [])


class FilesystemTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def put(self, name, text="import hashlib\nhashlib.sha256(b'x')"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_stable_relative_paths(self):
        self.put("z.py")
        self.put("nested/a.py")
        first = scan_directory(self.root)
        self.assertEqual(first, scan_directory(self.root))
        self.assertEqual([f["file"] for f in first["findings"]], ["nested/a.py", "z.py"])
        self.assertNotIn(str(self.root), json.dumps(first))

    def test_never_executes_target_code_or_connects(self):
        self.put("a.py", "raise Exception('never execute')\nimport hashlib\nhashlib.sha256(b'x')")
        with patch("socket.socket", side_effect=AssertionError("network forbidden")):
            self.assertEqual(scan_directory(self.root)["summary"]["total"], 1)

    def test_installed_dependencies_and_hidden_dirs_are_skipped(self):
        for name in ("node_modules/a.js", ".venv/a.py", ".git/a.py", ".hidden/a.py"):
            self.put(name)
        report = scan_directory(self.root)
        self.assertEqual(report["coverage"]["scanned_files"], 0)
        self.assertEqual(report["coverage"]["skipped"]["excluded_directories"], 4)

    def test_symlink_file_and_directory_are_not_followed(self):
        self.put("real/a.py")
        try:
            (self.root / "alias.py").symlink_to(self.root / "real/a.py")
            (self.root / "linked").symlink_to(self.root / "real", target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks unavailable")
        report = scan_directory(self.root)
        self.assertEqual(report["coverage"]["scanned_files"], 1)
        self.assertEqual(report["coverage"]["skipped"]["symlinks"], 2)

    def test_parse_failure_is_visible_and_other_files_continue(self):
        self.put("a.py", "def broken(:")
        self.put("b.py")
        report = scan_directory(self.root)
        self.assertTrue(report["coverage"]["incomplete"])
        self.assertEqual(report["coverage"]["scanned_files"], 1)
        self.assertEqual(report["coverage"]["notices"][0]["file"], "a.py")

    def test_oversized_file_is_not_silently_dropped(self):
        self.put("a.py", "#" * (MAX_FILE_BYTES + 1))
        self.assertEqual(scan_directory(self.root)["coverage"]["notices"][0]["reason"], "file_size_limit")

    def test_binary_or_non_utf8_source_is_incomplete(self):
        (self.root / "a.py").write_bytes(b"\xff\xfe\x00")
        self.assertTrue(scan_directory(self.root)["coverage"]["incomplete"])

    def test_file_limit_is_explicit(self):
        self.put("a.py")
        self.put("b.py")
        with patch("pqradar.scanner.MAX_FILES", 1):
            report = scan_directory(self.root)
        self.assertTrue(report["coverage"]["incomplete"])
        self.assertEqual(report["coverage"]["scanned_files"], 1)

    def test_finding_limit_is_explicit(self):
        self.put("a.py", "import hashlib\nhashlib.sha256(b'a')\nhashlib.sha256(b'b')")
        with patch("pqradar.scanner.MAX_FINDINGS", 1):
            report = scan_directory(self.root)
        self.assertEqual(len(report["findings"]), 1)
        self.assertTrue(report["coverage"]["incomplete"])

    def test_total_byte_limit_is_explicit(self):
        self.put("a.py")
        with patch("pqradar.scanner.MAX_TOTAL_BYTES", 1):
            self.assertTrue(scan_directory(self.root)["coverage"]["incomplete"])

    def test_fifo_never_blocks(self):
        if not hasattr(os, "mkfifo"):
            self.skipTest("FIFO not available")
        os.mkfifo(self.root / "pipe.py")
        report = scan_directory(self.root)
        self.assertEqual(report["coverage"]["notices"][0]["reason"], "not_regular_file")

    def test_invalid_root(self):
        with self.assertRaises(ValueError):
            scan_directory(self.root / "missing")

    def test_source_secrets_are_not_copied_into_report(self):
        self.put("a.py", "import hashlib\nhashlib.sha256(b'private-secret-value')")
        self.assertNotIn("private-secret-value", json.dumps(scan_directory(self.root)))


if __name__ == "__main__":
    unittest.main()

