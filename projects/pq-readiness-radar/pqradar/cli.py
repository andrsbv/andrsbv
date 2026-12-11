import argparse
import json
from pathlib import Path
import sys

from . import __version__
from .report import html_report, sarif_report
from .scanner import scan_directory
from .bitcoin import load_outputs
from .bitcoin_report import html_report as bitcoin_html, text_report as bitcoin_text
from .bitcoin_scenario import load_scenario
from .scenario_report import html_report as scenario_html, text_report as scenario_text
from .report_io import write_report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Offline source cryptography and Bitcoin output evidence; not a security certification.")
    parser.add_argument("--version", action="version", version=f"pq-radar {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)
    scan = subparsers.add_parser("scan", help="Read supported source files without executing them")
    scan.add_argument("directory")
    scan.add_argument("--format", choices=("text", "json", "html", "sarif"), default="text")
    scan.add_argument("--output", type=Path, help="Create a new report file; existing files are not overwritten")
    scan.add_argument("--force", action="store_true", help="Explicitly allow replacing an existing report")
    scan.add_argument("--fail-on-migration", action="store_true", help="Exit 1 if there are classical public-key migration candidates")
    bitcoin = subparsers.add_parser("bitcoin", help="Inspect a local Bitcoin Core listunspent JSON export; no node access")
    bitcoin.add_argument("input", type=Path)
    bitcoin.add_argument("--format", choices=("text", "json", "html"), default="text")
    bitcoin.add_argument("--output", type=Path, help="Create a report that omits wallet identifiers and amounts")
    bitcoin.add_argument("--force", action="store_true")
    bitcoin.add_argument("--fail-on-public-key", action="store_true", help="Exit 1 for visible or linked keys; a review gate, not a vulnerability verdict")
    scenario = subparsers.add_parser("bitcoin-scenario", help="Explore conditional key-hash links if supplied public keys are disclosed")
    scenario.add_argument("input", type=Path)
    scenario.add_argument("--public-keys", type=Path, required=True, help="Local JSON array of public SEC keys; never private keys")
    scenario.add_argument("--include-equivalent-encodings", action="store_true", help="Also match the other SEC encoding of the same public point, labeled as derived")
    scenario.add_argument("--format", choices=("text", "json", "html"), default="text")
    scenario.add_argument("--output", type=Path)
    scenario.add_argument("--force", action="store_true")
    scenario.add_argument("--fail-on-new-link", action="store_true", help="Exit 1 for new conditional links; incomplete input takes precedence")
    args = parser.parse_args(argv)
    try:
        if args.command == "bitcoin-scenario":
            report = load_scenario(args.input, args.public_keys, include_equivalent_encodings=args.include_equivalent_encodings)
        else:
            report = load_outputs(args.input) if args.command == "bitcoin" else scan_directory(args.directory)
        if args.command in ("bitcoin", "bitcoin-scenario"):
            render_html, render_text = (scenario_html, scenario_text) if args.command == "bitcoin-scenario" else (bitcoin_html, bitcoin_text)
            if args.format == "html":
                output = render_html(report)
            elif args.format == "json":
                output = json.dumps(report, indent=2, ensure_ascii=True) + "\n"
            else:
                output = render_text(report)
        elif args.format == "html":
            output = html_report(report)
        elif args.format in {"json", "sarif"}:
            output = json.dumps(sarif_report(report) if args.format == "sarif" else report, indent=2, ensure_ascii=True) + "\n"
        else:
            summary = report["summary"]
            lines = [f"PQ Readiness Radar {__version__}",
                     f"Source files scanned: {report['coverage']['scanned_files']}",
                     f"Migration: {summary['migration_candidate']} | Context review: {summary['context_review']} | PQC candidates: {summary['pqc_candidate']}"]
            for finding in report["findings"]:
                # JSON escaping prevents control sequences in malicious filenames.
                location = json.dumps(finding['file'], ensure_ascii=True)
                lines.append(f"{location}:{finding['line']} {finding['rule_id']} {finding['algorithm']} [{finding['category']}]")
            if report["coverage"]["incomplete"]:
                lines.append("INCOMPLETE: unreadable files or scan limits. Use JSON/HTML for coverage details.")
            lines.append("Candidates need manual review. Zero findings does not establish post-quantum security.")
            output = "\n".join(lines) + "\n"
        if args.output:
            if args.command in ("bitcoin", "bitcoin-scenario") and args.output.exists():
                inputs = [args.input] + ([args.public_keys] if args.command == "bitcoin-scenario" else [])
                if any(args.output.samefile(path) for path in inputs):
                    raise ValueError("Report would replace its input")
            write_report(args.output, output, args.force)
            print("Report written.", file=sys.stderr)
        else:
            print(output, end="")
    except (OSError, ValueError):
        parser.error("Cannot analyze input or write report. Check input format, bounds, paths, permissions and whether the output already exists.")
    if args.command in ("bitcoin", "bitcoin-scenario"):
        if report["coverage"]["incomplete"]:
            return 2
        if args.command == "bitcoin-scenario":
            return int(args.fail_on_new_link and bool(report["summary"]["newly_linkable"]))
        if args.fail_on_public_key and (report["summary"]["key_visible"] or report["summary"]["key_linked"]):
            return 1
        return 0
    if report["coverage"]["incomplete"] or not report["coverage"]["scanned_files"]:
        return 2
    if args.fail_on_migration and report["summary"]["migration_candidate"]:
        return 1
    return 0

