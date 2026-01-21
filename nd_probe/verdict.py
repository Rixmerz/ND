"""
nd-probe: Verdict logic (CONTINUE / INCONCLUSIVE / ARCHIVE).
Thresholds from nd-probe design v0.2 - NOT to be modified.
"""

from dataclasses import dataclass
from typing import Dict

# Thresholds from design - DO NOT MODIFY
THRESHOLD_MIN_PATTERNS = 20
THRESHOLD_MIN_ACTIVATION_RATE = 0.10  # 10%
THRESHOLD_MIN_NON_POWER_2_RATE = 0.10  # 10%


@dataclass
class Verdict:
    """Final verdict for ND continuation."""
    decision: str  # "CONTINUE", "INCONCLUSIVE", "ARCHIVE"
    rationale: str
    confidence: str  # "HIGH", "MEDIUM", "LOW", "N/A"
    recommendation: str


def compute_verdict(summary: Dict) -> Verdict:
    """
    Compute verdict based on summary statistics.

    Logic from nd-probe design v0.2:
    - If total_patterns < 20: INCONCLUSIVE
    - If non_power_of_2_rate < 10%: ARCHIVE
    - If activation_rate < 10%: ARCHIVE
    - If activation_rate >= 10%: CONTINUE
    - If activation_rate >= 30%: CONTINUE with HIGH confidence
    """

    total_patterns = summary.get("total_patterns", 0)
    activation_rate = summary.get("activation_rate", 0.0)
    non_power_of_2_rate = summary.get("non_power_of_2_rate", 0.0)

    # Insufficient data
    if total_patterns < THRESHOLD_MIN_PATTERNS:
        return Verdict(
            decision="INCONCLUSIVE",
            rationale=f"Insufficient patterns detected ({total_patterns} < {THRESHOLD_MIN_PATTERNS})",
            confidence="N/A",
            recommendation="Analyze larger codebase to reach minimum pattern threshold"
        )

    # ND not applicable: all shapes are powers of 2
    if non_power_of_2_rate < THRESHOLD_MIN_NON_POWER_2_RATE:
        return Verdict(
            decision="ARCHIVE",
            rationale=f"Only {non_power_of_2_rate*100:.1f}% of shapes have non-power-of-2 factors (threshold: {THRESHOLD_MIN_NON_POWER_2_RATE*100:.0f}%)",
            confidence="HIGH",
            recommendation="ND hypothesis not supported by analyzed code. Archive project."
        )

    # ND not applicable: too few activable patterns
    if activation_rate < THRESHOLD_MIN_ACTIVATION_RATE:
        return Verdict(
            decision="ARCHIVE",
            rationale=f"Only {activation_rate*100:.1f}% of patterns would activate ND (threshold: {THRESHOLD_MIN_ACTIVATION_RATE*100:.0f}%)",
            confidence="HIGH",
            recommendation="ND applicability too narrow. Archive project."
        )

    # ND has potential
    if activation_rate >= 0.30:
        confidence = "HIGH"
    elif activation_rate >= 0.20:
        confidence = "MEDIUM"
    else:
        confidence = "LOW"

    return Verdict(
        decision="CONTINUE",
        rationale=f"Activation rate ({activation_rate*100:.1f}%) exceeds threshold ({THRESHOLD_MIN_ACTIVATION_RATE*100:.0f}%)",
        confidence=confidence,
        recommendation="Proceed to E1 (hardware cost validation)"
    )
