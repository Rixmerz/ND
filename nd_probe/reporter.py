"""
nd-probe: Report generation (JSON and CSV output).
"""

import json
import csv
from io import StringIO
from datetime import datetime, timezone
from typing import List, Dict, Any
from dataclasses import asdict

from .analyzer import Pattern
from .verdict import Verdict


def compute_summary(patterns: List[Pattern], files_analyzed: int, lines_analyzed: int) -> Dict[str, Any]:
    """Compute summary statistics from patterns."""

    total_patterns = len(patterns)
    nd_activable_count = sum(1 for p in patterns if p.nd_activable)
    nd_rejected_count = total_patterns - nd_activable_count

    # Count shapes with static vs dynamic
    shapes_static = sum(1 for p in patterns if p.shape is not None)
    shapes_dynamic = sum(1 for p in patterns if p.shape is None)

    # Count shapes with non-power-of-2 factors
    shapes_with_non_power_of_2 = sum(
        1 for p in patterns
        if p.has_non_power_of_2 is True
    )

    # Rejection distribution
    rejection_dist = {
        "N1_all_power_of_2": 0,
        "N2_single_access": 0,
        "N3_dynamic_shape": 0,
        "N4_destructive_op": 0
    }
    for p in patterns:
        if "N1" in p.criteria_failed:
            rejection_dist["N1_all_power_of_2"] += 1
        if "N2" in p.criteria_failed:
            rejection_dist["N2_single_access"] += 1
        if "N3" in p.criteria_failed:
            rejection_dist["N3_dynamic_shape"] += 1
        if "N4" in p.criteria_failed:
            rejection_dist["N4_destructive_op"] += 1

    # Rates
    activation_rate = nd_activable_count / total_patterns if total_patterns > 0 else 0.0
    non_power_of_2_rate = shapes_with_non_power_of_2 / total_patterns if total_patterns > 0 else 0.0

    return {
        "total_shapes": total_patterns,  # Each pattern is associated with a shape
        "shapes_static": shapes_static,
        "shapes_dynamic": shapes_dynamic,
        "total_patterns": total_patterns,
        "nd_activable_count": nd_activable_count,
        "nd_rejected_count": nd_rejected_count,
        "activation_rate": activation_rate,
        "non_power_of_2_rate": non_power_of_2_rate,
        "rejection_distribution": rejection_dist,
        "files_analyzed": files_analyzed,
        "lines_analyzed": lines_analyzed
    }


def pattern_to_dict(pattern: Pattern) -> Dict[str, Any]:
    """Convert Pattern to JSON-serializable dict."""
    d = asdict(pattern)
    # Convert shape list to proper format
    if d["shape"] is not None:
        d["shape"] = list(d["shape"])
    if d["estimated_accesses"] is None:
        d["estimated_accesses"] = "unknown"
    return d


def generate_json_report(
    patterns: List[Pattern],
    summary: Dict[str, Any],
    verdict: Verdict,
    target: str
) -> str:
    """Generate JSON report."""

    report = {
        "metadata": {
            "version": "0.2",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "target": target,
            "files_analyzed": summary["files_analyzed"],
            "lines_analyzed": summary["lines_analyzed"]
        },
        "summary": {
            "total_shapes": summary["total_shapes"],
            "shapes_static": summary["shapes_static"],
            "shapes_dynamic": summary["shapes_dynamic"],
            "total_patterns": summary["total_patterns"],
            "nd_activable_count": summary["nd_activable_count"],
            "nd_rejected_count": summary["nd_rejected_count"],
            "activation_rate": round(summary["activation_rate"], 4),
            "non_power_of_2_rate": round(summary["non_power_of_2_rate"], 4),
            "rejection_distribution": summary["rejection_distribution"]
        },
        "patterns": [pattern_to_dict(p) for p in patterns],
        "verdict": {
            "decision": verdict.decision,
            "rationale": verdict.rationale,
            "confidence": verdict.confidence,
            "recommendation": verdict.recommendation
        }
    }

    return json.dumps(report, indent=2)


def generate_csv_report(patterns: List[Pattern]) -> str:
    """Generate CSV report (simplified pattern list)."""

    output = StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow([
        "pattern_id",
        "file",
        "line",
        "shape",
        "has_non_power_of_2",
        "access_type",
        "loop_depth",
        "estimated_accesses",
        "nd_activable",
        "rejection_reason"
    ])

    # Data rows
    for p in patterns:
        shape_str = str(p.shape) if p.shape else "dynamic"
        est_accesses = p.estimated_accesses if p.estimated_accesses else "unknown"
        rejection = p.rejection_reason.split(":")[0] if p.rejection_reason else ""

        writer.writerow([
            p.pattern_id,
            p.file,
            p.line,
            shape_str,
            p.has_non_power_of_2,
            p.access_type,
            p.loop_depth,
            est_accesses,
            p.nd_activable,
            rejection
        ])

    return output.getvalue()


def print_summary(summary: Dict[str, Any], verdict: Verdict, verbose: bool = False):
    """Print summary to stdout."""

    print("\n" + "=" * 60)
    print("nd-probe RESULTS")
    print("=" * 60)

    print(f"\nFiles analyzed:    {summary['files_analyzed']}")
    print(f"Lines analyzed:    {summary['lines_analyzed']}")
    print(f"Patterns detected: {summary['total_patterns']}")

    print(f"\n--- Shape Analysis ---")
    print(f"Static shapes:     {summary['shapes_static']}")
    print(f"Dynamic shapes:    {summary['shapes_dynamic']}")
    print(f"Non-power-of-2:    {summary['non_power_of_2_rate']*100:.1f}%")

    print(f"\n--- ND Activation ---")
    print(f"Activable:         {summary['nd_activable_count']} ({summary['activation_rate']*100:.1f}%)")
    print(f"Rejected:          {summary['nd_rejected_count']}")

    if verbose:
        print(f"\n--- Rejection Breakdown ---")
        rd = summary['rejection_distribution']
        print(f"N1 (all power of 2):  {rd['N1_all_power_of_2']}")
        print(f"N2 (single access):   {rd['N2_single_access']}")
        print(f"N3 (dynamic shape):   {rd['N3_dynamic_shape']}")
        print(f"N4 (destructive op):  {rd['N4_destructive_op']}")

    print(f"\n{'=' * 60}")
    print(f"VERDICT: {verdict.decision}")
    print(f"{'=' * 60}")
    print(f"Rationale:      {verdict.rationale}")
    print(f"Confidence:     {verdict.confidence}")
    print(f"Recommendation: {verdict.recommendation}")
    print()
