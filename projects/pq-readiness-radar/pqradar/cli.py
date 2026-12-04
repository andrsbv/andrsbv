import argparse
import json
from pathlib import Path
import sys

from . import __version__
from .report import html_report, sarif_report
from .scanner import scan_directory


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Offline source inventory for post-quantum migration planning; not a security certification.")
    parser.add_argument("--version", action="version", version=f"pq-radar {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)
    scan = subparsers.add_parser("scan", help="Read supported source files without executing them")
    scan.add_argument("directory")
    scan.add_argument("--format", choices=("text", "json", "html", "sarif"), default="text")
    scan.add_argument("--output", type=Path, help="Create a new report file; existing files are not overwritten")
    scan.add_argument("--force", action="store_true", help="Explicitly allow replacing an existing report")
    scan.add_argument("--fail-on-migration", action="store_true", help="Exit 1 if there are classical public-key migration candidates")
    args = parser.parse_args(argv)
    try:
        report = scan_directory(args.directory)
        if args.format == "html":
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
            if args.output.is_symlink():
                parser.error("Refusing a symlink output path.")
            with args.output.open("w" if args.force else "x", encoding="utf-8") as stream:
                stream.write(output)
            print("Report written.", file=sys.stderr)
        else:
            print(output, end="")
    except (OSError, ValueError):
        parser.error("Cannot scan directory or write report. Check paths, permissions and whether the output already exists.")
    if report["coverage"]["incomplete"] or not report["coverage"]["scanned_files"]:
        return 2
    if args.fail_on_migration and report["summary"]["migration_candidate"]:
        return 1
    return 0

