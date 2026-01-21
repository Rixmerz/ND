"""
nd-probe: Criteria evaluation (A1-A5, N1-N5).
Implements exactly the criteria from ND v0.1 whitepaper.
"""

from dataclasses import dataclass
from typing import List, Dict, Optional, Any
from .parser import ShapeInfo, LoopInfo, AccessInfo
from .factors import analyze_dimension, is_power_of_2


@dataclass
class Pattern:
    """A detected pattern with criteria evaluation."""
    pattern_id: str
    file: str
    line: int

    # Shape info
    shape: Optional[List[int]]
    shape_source: str
    dimensions: Optional[int]
    factors: Optional[Dict[str, Any]]
    has_non_power_of_2: Optional[bool]

    # Access info
    access_type: str
    loop_depth: int
    estimated_accesses: Optional[int]

    # Criteria evaluation
    criteria_passed: List[str]
    criteria_failed: List[str]
    nd_activable: bool
    rejection_reason: Optional[str]


def evaluate_criteria(
    shape: ShapeInfo,
    access: AccessInfo,
    loops: List[LoopInfo],
    pattern_id: str
) -> Pattern:
    """
    Evaluate A1-A5 and N1-N5 criteria for a shape+access pattern.

    Criteria from ND v0.1:
    A1: Shape has at least one dimension that is not a power of 2
    A2: Access pattern is structured (SEQUENTIAL, STRIDED, SLICE)
    A3: Estimated accesses >= 2 (break-even threshold)
    A4: No destructive operations
    A5: Shape is static or bounded

    N1: All dimensions are powers of 2 (negates A1)
    N2: Single access (not in loop or loop bound = 1)
    N3: Shape is dynamic without bounds
    N4: Access type is DESTRUCTIVE
    N5: Cost unfavorable (not evaluated by probe - requires runtime)
    """

    passed = []
    failed = []

    # Analyze shape
    shape_list = shape.shape
    shape_source = shape.shape_source
    dimensions = len(shape_list) if shape_list else None

    factors_dict = None
    has_non_power_of_2 = None

    if shape_list:
        factors_dict = {}
        has_non_power_of_2 = False
        for i, dim_val in enumerate(shape_list):
            key = f"d{i}"
            factors_dict[key] = analyze_dimension(dim_val)
            if not is_power_of_2(dim_val):
                has_non_power_of_2 = True

    # Calculate loop depth and estimated accesses
    loop_depth = 0
    estimated_accesses = None

    if access.in_loop and access.loop_vars:
        # Find loops that:
        # 1. Have a variable that's in access.loop_vars
        # 2. Are defined BEFORE the access line (and closest to it)
        matching_loops = []
        for var in access.loop_vars:
            # Find the closest loop with this variable that precedes the access
            candidates = [l for l in loops if l.variable == var and l.line <= access.line]
            if candidates:
                # Take the one closest to the access (highest line number)
                closest = max(candidates, key=lambda l: l.line)
                matching_loops.append(closest)

        loop_depth = len(matching_loops)

        # Estimate accesses from loop bounds
        if matching_loops:
            accesses = 1
            all_bounds_known = True
            for loop in matching_loops:
                if loop.bound is not None:
                    accesses *= loop.bound
                else:
                    all_bounds_known = False
            if all_bounds_known:
                estimated_accesses = accesses

    # =========================================
    # EVALUATE POSITIVE CRITERIA (A1-A5)
    # =========================================

    # A1: Shape has at least one dimension that is not a power of 2
    a1_pass = has_non_power_of_2 is True
    if a1_pass:
        passed.append("A1")

    # A2: Access pattern is structured
    a2_pass = access.access_type in ("SEQUENTIAL", "STRIDED", "SLICE")
    if a2_pass:
        passed.append("A2")

    # A3: Estimated accesses >= 2
    a3_pass = False
    if estimated_accesses is not None and estimated_accesses >= 2:
        a3_pass = True
    elif access.in_loop and loop_depth > 0:
        # If in loop but bound unknown, assume passes
        a3_pass = True
    if a3_pass:
        passed.append("A3")

    # A4: No destructive operations
    a4_pass = access.access_type != "DESTRUCTIVE"
    if a4_pass:
        passed.append("A4")

    # A5: Shape is static or bounded
    a5_pass = shape_source in ("literal", "variable")
    if a5_pass:
        passed.append("A5")

    # =========================================
    # EVALUATE NEGATIVE CRITERIA (N1-N5)
    # =========================================

    rejection_reason = None

    # N1: All dimensions are powers of 2
    n1_fail = (has_non_power_of_2 is False) and (shape_list is not None)
    if n1_fail:
        failed.append("N1")
        if not rejection_reason:
            rejection_reason = "N1: all dimensions are powers of 2"

    # N2: Single access (not in loop or loop bound = 1)
    n2_fail = False
    if not access.in_loop:
        n2_fail = True
    elif estimated_accesses is not None and estimated_accesses <= 1:
        n2_fail = True
    if n2_fail:
        failed.append("N2")
        if not rejection_reason:
            rejection_reason = "N2: single access, not in loop"

    # N3: Shape is dynamic without bounds
    n3_fail = shape_source == "dynamic"
    if n3_fail:
        failed.append("N3")
        if not rejection_reason:
            rejection_reason = "N3: shape not statically determinable"

    # N4: Access type is DESTRUCTIVE
    n4_fail = access.access_type == "DESTRUCTIVE"
    if n4_fail:
        failed.append("N4")
        if not rejection_reason:
            rejection_reason = "N4: destructive access pattern"

    # N5: Cost unfavorable - NOT EVALUATED by probe (requires runtime measurement)
    # We skip N5 as specified in the design

    # =========================================
    # FINAL DECISION
    # =========================================
    # nd_activable = (A1 ∧ A2 ∧ A3 ∧ A4 ∧ A5) ∧ ¬(N1 ∨ N2 ∨ N3 ∨ N4)

    all_positive = a1_pass and a2_pass and a3_pass and a4_pass and a5_pass
    any_negative = n1_fail or n2_fail or n3_fail or n4_fail

    nd_activable = all_positive and not any_negative

    return Pattern(
        pattern_id=pattern_id,
        file=access.file,
        line=access.line,
        shape=shape_list,
        shape_source=shape_source,
        dimensions=dimensions,
        factors=factors_dict,
        has_non_power_of_2=has_non_power_of_2,
        access_type=access.access_type,
        loop_depth=loop_depth,
        estimated_accesses=estimated_accesses,
        criteria_passed=passed,
        criteria_failed=failed,
        nd_activable=nd_activable,
        rejection_reason=rejection_reason if not nd_activable else None
    )


def analyze_patterns(
    shapes: List[ShapeInfo],
    loops: List[LoopInfo],
    accesses: List[AccessInfo]
) -> List[Pattern]:
    """
    Analyze all detected accesses against shapes.
    Returns list of evaluated patterns.
    """
    patterns = []
    pattern_counter = 0

    # Build shape lookup by file
    shapes_by_file: Dict[str, List[ShapeInfo]] = {}
    for shape in shapes:
        if shape.file not in shapes_by_file:
            shapes_by_file[shape.file] = []
        shapes_by_file[shape.file].append(shape)

    # For each access, try to match with a shape
    for access in accesses:
        file_shapes = shapes_by_file.get(access.file, [])

        # Find closest preceding shape definition
        matched_shape = None
        for shape in reversed(file_shapes):
            if shape.line <= access.line:
                matched_shape = shape
                break

        # If no match found, create synthetic dynamic shape
        if matched_shape is None:
            matched_shape = ShapeInfo(
                file=access.file,
                line=access.line,
                shape=None,
                shape_source="dynamic"
            )

        pattern_counter += 1
        pattern_id = f"P{pattern_counter:03d}"

        pattern = evaluate_criteria(
            shape=matched_shape,
            access=access,
            loops=[l for l in loops if l.file == access.file],
            pattern_id=pattern_id
        )
        patterns.append(pattern)

    return patterns
