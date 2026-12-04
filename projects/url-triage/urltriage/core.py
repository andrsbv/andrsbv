"""Conservative HTTP(S) parsing and explainable indicators; never fetches a URL."""

from dataclasses import asdict, dataclass
import hashlib
import ipaddress
import re
import unicodedata
from urllib.parse import unquote, urlsplit

from . import __version__

MAX_URL_LENGTH = 8192
_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z", re.ASCII)
_BAD_PERCENT = re.compile(r"%(?![0-9a-fA-F]{2})")
_BINARY_EXTENSIONS = {".exe", ".msi", ".scr", ".bat", ".cmd", ".ps1", ".vbs", ".js", ".hta", ".apk"}


@dataclass(frozen=True)
class Finding:
    code: str
    weight: int
    explanation: str


@dataclass(frozen=True)
class Report:
    schema_version: int
    tool_version: str
    input_sha256: str
    valid: bool
    display_url: str
    host_ascii: str | None
    score: int | None
    assessment: str
    findings: tuple[Finding, ...]
    errors: tuple[str, ...]

    def to_dict(self) -> dict:
        """Return a JSON-serializable report, without the raw input URL."""
        return asdict(self)


def _fingerprint(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8", errors="surrogatepass")).hexdigest()


def _invalid(fingerprint: str, explanation: str) -> Report:
    return Report(1, __version__, fingerprint, False, "[invalid URL; input omitted]",
                  None, None, "invalid", (), (explanation,))


def _mixed_script(label: str) -> bool:
    scripts = set()
    for character in label:
        if character.isalpha():
            name = unicodedata.name(character, "")
            for script in ("LATIN", "CYRILLIC", "GREEK"):
                if name.startswith(script):
                    scripts.add(script)
    return len(scripts) > 1


def _refang(value: str) -> str:
    # Only the explicitly documented conventions are accepted, never guessed.
    value = re.sub(r"^hxxps(?=://)", "https", value, flags=re.IGNORECASE)
    value = re.sub(r"^hxxp(?=://)", "http", value, flags=re.IGNORECASE)
    return value.replace("[.]", ".")


def _display(parts, host: str, port: int | None) -> str:
    # Omit the whole userinfo, path, query and fragment rather than guessing
    # which parameter names could hold tokens or personally identifying data.
    display_host = f"[{host}]" if ":" in host else host.replace(".", "[.]")
    authority = ("[credentials-redacted]@" if "@" in parts.netloc else "") + display_host
    if port is not None:
        authority += f":{port}"
    path = "/[path-redacted]" if parts.path not in ("", "/") else parts.path
    query = "?[query-redacted]" if parts.query else ""
    fragment = "#[fragment-redacted]" if parts.fragment else ""
    return f"{'hxxps' if parts.scheme == 'https' else 'hxxp'}://{authority}{path}{query}{fragment}"


def analyze_url(value: str) -> Report:
    """Inspect one explicit HTTP(S) URL or documented defanged equivalent.

    A score is an uncalibrated indicator sum, NOT a probability or verdict.
    Invalid or ambiguous input is returned as invalid with score=None.
    No DNS, HTTP, reputation lookups, file writes or shell commands are used.
    """
    if not isinstance(value, str):
        raise TypeError("analyze_url expects a string")
    fingerprint = _fingerprint(value)
    if not value or len(value) > MAX_URL_LENGTH:
        return _invalid(fingerprint, f"Input must contain 1–{MAX_URL_LENGTH} characters.")
    if any(c.isspace() or unicodedata.category(c) in {"Cc", "Cf", "Cs"} for c in value):
        return _invalid(fingerprint, "Whitespace, control and invisible format characters are not accepted.")
    if "\\" in value:
        return _invalid(fingerprint, "Backslashes are ambiguous across URL parsers.")
    candidate = _refang(value)
    if _BAD_PERCENT.search(candidate):
        return _invalid(fingerprint, "Malformed percent escape; expected two hexadecimal digits.")
    try:
        parts = urlsplit(candidate)
        if parts.scheme not in {"http", "https"} or not parts.netloc:
            return _invalid(fingerprint, "An explicit http:// or https:// scheme and host are required.")
        host = parts.hostname
        port = parts.port
    except ValueError:
        return _invalid(fingerprint, "Malformed authority, brackets or port.")
    if not host or "%" in host:
        return _invalid(fingerprint, "Host is missing, percent-encoded, or contains an unsupported IPv6 zone identifier.")
    authority = parts.netloc.rsplit("@", 1)[-1]
    if authority.endswith(":") or port == 0:
        return _invalid(fingerprint, "Port must be an integer between 1 and 65535.")
    # urlsplit can silently ignore text after an IPv6 closing bracket.
    if authority.startswith("[") and not re.fullmatch(r"\[[0-9a-fA-F:.]+\](?::[0-9]+)?", authority):
        return _invalid(fingerprint, "Malformed bracketed IP address.")
    host = host.removesuffix(".")
    ip = None
    try:
        ip = ipaddress.ip_address(host)
        ascii_host = str(ip)
        unicode_host = ascii_host
    except ValueError:
        if ":" in host:
            return _invalid(fingerprint, "IPv6 addresses must be valid and enclosed in brackets.")
        # Browsers may navigate to alternative numeric IP forms differently.
        if re.fullmatch(r"(?:0x[0-9a-f]+|[0-9]+)(?:\.(?:0x[0-9a-f]+|[0-9]+))*", host, re.I):
            return _invalid(fingerprint, "Ambiguous numeric host; use a canonical IPv4 or bracketed IPv6 address.")
        try:
            ascii_host = host.encode("idna").decode("ascii").lower()
            unicode_host = ascii_host.encode("ascii").decode("idna")
        except UnicodeError:
            return _invalid(fingerprint, "Invalid IDNA hostname.")
        labels = ascii_host.split(".")
        if len(ascii_host) > 253 or any(not _LABEL.fullmatch(label) for label in labels):
            return _invalid(fingerprint, "Hostname labels must follow DNS length and character limits.")
        if labels[-1].isdigit():
            return _invalid(fingerprint, "Numeric final host label is ambiguous across parsers.")

    findings: list[Finding] = []

    def add(code: str, weight: int, explanation: str) -> None:
        findings.append(Finding(code, weight, explanation))

    if parts.scheme == "http":
        add("unencrypted_http", 10, "HTTP does not provide TLS transport encryption. This alone does not imply phishing.")
    if "@" in parts.netloc:
        add("embedded_credentials", 25, "Text before the final @ is user information, not the destination host.")
    if ip is not None:
        add("ip_literal", 15, "The destination is an IP address rather than a DNS name; legitimate services also use IPs.")
        if not ip.is_global:
            add("non_global_address", 0, "The literal address is not globally reachable according to this Python version's ipaddress classification; no DNS resolution was performed.")
    if port is not None and port != {"http": 80, "https": 443}[parts.scheme]:
        add("nondefault_port", 5, "The port differs from the default for this scheme; this can be legitimate.")
    if ascii_host.startswith("xn--") or ".xn--" in ascii_host or not host.isascii():
        add("internationalized_host", 0, "Internationalized domains are valid. Compare the ASCII hostname with the intended destination.")
    if any(_mixed_script(label) for label in unicode_host.split(".")):
        add("mixed_script_label", 20, "A hostname label mixes Latin, Greek or Cyrillic letters, which can make visual comparison difficult.")
    if ip is None and len(ascii_host.split(".")) >= 5:
        add("many_host_labels", 5, "The host has at least five labels. No registrable domain is inferred without a Public Suffix List.")
    if ip is None and ascii_host.count("-") >= 4:
        add("many_host_hyphens", 5, "The hostname contains at least four hyphens. This is a weak structural signal.")
    if len(candidate) > 2048:
        add("long_url", 5, "The URL exceeds 2048 characters; signed URLs can legitimately be long.")
    decoded_path = unquote(parts.path)
    extension = "." + decoded_path.rsplit("/", 1)[-1].rsplit(".", 1)[-1].lower()
    if extension in _BINARY_EXTENSIONS:
        add("executable_path", 15, f"The path ends in {extension}, which may represent executable content. Content was not fetched.")
    if re.search(r"https?://", unquote(parts.query), flags=re.I):
        add("embedded_url", 5, "The query contains another HTTP(S) URL. Redirect behavior has not been verified.")

    score = min(100, sum(f.weight for f in findings))
    assessment = "needs_review" if score >= 25 else "indicators_present" if score else "no_obvious_indicators"
    return Report(1, __version__, fingerprint, True, _display(parts, ascii_host, port),
                  ascii_host, score, assessment, tuple(findings), ())

