"""
nd-probe: CLI entry point.

Usage:
    python -m nd_probe <target> [options]

    nd-probe <target> --output report.json
    nd-probe <target> --format csv -o patterns.csv
"""

import argparse
import sys
from pathlib import Path
from typing import List

from .parser import parse_file, ShapeInfo, LoopInfo, AccessInfo
from .analyzer import analyze_patterns
from .verdict import compute_verdict
from .reporter import compute_summary, generate_json_report, generate_csv_report, print_summary


def discover_python_files(target: Path) -> List[Path]:
    """Find all .py files in target."""
    if target.is_file():
        if target.suffix == ".py":
            return [target]
        return []

    if target.is_dir():
        return list(target.rglob("*.py"))

    return []


def main():
    parser = argparse.ArgumentParser(
        prog="nd-probe",
        description="Detect ND-activable tensor indexing patterns in Python code."
    )

    parser.add_argument(
        "target",
        type=Path,
        help="Python file or directory to analyze"
    )

    parser.add_argument(
        "-o", "--output",
        type=Path,
        help="Output file (default: stdout)"
    )

    parser.add_argument(
        "-f", "--format",
        choices=["json", "csv"],
        default="json",
        help="Output format (default: json)"
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show detailed progress"
    )

    parser.add_argument(
        "--min-accesses",
        type=int,
        default=2,
        help="Minimum accesses to report (default: 2)"
    )

    args = parser.parse_args()

    # Validate target
    if not args.target.exists():
        print(f"Error: Target not found: {args.target}", file=sys.stderr)
        sys.exit(1)

    # Discover files
    files = discover_python_files(args.target)
    if not files:
        print(f"Error: No Python files found in {args.target}", file=sys.stderr)
        sys.exit(1)

    if args.verbose:
        print(f"Found {len(files)} Python file(s)")

    # Parse all files
    all_shapes: List[ShapeInfo] = []
    all_loops: List[LoopInfo] = []
    all_accesses: List[AccessInfo] = []
    total_lines = 0

    for filepath in files:
        if args.verbose:
            print(f"  Parsing: {filepath}")

        shapes, loops, accesses, lines = parse_file(filepath)
        all_shapes.extend(shapes)
        all_loops.extend(loops)
        all_accesses.extend(accesses)
        total_lines += lines

    if args.verbose:
        print(f"\nExtracted:")
        print(f"  Shapes:   {len(all_shapes)}")
        print(f"  Loops:    {len(all_loops)}")
        print(f"  Accesses: {len(all_accesses)}")

    # Analyze patterns
    patterns = analyze_patterns(all_shapes, all_loops, all_accesses)

    if args.verbose:
        print(f"\nAnalyzed {len(patterns)} patterns")

    # Compute summary and verdict
    summary = compute_summary(patterns, len(files), total_lines)
    verdict = compute_verdict(summary)

    # Print summary to stdout
    print_summary(summary, verdict, verbose=args.verbose)

    # Generate output
    if args.format == "json":
        output = generate_json_report(patterns, summary, verdict, str(args.target))
    else:
        output = generate_csv_report(patterns)

    # Write output
    if args.output:
        args.output.write_text(output)
        print(f"Report written to: {args.output}")
    elif args.format == "json" and not args.verbose:
        # Only print JSON if not verbose (already printed summary)
        pass
    elif args.format == "csv":
        print("\n--- CSV Output ---")
        print(output)

    # Exit code based on verdict
    if verdict.decision == "ARCHIVE":
        sys.exit(2)
    elif verdict.decision == "INCONCLUSIVE":
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
