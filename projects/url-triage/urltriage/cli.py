"""Command line interface with bounded input and redacted, deterministic output."""

import argparse
import csv
import json
import sys
from contextlib import nullcontext
from collections.abc import Iterator
from typing import TextIO

from . import __version__
from .core import MAX_URL_LENGTH, Report, analyze_url

MAX_BATCH = 1000


def _lines(stream: TextIO) -> Iterator[str]:
    while True:
        line = stream.readline(MAX_URL_LENGTH + 2)
        if not line:
            return
        if len(line) > MAX_URL_LENGTH and not line.endswith("\n"):
            raise ValueError(f"Input line exceeds {MAX_URL_LENGTH} characters; batch not processed.")
        line = line.removesuffix("\n").removesuffix("\r")
        if line:  # Blank lines are ignored; whitespace-only lines remain invalid.
            if len(line) > MAX_URL_LENGTH:
                raise ValueError(f"Input line exceeds {MAX_URL_LENGTH} characters; batch not processed.")
            yield line


def _render(reports: list[Report], output_format: str) -> None:
    if output_format == "html":
        from .html_report import render
        print(render(reports))
    elif output_format == "json":
        json.dump({"schema_version": 1, "reports": [r.to_dict() for r in reports]}, sys.stdout,
                  ensure_ascii=True, indent=2)
        print()
    elif output_format == "csv":
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(["input_sha256", "valid", "display_url", "score", "assessment", "finding_codes", "errors"])
        for r in reports:
            # All text cells are generated, redacted or validated, not raw input.
            writer.writerow([r.input_sha256, r.valid, r.display_url, r.score, r.assessment,
                             ";".join(f.code for f in r.findings), ";".join(r.errors)])
    else:
        for index, r in enumerate(reports):
            if index:
                print()
            print(r.display_url)
            print(f"Assessment: {r.assessment} | Indicator score: {r.score if r.valid else 'N/A'}/100")
            for finding in r.findings:
                print(f"  [{finding.weight:+d}] {finding.code}: {finding.explanation}")
            for error in r.errors:
                print(f"  Invalid: {error}")
        print("\nOffline indicators only. A score of 0 does not establish that a URL is safe.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect URLs offline; never visits links. Scores are not safety verdicts.")
    parser.add_argument("urls", nargs="*", help="HTTP(S) URLs (quote them in your shell)")
    parser.add_argument("--file", metavar="PATH", help="UTF-8 file, one URL per line; use - for stdin")
    parser.add_argument("--format", choices=("text", "json", "csv", "html"), default="text")
    parser.add_argument("--fail-on", choices=("review",), help="Exit 1 if any valid URL has a score of at least 25")
    parser.add_argument("--version", action="version", version=f"url-triage {__version__}")
    args = parser.parse_args(argv)
    if bool(args.urls) == bool(args.file):
        parser.error("Provide either URL arguments or --file, not both.")
    try:
        values: list[str] = []
        if args.file:
            context = nullcontext(sys.stdin) if args.file == "-" else open(args.file, encoding="utf-8")
            with context as stream:
                for value in _lines(stream):
                    if len(values) >= MAX_BATCH:
                        raise ValueError(f"Maximum batch size is {MAX_BATCH} URLs.")
                    values.append(value)
        else:
            values = args.urls
        if not values or len(values) > MAX_BATCH:
            raise ValueError(f"Provide between 1 and {MAX_BATCH} URLs.")
        reports = [analyze_url(value) for value in values]
    except (OSError, UnicodeError):
        parser.error("Could not read input as UTF-8 text. Check the path and permissions.")
    except ValueError as exc:
        parser.error(str(exc))
    _render(reports, args.format)
    if any(not r.valid for r in reports):
        return 2
    if args.fail_on and any(r.assessment == "needs_review" for r in reports):
        return 1
    return 0

