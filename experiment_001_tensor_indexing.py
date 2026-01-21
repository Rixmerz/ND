"""
ND Experiment 001: Tensor Indexing - Binary vs Mixed-Radix Representation

Hypothesis: For tensors with shape (2, 3, 6), mixed-radix representation
reduces expensive operations (division, modulo) by ≥30% compared to
pure binary linearized indexing.

Metrics:
  - Primary: Count of expensive operations (div, mod)
  - Secondary: Execution time (reference only)

Author: ND Research
Version: 0.1
"""

import time
from dataclasses import dataclass, field
from typing import Callable


# =============================================================================
# INSTRUMENTATION
# =============================================================================

@dataclass
class OpCounter:
    """Tracks expensive operations."""
    divisions: int = 0
    modulos: int = 0
    multiplications: int = 0
    additions: int = 0
    conversions_to_linear: int = 0
    conversions_to_mixed: int = 0

    def reset(self):
        self.divisions = 0
        self.modulos = 0
        self.multiplications = 0
        self.additions = 0
        self.conversions_to_linear = 0
        self.conversions_to_mixed = 0

    @property
    def expensive_ops(self) -> int:
        """Division and modulo are expensive on binary hardware."""
        return self.divisions + self.modulos

    @property
    def cheap_ops(self) -> int:
        """Multiplication and addition are relatively cheap."""
        return self.multiplications + self.additions

    @property
    def total_conversions(self) -> int:
        return self.conversions_to_linear + self.conversions_to_mixed

    def summary(self) -> str:
        return (
            f"  Expensive ops (div+mod): {self.expensive_ops}\n"
            f"    - Divisions: {self.divisions}\n"
            f"    - Modulos: {self.modulos}\n"
            f"  Cheap ops (mul+add): {self.cheap_ops}\n"
            f"    - Multiplications: {self.multiplications}\n"
            f"    - Additions: {self.additions}\n"
            f"  Conversions: {self.total_conversions}\n"
            f"    - To linear: {self.conversions_to_linear}\n"
            f"    - To mixed: {self.conversions_to_mixed}"
        )


# Global counter (simple instrumentation)
counter = OpCounter()


# =============================================================================
# SHAPE DEFINITION
# =============================================================================

SHAPE = (2, 3, 6)  # Mixed factorization: 2 * 3 * 6 = 36 elements
D1, D2, D3 = SHAPE
TOTAL_ELEMENTS = D1 * D2 * D3

# Precomputed strides for row-major layout
STRIDE1 = D2 * D3  # 18
STRIDE2 = D3       # 6
STRIDE3 = 1        # 1


# =============================================================================
# APPROACH A: PURE BINARY (Linearized indices, decode when needed)
# =============================================================================

def linear_to_coords_binary(n: int) -> tuple[int, int, int]:
    """
    Decode linear index to coordinates using division and modulo.
    This is the expensive operation we want to avoid.
    """
    counter.divisions += 1
    i1 = n // STRIDE1

    counter.modulos += 1
    remainder = n % STRIDE1

    counter.divisions += 1
    i2 = remainder // STRIDE2

    counter.modulos += 1
    i3 = remainder % STRIDE2

    counter.conversions_to_mixed += 1
    return (i1, i2, i3)


def coords_to_linear_binary(i1: int, i2: int, i3: int) -> int:
    """
    Encode coordinates to linear index using multiplication and addition.
    This is relatively cheap.
    """
    counter.multiplications += 2
    counter.additions += 2
    counter.conversions_to_linear += 1
    return i1 * STRIDE1 + i2 * STRIDE2 + i3


def iterate_binary_decode_each(operation: Callable[[int, int, int, int], None]):
    """
    Iterate over tensor using linear indices.
    Decode to coordinates on each access (common pattern).
    """
    for n in range(TOTAL_ELEMENTS):
        i1, i2, i3 = linear_to_coords_binary(n)
        operation(n, i1, i2, i3)


def iterate_binary_encode_each(operation: Callable[[int, int, int, int], None]):
    """
    Iterate using nested loops over coordinates.
    Encode to linear index on each access.
    """
    for i1 in range(D1):
        for i2 in range(D2):
            for i3 in range(D3):
                n = coords_to_linear_binary(i1, i2, i3)
                operation(n, i1, i2, i3)


# =============================================================================
# APPROACH B: MIXED-RADIX (Maintain both representations)
# =============================================================================

@dataclass
class MixedIndex:
    """
    Represents an index in mixed-radix system (2, 3, 6).
    Maintains both coordinate and linear representation.
    """
    digits: list[int] = field(default_factory=lambda: [0, 0, 0])
    linear: int = 0

    @staticmethod
    def from_origin() -> 'MixedIndex':
        """Create index at origin (0, 0, 0)."""
        return MixedIndex(digits=[0, 0, 0], linear=0)

    def increment(self) -> bool:
        """
        Increment index by 1 in the last dimension.
        Propagate carry as needed.
        Returns False if overflow (end of iteration).

        Key insight: No division or modulo needed!
        Just increment digits and add stride to linear.
        """
        # Increment last digit
        self.digits[2] += 1
        counter.additions += 1  # linear += 1
        self.linear += 1

        # Check for carry in dimension 3
        if self.digits[2] >= D3:
            self.digits[2] = 0
            self.digits[1] += 1
            # No extra addition to linear (already done above)

            # Check for carry in dimension 2
            if self.digits[1] >= D2:
                self.digits[1] = 0
                self.digits[0] += 1

                # Check for overflow
                if self.digits[0] >= D1:
                    return False  # End of tensor

        return True

    def copy(self) -> 'MixedIndex':
        return MixedIndex(digits=self.digits.copy(), linear=self.linear)

    @property
    def coords(self) -> tuple[int, int, int]:
        return (self.digits[0], self.digits[1], self.digits[2])


def iterate_mixed_radix(operation: Callable[[int, int, int, int], None]):
    """
    Iterate over tensor using mixed-radix representation.
    Maintain both representations in parallel.
    No division or modulo during iteration!
    """
    idx = MixedIndex.from_origin()

    # Process first element
    i1, i2, i3 = idx.coords
    operation(idx.linear, i1, i2, i3)

    # Process remaining elements
    while idx.increment():
        i1, i2, i3 = idx.coords
        operation(idx.linear, i1, i2, i3)


# =============================================================================
# EXPERIMENT RUNNER
# =============================================================================

def run_experiment():
    """Run comparison experiment with instrumentation."""

    print("=" * 70)
    print("ND EXPERIMENT 001: Tensor Indexing Comparison")
    print("=" * 70)
    print(f"\nShape: {SHAPE}")
    print(f"Total elements: {TOTAL_ELEMENTS}")
    print(f"Strides: ({STRIDE1}, {STRIDE2}, {STRIDE3})")
    print()

    # Dummy operation (just to ensure iteration happens)
    results = []
    def collect(n, i1, i2, i3):
        results.append((n, i1, i2, i3))

    # -------------------------------------------------------------------------
    # Test A1: Binary with decode on each access
    # -------------------------------------------------------------------------
    print("-" * 70)
    print("APPROACH A1: Binary (decode coordinates each iteration)")
    print("-" * 70)

    counter.reset()
    results.clear()

    t0 = time.perf_counter()
    iterate_binary_decode_each(collect)
    t1 = time.perf_counter()

    time_a1 = (t1 - t0) * 1000
    ops_a1 = counter.expensive_ops

    print(f"\nResults: {len(results)} elements processed")
    print(f"Time: {time_a1:.3f} ms")
    print(f"\nOperation counts:")
    print(counter.summary())

    # Verify correctness
    assert len(results) == TOTAL_ELEMENTS
    assert results[0] == (0, 0, 0, 0)
    assert results[-1] == (35, 1, 2, 5)
    print("\n✓ Correctness verified")

    # -------------------------------------------------------------------------
    # Test A2: Binary with encode on each access
    # -------------------------------------------------------------------------
    print("\n" + "-" * 70)
    print("APPROACH A2: Binary (encode linear index each iteration)")
    print("-" * 70)

    counter.reset()
    results.clear()

    t0 = time.perf_counter()
    iterate_binary_encode_each(collect)
    t1 = time.perf_counter()

    time_a2 = (t1 - t0) * 1000
    ops_a2 = counter.expensive_ops

    print(f"\nResults: {len(results)} elements processed")
    print(f"Time: {time_a2:.3f} ms")
    print(f"\nOperation counts:")
    print(counter.summary())

    # Verify correctness
    assert len(results) == TOTAL_ELEMENTS
    assert results[0] == (0, 0, 0, 0)
    assert results[-1] == (35, 1, 2, 5)
    print("\n✓ Correctness verified")

    # -------------------------------------------------------------------------
    # Test B: Mixed-radix representation
    # -------------------------------------------------------------------------
    print("\n" + "-" * 70)
    print("APPROACH B: Mixed-Radix (maintain both representations)")
    print("-" * 70)

    counter.reset()
    results.clear()

    t0 = time.perf_counter()
    iterate_mixed_radix(collect)
    t1 = time.perf_counter()

    time_b = (t1 - t0) * 1000
    ops_b = counter.expensive_ops

    print(f"\nResults: {len(results)} elements processed")
    print(f"Time: {time_b:.3f} ms")
    print(f"\nOperation counts:")
    print(counter.summary())

    # Verify correctness
    assert len(results) == TOTAL_ELEMENTS
    assert results[0] == (0, 0, 0, 0)
    assert results[-1] == (35, 1, 2, 5)
    print("\n✓ Correctness verified")

    # -------------------------------------------------------------------------
    # ANALYSIS
    # -------------------------------------------------------------------------
    print("\n" + "=" * 70)
    print("ANALYSIS")
    print("=" * 70)

    print("\n┌─────────────────────────────────────────────────────────────────┐")
    print("│                    EXPENSIVE OPERATIONS (div + mod)              │")
    print("├─────────────────────────────────────────────────────────────────┤")
    print(f"│  A1 (binary decode):     {ops_a1:4d} operations                       │")
    print(f"│  A2 (binary encode):     {ops_a2:4d} operations                       │")
    print(f"│  B  (mixed-radix):       {ops_b:4d} operations                       │")
    print("└─────────────────────────────────────────────────────────────────┘")

    # Calculate reduction
    if ops_a1 > 0:
        reduction_vs_a1 = ((ops_a1 - ops_b) / ops_a1) * 100
        print(f"\n  Reduction vs A1: {reduction_vs_a1:.1f}%")

    if ops_a2 > 0:
        reduction_vs_a2 = ((ops_a2 - ops_b) / ops_a2) * 100
        print(f"  Reduction vs A2: {reduction_vs_a2:.1f}%")

    print("\n┌─────────────────────────────────────────────────────────────────┐")
    print("│                    EXECUTION TIME (reference only)              │")
    print("├─────────────────────────────────────────────────────────────────┤")
    print(f"│  A1 (binary decode):     {time_a1:7.3f} ms                           │")
    print(f"│  A2 (binary encode):     {time_a2:7.3f} ms                           │")
    print(f"│  B  (mixed-radix):       {time_b:7.3f} ms                           │")
    print("└─────────────────────────────────────────────────────────────────┘")

    # -------------------------------------------------------------------------
    # SUCCESS CRITERIA
    # -------------------------------------------------------------------------
    print("\n" + "=" * 70)
    print("SUCCESS CRITERIA EVALUATION")
    print("=" * 70)

    threshold = 30.0

    # Compare against A1 (the common pattern: iterate linearly, decode to coords)
    success_vs_a1 = reduction_vs_a1 >= threshold if ops_a1 > 0 else False

    print(f"\n  Target: ≥{threshold:.0f}% reduction in expensive operations")
    print(f"  Result vs A1 (decode pattern): {reduction_vs_a1:.1f}%")

    if success_vs_a1:
        print(f"\n  ✓ SUCCESS: Mixed-radix achieves {reduction_vs_a1:.1f}% reduction")
        print(f"             (exceeds {threshold:.0f}% threshold)")
    else:
        print(f"\n  ✗ BELOW THRESHOLD: Only {reduction_vs_a1:.1f}% reduction")

    # Additional insight: A2 has 0 expensive ops but that's because
    # it never needs to decode - it's a different use case
    print(f"\n  Note: A2 (encode pattern) has {ops_a2} expensive ops because")
    print(f"        it never decodes. This represents the case where you")
    print(f"        only need linear indices, not coordinates.")

    print("\n" + "=" * 70)
    print("CONCLUSION")
    print("=" * 70)

    if success_vs_a1:
        print("""
  The mixed-radix approach eliminates ALL expensive operations
  (division, modulo) during iteration by maintaining dual representation.

  Key insight validated:
    - Binary decode: O(k) expensive ops PER ELEMENT (k = dimensions)
    - Mixed-radix:   O(1) cheap ops PER ELEMENT (just increment + carry)

  The hypothesis is CONFIRMED for the iteration pattern.
  Next step: Test amortization with boundary crossings.
""")
    else:
        print("""
  The reduction did not meet the 30% threshold.
  Review the instrumentation or reconsider the hypothesis.
""")

    return {
        'ops_a1': ops_a1,
        'ops_a2': ops_a2,
        'ops_b': ops_b,
        'reduction_vs_a1': reduction_vs_a1,
        'success': success_vs_a1
    }


if __name__ == "__main__":
    run_experiment()
