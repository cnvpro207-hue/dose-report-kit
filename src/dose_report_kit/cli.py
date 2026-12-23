# Command-line interface: dose-report-kit readings.csv [--format json]
from __future__ import annotations

import argparse
import json
import sys

from .core import load_readings, render_csv, render_markdown, summarise


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dose-report-kit",
        description="Summarise occupational dosimetry badge readings from CSV.",
    )
    parser.add_argument("csv_file", help="CSV file with badge readings")
    parser.add_argument("--threshold", type=float, default=1.0,
                        help="Review threshold in mSv (default: 1.0)")
    parser.add_argument("--format", choices=["markdown", "json", "csv"], default="markdown")
    parser.add_argument("--anonymize", action="store_true",
                        help="Replace wearer IDs with short hashes in the report")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        readings = load_readings(args.csv_file)
        summary = summarise(
            readings,
            review_threshold_msv=args.threshold,
            anonymize=args.anonymize,
        )
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    elif args.format == "csv":
        print(render_csv(summary), end="")
    else:
        print(render_markdown(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
