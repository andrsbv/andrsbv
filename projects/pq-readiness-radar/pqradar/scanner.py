"""Bounded, read-only source discovery. No imported target code, DNS or HTTP."""

import ast
from bisect import bisect_right
from collections import Counter
from dataclasses import asdict, dataclass
import os
from pathlib import Path
import re
import stat

from . import __version__
from .rules import PYTHON_APIS, RULES

MAX_FILE_BYTES = 1_000_000
MAX_TOTAL_BYTES = 20_000_000
MAX_FILES = 5000
MAX_FINDINGS = 2000
SUPPORTED = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx"}
EXCLUDED_DIRS = {".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules", "vendor", "dist", "build", "__pycache__", ".next"}


@dataclass(frozen=True)
class Finding:
    rule_id: str
    file: str
    line: int
    column: int
    algorithm: str
    purpose: str
    category: str
    detector: str
    matched_api: str
    explanation: str
    recommendation: str
    references: tuple[str, ...]


def _finding(rule_key: str, filename: str, line: int, column: int, detector: str, api: str) -> Finding:
    rule = RULES[rule_key]
    return Finding(rule.id, filename, line, column, rule.algorithm, rule.purpose,
                   rule.category, detector, api, rule.explanation, rule.recommendation, rule.references)


def _name(node) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _name(node.value)
        return f"{prefix}.{node.attr}" if prefix else ""
    return ""


def _python_findings(source: str, filename: str) -> list[Finding]:
    tree = ast.parse(source)
    source_lines = source.split("\n")
    aliases = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                aliases[item.asname or item.name.split(".")[0]] = item.name if item.asname else item.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            for item in node.names:
                if item.name != "*":
                    aliases[item.asname or item.name] = f"{node.module}.{item.name}"
    findings = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = _name(node.func)
        root, separator, rest = name.partition(".")
        if root not in aliases:
            continue
        resolved = aliases[root] + (separator + rest if separator else "")
        rule = PYTHON_APIS.get(resolved)
        if rule:
            # AST columns are UTF-8 byte offsets; normalize to Unicode characters.
            line_text = source_lines[node.lineno - 1]
            column = len(line_text.encode("utf-8")[:node.col_offset].decode("utf-8")) + 1
            findings.append(_finding(rule, filename, node.lineno, column, "python_ast_candidate", resolved))
            if len(findings) > MAX_FINDINGS:
                break
    return findings


# Tokenize just enough to exclude comments and quoted documentation strings.
# This is not a full JS/TS parser or a symbol resolver; results remain candidates.
_JS_TOKEN = re.compile(r"(?P<comment>//[^\n]*|/\*[\s\S]*?\*/)|(?P<string>'(?:\\[\s\S]|[^'\\])*'|\"(?:\\[\s\S]|[^\"\\])*\"|`(?:\\[\s\S]|[^`\\])*`)|(?P<id>[A-Za-z_$][\w$]*)|(?P<space>\s+)|(?P<symbol>.)")


def _javascript_findings(source: str, filename: str) -> list[Finding]:
    tokens = [m for m in _JS_TOKEN.finditer(source) if m.lastgroup not in {"space", "comment"}]
    line_starts = [0] + [m.end() for m in re.finditer("\n", source)]
    findings = []
    for i in range(len(tokens) - 2):
        token, paren, argument = tokens[i:i + 3]
        if token.lastgroup != "id" or paren.group() != "(" or argument.lastgroup != "string":
            continue
        name = token.group()
        literal = argument.group()
        if literal[0] == "`" or not re.fullmatch(r"['\"][A-Za-z0-9_-]+['\"]", literal):
            continue
        algorithm = literal[1:-1].lower()
        rule = None
        if name in {"generateKeyPair", "generateKeyPairSync"}:
            rule = {"rsa": "rsa", "rsa-pss": "rsa", "ec": "ec", "ed25519": "ed25519", "ed448": "ed25519", "x25519": "dh", "x448": "dh", "dh": "dh", "ml-kem": "mlkem", "ml-dsa": "mldsa", "slh-dsa": "slhdsa"}.get(algorithm)
            if algorithm in {"ml-kem-512", "ml-kem-768", "ml-kem-1024"}:
                rule = "mlkem"
            if algorithm in {"ml-dsa-44", "ml-dsa-65", "ml-dsa-87"}:
                rule = "mldsa"
            if re.fullmatch(r"slh-dsa-(sha2|shake)-(128|192|256)[sf]", algorithm):
                rule = "slhdsa"
        elif name == "createECDH":
            rule = "secp256k1" if algorithm == "secp256k1" else "dh"
        elif name == "createHash" and algorithm in {"sha256", "sha384", "sha512"}:
            rule = "sha256"
        elif name == "createCipheriv" and re.fullmatch(r"aes-(128|192|256)-(gcm|cbc|ctr|ccm|ecb)", algorithm):
            rule = "aes"
        elif name in {"createSign", "createVerify"} and algorithm.startswith("rsa-"):
            rule = "rsa"
        if rule:
            line = bisect_right(line_starts, token.start())
            column = token.start() - line_starts[line - 1] + 1
            findings.append(_finding(rule, filename, line, column, "javascript_literal_candidate", f"{name}({literal})"))
            if len(findings) > MAX_FINDINGS:
                break
    return findings


def scan_source(source: str, filename: str) -> list[Finding]:
    """Discover API-call candidates, not runtime reachability or secure use.

    Python import aliases are file-wide approximations: rebinding and scopes
    require manual verification. JS/TS literal calls are not symbol-resolved.
    """
    if len(source.encode("utf-8")) > MAX_FILE_BYTES:
        raise ValueError("Source exceeds file-size limit")
    source = source.replace("\r\n", "\n").replace("\r", "\n")
    suffix = Path(filename).suffix.lower()
    if suffix == ".py":
        result = _python_findings(source, filename)
    elif suffix in SUPPORTED:
        result = _javascript_findings(source, filename)
    else:
        return []
    return sorted(result, key=lambda f: (f.file, f.line, f.column, f.rule_id))


def scan_directory(root: str | Path) -> dict:
    """Scan supported source files in a stable, non-following directory tree."""
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Target must be an existing directory, not a symlink")
    root = root.resolve()
    findings = []
    notices = []
    scanned = 0
    candidates = 0
    total_bytes = 0
    skipped = Counter()
    incomplete = False

    def notice(path: str, reason: str):
        nonlocal incomplete
        incomplete = True
        notices.append({"file": path, "reason": reason})

    def onerror(error):
        # Do not include absolute paths or exception messages in portable reports.
        notice(".", "directory_unreadable")

    for directory, dirs, files in os.walk(root, topdown=True, followlinks=False, onerror=onerror):
        parent = Path(directory)
        allowed = []
        for directory_name in sorted(dirs):
            if directory_name in EXCLUDED_DIRS or directory_name.startswith("."):
                skipped["excluded_directories"] += 1
            elif (parent / directory_name).is_symlink():
                skipped["symlinks"] += 1
            else:
                allowed.append(directory_name)
        dirs[:] = allowed
        for filename in sorted(files):
            path = parent / filename
            relative = path.relative_to(root).as_posix()
            if path.is_symlink():
                skipped["symlinks"] += 1
                continue
            if filename.startswith(".") or path.suffix.lower() not in SUPPORTED:
                skipped["unsupported_or_hidden_files"] += 1
                continue
            candidates += 1
            if candidates > MAX_FILES:
                notice(".", "file_count_limit")
                break
            try:
                # O_NOFOLLOW closes the ordinary last-component symlink race on
                # supported systems. Parent-directory races are out of scope.
                fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
                with os.fdopen(fd, "rb") as stream:
                    info = os.fstat(stream.fileno())
                    if not stat.S_ISREG(info.st_mode):
                        notice(relative, "not_regular_file")
                        continue
                    if info.st_size > MAX_FILE_BYTES:
                        notice(relative, "file_size_limit")
                        continue
                    data = stream.read(MAX_FILE_BYTES + 1)
                if len(data) > MAX_FILE_BYTES:
                    notice(relative, "file_size_limit")
                    continue
                total_bytes += len(data)
                if total_bytes > MAX_TOTAL_BYTES:
                    notice(".", "total_byte_limit")
                    break
                source = data.decode("utf-8-sig")
                file_findings = scan_source(source, relative)
                scanned += 1
                remaining = MAX_FINDINGS - len(findings)
                findings.extend(file_findings[:remaining])
                if len(file_findings) > remaining:
                    notice(".", "finding_count_limit")
                    break
            except (OSError, UnicodeError, SyntaxError, ValueError, RecursionError):
                notice(relative, "unreadable_or_unparseable_source")
        if candidates > MAX_FILES or total_bytes > MAX_TOTAL_BYTES or any(n["reason"] == "finding_count_limit" for n in notices):
            break
    findings.sort(key=lambda f: (f.file, f.line, f.column, f.rule_id))
    counts = Counter(f.category for f in findings)
    return {
        "schema_version": 1, "tool": "PQ Readiness Radar", "tool_version": __version__,
        "scope": "Supported source API candidates only; no runtime, dependency, certificate or network inventory.",
        "coverage": {"scanned_files": scanned, "bytes_read": total_bytes, "skipped": dict(sorted(skipped.items())),
                     "incomplete": incomplete, "notices": notices},
        "summary": {"total": len(findings), **{key: counts[key] for key in ("migration_candidate", "context_review", "pqc_candidate")}},
        "findings": [asdict(finding) for finding in findings],
        "limitations": ["Zero findings is not evidence of post-quantum security.",
                        "Candidates require manual verification; imports, aliases and calls may be rebound or unreachable.",
                        "A PQ algorithm name does not certify an implementation or an entire system.",
                        "No quantum-arrival date, compliance verdict or Bitcoin wallet exposure is inferred."],
    }

