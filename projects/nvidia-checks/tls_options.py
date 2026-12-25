"""Replay documented TLS option handling from four pinned connector files offline."""

import argparse
import ast
import csv
import sys
from hashlib import sha256
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlencode, urlparse

# Base of NVIDIA/auto-ontology PRs 1207 and 1213, and the two review snapshots.
BASE = "6fd52f0a1b85e9a9842b9eb4d3eb76480536f51b"
HEADS = {
    "clickhouse": "e479875ce1c262daae5f72f5f73e306e851a5598",
    "heavydb": "bbd09493fe8c6b7c8461eb9bba645d2437daf60f",
}
HASHES = {
    ("clickhouse", "base"): "927818702c94f214b665b59f5667deb0b805b9baf3769a7b539788e5591ccc6f",
    ("clickhouse", "review"): "105f4c3d4eb3ce9c8302a88235b85ffac21bb7adb689004dd854a67f3338ea6e",
    ("heavydb", "base"): "094c1551020b474f56e6929c71864d151d42b6e4ccd5fcfd5c31f40e0b90e89c",
    ("heavydb", "review"): "79b045261425e999fe35046e60ff6c0a761c74a9a40ac55ac0ec238029dc273b",
}
OPTIONS = {"clickhouse": "verify_ssl", "heavydb": "bin_cert_validate"}
URLS = {
    "clickhouse": "clickhouse://example.invalid:8443/catalog",
    "heavydb": "heavydb://fixture:fixture@example.invalid:6274/catalog",
}
FUNCTIONS = {
    "_parse_connection_string",
    "_parse_verify_ssl",
    "_is_true",
    "_first",
    "_positive_int",
}
CONSTANTS = {"DEFAULT_MAX_ROWS", "DEFAULT_PORT", "_TLS_PORTS", "_SYSTEM_DATABASES"}


def parser(directory, connector, version):
    """Load just the parser and its helpers. No driver, sockets or top-level app code."""
    path = directory / version / "auto_ontology/connectors" / (connector + ".py")
    data = path.read_bytes()
    if sha256(data).hexdigest() != HASHES[connector, version]:
        raise ValueError(f"source mismatch for {path}")
    tree = ast.parse(data, filename=str(path))
    keep = []
    for node in tree.body:
        helper = isinstance(node, ast.FunctionDef) and node.name in FUNCTIONS
        setting = isinstance(node, ast.Assign) and all(
            isinstance(var, ast.Name) and var.id in CONSTANTS for var in node.targets
        )
        if helper or setting:
            keep.append(node)
    tree.body = keep
    scope = {"Any": Any, "parse_qs": parse_qs, "unquote": unquote, "urlparse": urlparse}
    # Execute the original helpers only after checking the pinned digest above.
    exec(compile(tree, str(path), "exec"), scope)  # noqa: S102
    return scope["_parse_connection_string"]


def samples(connector):
    default = "true" if connector == "clickhouse" else "unset"
    yield "default", "absent", None, default
    yield "default", "empty", "", default
    for expected, tokens in (
        ("true", ("1", "true", "yes", "on")),
        ("false", ("0", "false", "no", "off")),
    ):
        for token in tokens:
            for spelling in dict.fromkeys([token, token.upper(), token.title()]):
                for value in [spelling, f" {spelling} "]:
                    yield "boolean", repr(value), value, expected
    for value in ["ture", "enabled", "required", "2", "   "]:
        yield "invalid", repr(value), value, "reject"


def evaluate(parse, connector, value):
    name = OPTIONS[connector]
    url = URLS[connector]
    if value is not None:
        url += "?" + urlencode({name: value})
    try:
        parsed = parse(url)
    except ValueError as exc:
        if name not in str(exc):
            raise
        return "reject"
    if name not in parsed:
        return "unset"
    if type(parsed[name]) is not bool:
        raise TypeError(f"expected boolean {name}")
    return str(parsed[name]).lower()


def records(directory):
    for connector in OPTIONS:
        before = parser(directory, connector, "base")
        proposed = parser(directory, connector, "review")
        for group, label, value, expected in samples(connector):
            original = evaluate(before, connector, value)
            current = evaluate(proposed, connector, value)
            if current != expected:
                raise RuntimeError((connector, label, expected, current))
            yield (connector, group, label, expected, original, current)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("snapshots", type=Path)
    rows = list(records(cli.parse_args().snapshots))
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(("connector", "group", "input", "expected", "base", "review"))
    out.writerows(rows)
