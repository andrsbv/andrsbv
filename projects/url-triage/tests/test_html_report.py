from html.parser import HTMLParser
import unittest

from urltriage.core import analyze_url
from urltriage.html_report import render


class Hosts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.labels = []
        self.active = False

    def handle_starttag(self, tag, attrs):
        self.active = tag == "span" and "data-host" in dict(attrs)

    def handle_data(self, data):
        if self.active:
            self.labels.append(data)

    def handle_endtag(self, tag):
        self.active = False


class AddressTest(unittest.TestCase):
    def test_highlight_preserves_redaction_and_host_boundaries(self):
        addresses = ["http://private:anything@EXAMPLE.org.:8080/redacted_value?q=hidden_value",
                     "https://[2001:db8::1]:8080", "https://bücher.example/", "invalid",
                     "hxxp://192[.]0[.]2[.]1:81", "https://hxxps/"]
        report = render(list(map(analyze_url, addresses)))
        parser = Hosts()
        parser.feed(report)
        self.assertEqual(parser.labels, ["example[.]org", "[2001:db8::1]",
                                         "xn--bcher-kva[.]example", "192[.]0[.]2[.]1", "hxxps"])
        for value in ("anything", "redacted_value", "hidden_value", "<a ", "href="):
            self.assertNotIn(value, report)

    def test_no_host_for_invalid_input(self):
        parser = Hosts()
        parser.feed(render([analyze_url("invalid")]))
        self.assertEqual(parser.labels, [])
