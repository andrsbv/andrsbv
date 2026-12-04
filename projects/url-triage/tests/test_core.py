import hashlib
import json
import random
import string
import unittest
from unittest.mock import patch

from urltriage import analyze_url
from urltriage.core import MAX_URL_LENGTH


class URLTests(unittest.TestCase):
    def codes(self, url):
        return {finding.code for finding in analyze_url(url).findings}

    def test_https_is_not_declared_safe(self):
        result = analyze_url("https://example.com/")
        self.assertTrue(result.valid)
        self.assertEqual(result.score, 0)
        self.assertEqual(result.assessment, "no_obvious_indicators")
        self.assertNotIn("safe", result.to_dict())

    def test_combined_indicators_have_explainable_score(self):
        result = analyze_url("http://trusted.example@192.0.2.1:8080/update.exe")
        self.assertEqual(result.host_ascii, "192.0.2.1")
        self.assertEqual(result.score, 70)
        self.assertEqual(result.score, sum(f.weight for f in result.findings))
        self.assertEqual(result.assessment, "needs_review")

    def test_http_is_weak_signal(self):
        result = analyze_url("http://example.com")
        self.assertEqual(result.score, 10)
        self.assertEqual(result.assessment, "indicators_present")

    def test_credentials_query_fragment_and_path_are_not_disclosed(self):
        result = analyze_url("https://private-user:private-pass@example.com/private-path?private-key=private-value#private-fragment")
        serialized = json.dumps(result.to_dict())
        for secret in ("private-user", "private-pass", "private-path", "private-key", "private-value", "private-fragment"):
            self.assertNotIn(secret, serialized)
        self.assertIn("[credentials-redacted]", result.display_url)

    def test_invalid_url_is_never_echoed(self):
        result = analyze_url("https://secret@example.com:invalid/other-secret")
        self.assertFalse(result.valid)
        self.assertIsNone(result.score)
        self.assertNotIn("secret", json.dumps(result.to_dict()))

    def test_fingerprint_uses_exact_original(self):
        value = "hxxps://example[.]com/a"
        self.assertEqual(analyze_url(value).input_sha256, hashlib.sha256(value.encode()).hexdigest())

    def test_defanged_input_matches_normal_input(self):
        raw = analyze_url("http://example.com/update.exe")
        defanged = analyze_url("hxxp://example[.]com/update.exe")
        self.assertEqual(raw.findings, defanged.findings)
        self.assertEqual(raw.display_url, defanged.display_url)

    def test_uppercase_scheme_and_host(self):
        self.assertEqual(analyze_url("HXXPS://EXAMPLE[.]COM/").host_ascii, "example.com")

    def test_default_ports_are_not_flagged(self):
        for url in ("https://example.com:443", "http://example.com:80"):
            self.assertNotIn("nondefault_port", self.codes(url))

    def test_ipv6_literal(self):
        result = analyze_url("https://[2001:db8::1]:8443/")
        self.assertTrue(result.valid)
        self.assertEqual(result.host_ascii, "2001:db8::1")
        self.assertIn("nondefault_port", self.codes("https://[::1]:8443"))

    def test_local_address_is_informational(self):
        result = analyze_url("https://127.0.0.1/")
        local = next(f for f in result.findings if f.code == "non_global_address")
        self.assertEqual(local.weight, 0)

    def test_benign_internationalized_domain_is_not_penalized(self):
        for value in ("https://bücher.example", "https://xn--bcher-kva.example"):
            result = analyze_url(value)
            self.assertTrue(result.valid)
            self.assertEqual(result.score, 0)
            self.assertIn("internationalized_host", self.codes(value))

    def test_mixed_script_label_and_punycode_equivalent(self):
        host = "pаypal.example"  # second character is Cyrillic, not Latin
        ascii_host = host.encode("idna").decode()
        for value in (f"https://{host}", f"https://{ascii_host}"):
            self.assertIn("mixed_script_label", self.codes(value))

    def test_different_scripts_in_separate_labels_are_not_flagged(self):
        self.assertNotIn("mixed_script_label", self.codes("https://пример.example"))

    def test_trailing_dns_dot(self):
        self.assertEqual(analyze_url("https://example.com./").host_ascii, "example.com")

    def test_encoded_executable_path(self):
        self.assertIn("executable_path", self.codes("https://example.com/update%2Eexe"))

    def test_executable_in_query_is_not_a_path_extension(self):
        self.assertNotIn("executable_path", self.codes("https://example.com/?name=test.exe"))

    def test_nested_url_is_not_called_a_verified_redirect(self):
        result = analyze_url("https://example.com/?next=https%3A%2F%2Fexample.org")
        self.assertIn("embedded_url", {f.code for f in result.findings})
        self.assertNotIn("example.org", json.dumps(result.to_dict()))

    def test_many_labels_do_not_claim_registrable_domain(self):
        result = analyze_url("https://login.service.team.example.co.uk")
        self.assertIn("many_host_labels", {f.code for f in result.findings})
        self.assertNotIn("registrable_domain", result.to_dict())

    def test_many_hyphens(self):
        self.assertIn("many_host_hyphens", self.codes("https://one-two-three-four-five.example"))

    def test_long_url(self):
        self.assertIn("long_url", self.codes("https://example.com/?q=" + "a" * 2100))

    def test_malformed_urls_have_no_score(self):
        cases = ["", "example.com", "//example.com", "ftp://example.com", "javascript:alert(1)",
                 "https:///missing", "https://", "https://example..com", "https://-bad.example",
                 "https://bad-.example", "https://bad_host.example", "https://example.com:0",
                 "https://example.com:65536", "https://example.com:-1", "https://example.com:abc",
                 "https://example.com:", "https://[::1]evil", "https://[::1", "https://::1/",
                 "https://[fe80::1%25eth0]", "https://%65xample.com", "https://xn--.example",
                 "https://127.1", "https://2130706433", "https://0x7f000001", "https://127.0.0.01",
                 "https://999.0.0.1", "https://example.123", "https://example.com/%zz",
                 "https://example.com/%2", "https://example.com\\@evil.example",
                 "https://" + "a" * 64 + ".example", "a" * (MAX_URL_LENGTH + 1)]
        for value in cases:
            with self.subTest(value=value[:80]):
                result = analyze_url(value)
                self.assertFalse(result.valid)
                self.assertIsNone(result.score)
                self.assertEqual(result.assessment, "invalid")

    def test_control_and_format_characters_never_reach_output(self):
        for character in ("\n", "\r", "\t", "\x1b", "\x00", " ", "\u202e", "\u200b", "\ud800"):
            result = analyze_url(f"https://example.com/{character}secret")
            self.assertFalse(result.valid)
            self.assertNotIn("secret", json.dumps(result.to_dict()))

    def test_percent_encoded_controls_are_not_emitted(self):
        result = analyze_url("https://example.com/%1b%5b31m?x=%0a")
        self.assertTrue(result.valid)
        self.assertNotIn("\x1b", json.dumps(result.to_dict()))

    def test_no_dns_or_network_access(self):
        with patch("socket.getaddrinfo", side_effect=AssertionError("DNS forbidden")), \
             patch("socket.socket", side_effect=AssertionError("Network forbidden")):
            self.assertTrue(analyze_url("https://nonexistent.example/").valid)

    def test_unsupported_types_raise_clear_error(self):
        with self.assertRaises(TypeError):
            analyze_url(None)

    def test_deterministic_reports(self):
        value = "http://test.example:8080/file.exe?x=1"
        self.assertEqual(analyze_url(value), analyze_url(value))

    def test_seeded_adversarial_inputs_do_not_crash(self):
        randomizer = random.Random(42)
        alphabet = string.printable + "éа\u202e\ud800"
        for _ in range(500):
            value = "https://" + "".join(randomizer.choice(alphabet) for _ in range(randomizer.randrange(1, 150)))
            result = analyze_url(value)
            self.assertTrue(result.score is None or 0 <= result.score <= 100)
            json.dumps(result.to_dict())


if __name__ == "__main__":
    unittest.main()

