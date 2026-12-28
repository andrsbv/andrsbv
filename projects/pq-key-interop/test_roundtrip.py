"""Test the reporting rules without installing native libraries or loading keys."""
import subprocess
from pathlib import Path
from unittest import TestCase, main
from unittest.mock import patch

from roundtrip import classify, encode, import_boringssl

NO_FORMAT = b"no matching enabled ML-KEM-768 private key output formats"
NEEDS_SEED = b"internal:PRIVATE_KEY_WAS_NOT_SEED:example"


def failure(message, code=1, output=b""):
    return subprocess.CalledProcessError(code, ["fixture"], output=output, stderr=message)


class ReportingTests(TestCase):
    def test_classifier_requires_exact_bytes(self):
        examples = {"Seed": b"ab", "Both": b"cd"}
        self.assertEqual(classify(b"cd", examples), "Both")
        with self.assertRaises(ValueError):
            classify(b"ac", examples)

    @patch("roundtrip.subprocess.run")
    def test_expected_missing_seed_is_not_an_import_failure(self, run):
        run.side_effect = failure(NO_FORMAT)
        self.assertIsNone(encode("openssl-seed-only", "mlkem768", "Expanded", b"sample"))
        for writer, form in [("openssl-default", "Expanded"), ("openssl-seed-only", "Seed")]:
            with self.assertRaises(subprocess.CalledProcessError):
                encode(writer, "mlkem768", form, b"sample")

    @patch("roundtrip.compare")
    def test_rejection_is_scoped_to_non_seed_private_inputs(self, compare):
        compare.side_effect = failure(NEEDS_SEED)
        for suffix in ("Both", "Expanded"):
            self.assertEqual(import_boringssl(Path("mlkem768" + suffix), b"pub"), "seed required")
        for suffix in ("Public", "Seed"):
            with self.assertRaises(subprocess.CalledProcessError):
                import_boringssl(Path("mlkem768" + suffix), b"pub")

    def test_unexpected_errors_propagate(self):
        for fn, call, msg in [
            ("subprocess.run", lambda: encode("openssl-seed-only", "mlkem768", "Expanded", b"x"),
             NO_FORMAT),
            ("compare", lambda: import_boringssl(Path("mlkem768Both"), b"pub"), NEEDS_SEED),
        ]:
            for error in (failure(b"other"), failure(msg, code=-9), failure(msg, output=b"partial"),
                          subprocess.TimeoutExpired(["fixture"], 1)):
                with self.subTest(function=fn, error=error), patch("roundtrip." + fn, side_effect=error):
                    with self.assertRaises(type(error)):
                        call()


if __name__ == "__main__":
    main()
