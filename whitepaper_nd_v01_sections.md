# ND Whitepaper v0.1 — Semantic Multi-Basis Evaluation

**Version:** 0.1 (Draft)
**Status:** Conceptual / Pre-implementation
**Scope:** Tensor indexing with factorizable shapes

---

## Section 1: Abstract

ND is a proposed static analysis layer that evaluates, at compile time, whether a mathematical operation on tensors would benefit from mixed-radix numeric representation before execution on conventional binary hardware.

**ND is NOT:**
- A general-purpose programming language
- A replacement for binary arithmetic
- An alternative runtime
- A guaranteed automatic optimization

**ND IS:**
- A decision protocol between representations
- An advisory layer that the compiler may ignore
- A static analysis system with explicit criteria
- A falsifiable proposal with defined metrics

The goal of this document is to precisely delimit what problem ND addresses, under what conditions it is applicable, and when it must be rejected.

---

## Section 2: Motivation and Delimitation

### 2.1 The Specific Problem

When a tensor of shape `(d₁, d₂, ..., dₖ)` is stored in linear memory, the conversion between coordinates and linear index requires division and modulo operations:

```
Coordinates → Linear:  n = Σⱼ iⱼ · strideⱼ        (multiplication, addition)
Linear → Coordinates:  iⱼ = ⌊n / strideⱼ⌋ mod dⱼ  (division, modulo)
```

The second operation is expensive when `dⱼ` is not a power of 2.

**Observation:** If dimensions contain non-binary factors (3, 5, 6, etc.), coordinate decoding has cost `O(k)` division/modulo operations per access. In iterations over the tensor, this cost multiplies by the number of elements.

**ND Hypothesis:** For certain structured access patterns over tensors with factorizable shapes, maintaining a dual representation (mixed + linear) reduces total operation cost.

### 2.2 What ND Does NOT Solve

#### ND does not improve binary arithmetic

ND does not propose that base 3 or base 6 are "better" than base 2 for computation. Final execution always occurs on binary hardware. ND only proposes that *certain indexing operations* may benefit from an intermediate representation during analysis and code generation.

```
┌─────────────────────────────────────────────────────────────────┐
│                    EXECUTION FLOW                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   Source Code                                                    │
│       │                                                          │
│       ▼                                                          │
│   ┌─────────────────┐                                           │
│   │  ND Analysis    │  ← Mixed representation (conceptual)      │
│   │  (compile       │                                           │
│   │   time)         │                                           │
│   └────────┬────────┘                                           │
│            │                                                     │
│            ▼                                                     │
│   ┌─────────────────┐                                           │
│   │  Binary code    │  ← Real execution (always binary)         │
│   │  (runtime)      │                                           │
│   └─────────────────┘                                           │
│                                                                  │
│   ND DOES NOT MODIFY RUNTIME. It only influences code generation.
└─────────────────────────────────────────────────────────────────┘
```

#### ND is not an automatic optimizer

ND does not guarantee improvements. The MCP (Meta-Cognitive Protocol) *proposes* a representation based on static analysis. The compiler may reject it. If analysis fails or is inconclusive, the system uses standard binary.

```
ND Guarantee:
  - If ND activates, there is quantifiable evidence of benefit
  - If there is no evidence, ND does NOT activate
  - Default behavior is binary
```

#### ND does not apply to arbitrary operations

ND v0.1 has limited scope:

| In scope | Out of scope |
|----------|--------------|
| Tensor indexing | Floating-point arithmetic |
| Structured iteration | Symbolic operations |
| Dimensional slicing | Graphs, trees, dynamic structures |
| Shapes with mixed factors | Shapes purely power of 2 |

#### ND is not magic

There is no "ND runtime" that executes operations in base 3.
There is no ternary hardware involved.
There is no data conversion in memory.

ND is exclusively a *code generation* technique that:
1. Analyzes access patterns
2. Decides whether to maintain indices in dual representation during iteration
3. Generates code that avoids unnecessary divisions/modulos

### 2.3 Why It Is a Decision Layer

#### Separation of Concerns Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│   ┌─────────────┐      ┌─────────────┐      ┌─────────────┐    │
│   │   Source    │      │     MCP     │      │  Compiler   │    │
│   │   (what)    │ ───▶ │  (analysis) │ ───▶ │  (how)      │    │
│   └─────────────┘      └─────────────┘      └─────────────┘    │
│                              │                     │            │
│                              ▼                     ▼            │
│                        Recommendation          Decision         │
│                        (advisory)              (final)          │
│                                                                  │
│   The MCP does NOT execute code. The MCP does NOT decide        │
│   unilaterally. The MCP proposes. The compiler validates        │
│   and decides.                                                  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

#### The MCP Is Not Artificial Intelligence

The term "Meta-Cognitive Protocol" may suggest an intelligent system. It is not. The MCP is a set of deterministic rules with:

- Formalized inputs (AST, shape, access pattern)
- Formalized outputs (recommendation, justification, estimated cost)
- Explicit activation and rejection criteria
- Complete decision traceability

```
MCP = Σ deterministic rules, not AI

Guaranteed properties:
  - Determinism: f(x) = f(x) always
  - Explainability: every recommendation has justification
  - Auditability: every trace is reproducible
  - Falsifiability: criteria are verifiable
```

### 2.4 Applicability Conditions

ND is applicable if and only if ALL the following conditions are met:

| # | Condition | Verification |
|---|-----------|--------------|
| 1 | Shape known or bounded at compile time | Type analysis |
| 2 | At least one dimension is not a power of 2 | Factorization |
| 3 | Structured access pattern (loop, slice) | AST analysis |
| 4 | Multiple accesses (≥ break-even) | Static counting |
| 5 | No structure-destroying operations | Operation scan |
| 6 | Favorable estimated cost | Cost model |

**If any condition fails, ND does not activate.**

### 2.5 Falsifiability Statement

ND makes verifiable claims. If any of these is proven false, the ND hypothesis requires revision:

```
CLAIM 1: For sequential iteration over tensor (2,3,6), mixed
         representation reduces div/mod operations by ≥90%.

         Status: VALIDATED (Experiment ND-E1: 100% reduction)

CLAIM 2: Initial conversion cost is amortized with ≥2 accesses
         when coordinates are needed.

         Status: THEORETICALLY DERIVED, pending empirical validation

CLAIM 3: For shapes purely power of 2, ND offers no advantage
         over standard binary indexing.

         Status: ASSUMED BY DESIGN (ND does not activate in this case)
```

### 2.6 Relationship to Prior Work

ND is not the first system to consider alternative bases:

| Precedent | Relationship to ND |
|-----------|-------------------|
| Setun (ternary computer) | ND does not propose ternary hardware |
| Balanced ternary (Knuth) | ND uses mixed-radix, not balanced ternary |
| Mixed-radix FFT | Inspiration, but ND is for general indexing |
| Polyhedral compilation | Complementary, not competitor |

**Key difference:** ND does not propose changing *data* representation, only *index* representation during analysis/code generation.

---

## Section 3: Case ND-E1 — Empirical Validation of Tensor Indexing

### Experiment Configuration

```
Shape:           (2, 3, 6)
Total elements:  36
Pattern:         Complete sequential iteration
Metric:          Count of expensive operations (div, mod)
```

### Results

| Approach | Div | Mod | Total expensive | Mul | Add | Total cheap |
|----------|-----|-----|-----------------|-----|-----|-------------|
| A1: Binary decode | 72 | 72 | **144** | 0 | 0 | 0 |
| A2: Binary encode | 0 | 0 | 0 | 72 | 72 | 144 |
| B: Mixed-radix | 0 | 0 | **0** | 0 | 36 | 36 |

### Conclusion

- Expensive operation reduction: **100%** (144 → 0)
- Total operation reduction: **75%** (144 → 36)
- Success criterion (≥30%): **Exceeded**

### Experiment Limitation

Optimal case without boundary crossings. Initial conversion amortization requires separate analysis (see Section 4.3).

---

## Section 4: ND Non-Activation Criteria

### 4.1 Fundamental Principle

> ND must activate only when quantifiable evidence of advantage exists.
> Default mode is binary; ND is opt-in based on static analysis.

### 4.2 Taxonomy of Non-Activation Cases

#### 4.2.1 N1: Incompatible Shape

**Definition:** A shape is incompatible with ND when it offers no structural advantage.

```
CONDITION N1:
  Shape S = (d₁, d₂, ..., dₖ) is INCOMPATIBLE if:
    ∀j: dⱼ = 2^nⱼ for some nⱼ ≥ 0

  That is: all dimensions are powers of 2.
```

**Reason:** Division and modulo by powers of 2 are shift operations, as cheap as increment. There is no advantage in mixed representation.

**Examples:**

| Shape | Factorization | ND Activated |
|-------|---------------|--------------|
| (2, 4, 8) | 2¹ × 2² × 2³ | NO — all powers of 2 |
| (2, 3, 8) | 2¹ × 3¹ × 2³ | YES — factor 3 present |
| (4, 9, 16) | 2² × 3² × 2⁴ | YES — factor 3 present |
| (8, 8, 8) | 2³ × 2³ × 2³ | NO — all powers of 2 |

#### 4.2.2 N2: Single Access Operation

**Definition:** Isolated access without iteration or reuse.

```
CONDITION N2:
  Operation O has SINGLE ACCESS if:
    - Not inside a loop
    - Index is not reused in subsequent operations
    - No slicing or broadcasting involved
```

**Reason:** Conversion cost (if needed) is not amortized.

**Rejection example:**

```python
# Single access — ND not beneficial
value = T[1, 2, 4]
return value * 2
```

**Acceptance example:**

```python
# Access in loop — ND beneficial
for i in range(T.shape[0]):
    process(T[i, :, :])
```

#### 4.2.3 N3: Dynamic Shape Without Bounds

**Definition:** Shape not known at compile time and without restrictions.

```
CONDITION N3:
  Shape S is DYNAMIC WITHOUT BOUNDS if:
    - At least one dⱼ is a runtime variable
    - No type annotation bounds dⱼ
    - No assert or contract restricts dⱼ
```

**Reason:** Without knowing the shape, the mixed system cannot be determined nor can digit structures be preallocated.

**Rejection example:**

```python
def process(T):  # Completely unknown shape
    ...
```

**Acceptance example:**

```python
def process(T: Tensor[2, 3, int]):  # First dims fixed
    assert T.shape[2] <= 1000       # Explicit bound
    ...
```

#### 4.2.4 N4: Structure-Destroying Operations

**Definition:** Operations that eliminate the index ↔ coordinate correspondence.

```
CONDITION N4:
  Operation O is STRUCTURE-DESTROYING if:
    - Boolean indexing: T[mask]
    - Scatter/gather with arbitrary indices
    - Incompatible reshape (see Theorem 2.3)
    - Flatten without subsequent structured reshape
```

**Reason:** Post-operation, indices have no dimensional semantics.

**List of destroying operations:**

| Operation | Why it destroys structure |
|-----------|--------------------------|
| `T[bool_mask]` | Output shape depends on values, not structure |
| `T.flatten()` | Reduces to 1D, loses all dimensions |
| `T.reshape(incompatible)` | No valid dimension partition exists |
| `gather(T, arbitrary_indices)` | Unpredictable access pattern |
| `T.nonzero()` | Output indices depend on content |

#### 4.2.5 N5: Unfavorable Estimated Cost

**Definition:** Cost analysis indicates ND is more expensive.

```
CONDITION N5:
  ND is UNFAVORABLE if:
    C_nd > C_bin × (1 + ε)

  where:
    C_nd  = estimated cost with mixed representation
    C_bin = estimated cost with binary representation
    ε     = tolerance margin (default: 0.10)
```

**Simplified cost formula:**

```
C_nd = C_initial_conversion + n_accesses × C_mixed_access
C_bin = n_accesses × C_binary_access

C_initial_conversion = 2k expensive operations (k = dimensions)
C_mixed_access ≈ 1 cheap operation (increment)
C_binary_access ≈ 2k expensive operations (if coords needed)
                ≈ 2k cheap operations (if only linear needed)
```

**Break-even point:**

```
C_nd = C_bin
2k + n × 1 = n × 2k
2k = n × (2k - 1)
n = 2k / (2k - 1)

For k = 3: n = 6/5 = 1.2 accesses
For k = 5: n = 10/9 = 1.1 accesses

Conclusion: With more than 2 accesses, ND is favorable if coords are needed.
```

### 4.3 Quick Decision Table

| Condition | Verification | Decision |
|-----------|--------------|----------|
| Shape all powers of 2 | Static | DO NOT activate ND |
| Single access without loop | Static | DO NOT activate ND |
| Dynamic shape without bounds | Static | DO NOT activate ND |
| Destroying operation present | Static | Boundary to binary |
| Estimated cost > threshold | Static | DO NOT activate ND |
| Loop with ≥2 iterations | Static | ND candidate |
| Shape with non-2 factors | Static | ND candidate |

### 4.4 Decision Diagram

```
                    ┌─────────────────┐
                    │  Analyze Shape  │
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │ All powers      │───YES───▶ DO NOT ACTIVATE ND
                    │    of 2?        │
                    └────────┬────────┘
                             │NO
                    ┌────────▼────────┐
                    │ Dynamic shape   │───YES───▶ Has bounds?
                    │  without bounds?│              │
                    └────────┬────────┘              │NO
                             │NO                     ▼
                             │              DO NOT ACTIVATE ND
                    ┌────────▼────────┐
                    │ Single access   │───YES───▶ DO NOT ACTIVATE ND
                    │  without loop?  │
                    └────────┬────────┘
                             │NO
                    ┌────────▼────────┐
                    │ Contains        │───YES───▶ BOUNDARY +
                    │  destroying op? │           HYBRID MODE
                    └────────┬────────┘
                             │NO
                    ┌────────▼────────┐
                    │ Cost_ND >       │───YES───▶ DO NOT ACTIVATE ND
                    │  Cost_bin×1.1?  │
                    └────────┬────────┘
                             │NO
                             ▼
                    ┌─────────────────┐
                    │   ACTIVATE ND   │
                    └─────────────────┘
```

---

## Section 5: MCP → Compiler Contract

### 5.1 Contract Principles

1. **MCP is advisory**: The MCP proposes, the compiler decides
2. **Transparency**: Every recommendation includes auditable justification
3. **Determinism**: Same inputs produce same outputs
4. **Fail-safe**: When uncertain, recommend binary

### 5.2 Formal Interface

```
┌─────────────────────────────────────────────────────────────────────┐
│                     MCP-COMPILER CONTRACT v0.1                       │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  INPUT (MCP receives from front-end):                               │
│  ────────────────────────────────────                               │
│  {                                                                   │
│    "operation_id": UUID,                                            │
│    "operation_ast": AST,                                            │
│    "shape_info": {                                                  │
│      "dims": [d₁, d₂, ..., dₖ] | "dynamic",                        │
│      "bounds": [b₁, b₂, ..., bₖ] | null,                           │
│      "known_factors": [[p₁, e₁], ...] | null                       │
│    },                                                                │
│    "access_pattern": {                                              │
│      "type": "sequential" | "strided" | "random" | "unknown",       │
│      "estimated_accesses": int | "unbounded",                       │
│      "in_loop": bool,                                               │
│      "loop_bounds": [int, ...] | null                              │
│    },                                                                │
│    "context_hints": [...] | null                                    │
│  }                                                                   │
│                                                                      │
│  OUTPUT (MCP delivers to compiler):                                 │
│  ──────────────────────────────────                                 │
│  {                                                                   │
│    "operation_id": UUID,                                            │
│    "recommendation": {                                              │
│      "activate_nd": bool,                                           │
│      "basis": "binary" | "mixed" | "hybrid",                        │
│      "mixed_radix_system": [d₁, d₂, ..., dₖ] | null,               │
│      "confidence": float ∈ [0, 1]                                   │
│    },                                                                │
│    "cost_estimate": {                                               │
│      "binary_cost": int,                                            │
│      "nd_cost": int,                                                │
│      "conversion_overhead": int,                                    │
│      "break_even_accesses": int                                     │
│    },                                                                │
│    "rejection_reason": RejectionCode | null,                        │
│    "justification": {                                               │
│      "primary_reason": ReasonCode,                                  │
│      "evidence": [string, ...],                                     │
│      "counter_arguments": [string, ...]                             │
│    },                                                                │
│    "trace_id": UUID  // For auditing                                │
│  }                                                                   │
│                                                                      │
│  REJECTION CODES (RejectionCode):                                   │
│  ────────────────────────────────                                   │
│  N1_SHAPE_INCOMPATIBLE     // All powers of 2                       │
│  N2_SINGLE_ACCESS          // Single access without loop            │
│  N3_DYNAMIC_UNBOUNDED      // Dynamic shape without bounds          │
│  N4_DESTRUCTIVE_OP         // Destroying operation                  │
│  N5_COST_UNFAVORABLE       // Unfavorable estimated cost            │
│  N6_ANALYSIS_TIMEOUT       // Analysis timeout                      │
│  N7_INSUFFICIENT_INFO      // Insufficient information              │
│                                                                      │
│  REASON CODES (ReasonCode):                                         │
│  ──────────────────────────                                         │
│  DIVISIBILITY              // Base divides naturally                │
│  PERIODICITY               // Exploitable periodic pattern          │
│  SYMMETRY                  // Dimensional symmetry                  │
│  SPARSITY                  // More compact representation           │
│  ALGEBRAIC_CLOSURE         // Operations closed in base             │
│  ITERATION_PATTERN         // Favorable iteration pattern           │
│  NO_ADVANTAGE              // No advantage detected                 │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 5.3 Contract Guarantees

#### MCP Guarantees to Compiler:

| Guarantee | Description | Verifiable |
|-----------|-------------|------------|
| G1: Completeness | Always returns response (never null) | Yes |
| G2: Determinism | f(x) = f(x) for all x | Yes |
| G3: Bounded timeout | Response in < T_max ms | Yes |
| G4: Justification | If activate_nd=true, justification not empty | Yes |
| G5: Honesty | If confidence > 0.5, counter_arguments present | Yes |
| G6: Consistency | rejection_reason ↔ activate_nd=false | Yes |

#### Compiler Guarantees to MCP:

| Guarantee | Description |
|-----------|-------------|
| C1: Valid input | Well-formed AST, consistent shape_info |
| C2: Complete context | All available information is provided |
| C3: Respect rejection | If rejection_reason ≠ null, do not force ND |

### 5.4 Interaction Protocol

```
NORMAL SEQUENCE:

  Compiler                           MCP
     │                                │
     │  ───── MCPRequest ──────▶      │
     │         (operation_ast,        │
     │          shape_info,           │
     │          access_pattern)       │
     │                                │
     │                         [Analysis]
     │                                │
     │  ◀───── MCPResponse ─────      │
     │         (recommendation,       │
     │          cost_estimate,        │
     │          justification)        │
     │                                │
  [Final decision]                    │
     │                                │
     │  ───── MCPAck ───────▶         │  (optional, for logging)
     │         (accepted: bool,       │
     │          override_reason)      │
     │                                │


TIMEOUT SEQUENCE:

  Compiler                           MCP
     │                                │
     │  ───── MCPRequest ──────▶      │
     │                                │
     │                         [Analysis...]
     │                                │
     │         (T_max reached)        │
     │                                │
     │  ◀───── MCPResponse ─────      │
     │         (activate_nd: false,   │
     │          rejection_reason:     │
     │            N6_ANALYSIS_TIMEOUT,│
     │          partial_result: ...)  │
     │                                │
```

### 5.5 Complete Interaction Example

```json
// REQUEST (Compiler → MCP)
{
  "operation_id": "op-7a3f",
  "operation_ast": {
    "type": "loop_nest",
    "body": {
      "type": "tensor_access",
      "tensor": "T",
      "indices": ["i", "j", "k"]
    }
  },
  "shape_info": {
    "dims": [2, 3, 6],
    "bounds": null,
    "known_factors": [[2, 1], [3, 1], [2, 1], [3, 1]]
  },
  "access_pattern": {
    "type": "sequential",
    "estimated_accesses": 36,
    "in_loop": true,
    "loop_bounds": [2, 3, 6]
  },
  "context_hints": []
}

// RESPONSE (MCP → Compiler)
{
  "operation_id": "op-7a3f",
  "recommendation": {
    "activate_nd": true,
    "basis": "mixed",
    "mixed_radix_system": [2, 3, 6],
    "confidence": 0.92
  },
  "cost_estimate": {
    "binary_cost": 144,
    "nd_cost": 36,
    "conversion_overhead": 6,
    "break_even_accesses": 2
  },
  "rejection_reason": null,
  "justification": {
    "primary_reason": "ITERATION_PATTERN",
    "evidence": [
      "Sequential iteration over 36 elements",
      "Shape (2,3,6) has non-power-of-2 factors",
      "Loop bounds match tensor dimensions exactly",
      "Experiment ND-E1 validates 100% reduction in expensive ops"
    ],
    "counter_arguments": [
      "Conversion overhead of 6 ops if starting from linear index",
      "Benefit only realized if coordinates are needed"
    ]
  },
  "trace_id": "trace-9b2c"
}
```

---

## Section 6: Activation Criteria

### 6.1 Activation Definition

> **ND Activation** is the compiler's decision to use mixed representation for an operation or code region, based on MCP recommendation and invariant validation.

### 6.2 Positive Criteria (All must be met)

```
CRITERION A1: Shape with non-2 factors
──────────────────────────────────────
  ∃j: dⱼ is not a power of 2

  Verification: Factorize each dimension, detect primes ≠ 2


CRITERION A2: Structured access pattern
───────────────────────────────────────
  access_pattern.type ∈ {"sequential", "strided"}
  ∧ access_pattern.in_loop = true

  Verification: Loop AST analysis


CRITERION A3: Access multiplicity
─────────────────────────────────
  access_pattern.estimated_accesses ≥ break_even_accesses

  where break_even_accesses = ⌈conversion_overhead / savings_per_access⌉

  Verification: Count accesses statically or use lower bound


CRITERION A4: Absence of destroying operations
──────────────────────────────────────────────
  ∀ op ∈ region: op ∉ DESTRUCTIVE_OPS

  where DESTRUCTIVE_OPS = {boolean_index, flatten, incompatible_reshape, ...}

  Verification: Scan region AST


CRITERION A5: Static or bounded shape
─────────────────────────────────────
  shape_info.dims ≠ "dynamic"
  ∨ shape_info.bounds ≠ null

  Verification: Type analysis or assertions
```

### 6.3 Activation Formula

```
ACTIVATE_ND(op) = A1(op) ∧ A2(op) ∧ A3(op) ∧ A4(op) ∧ A5(op)
                 ∧ ¬N1(op) ∧ ¬N2(op) ∧ ¬N3(op) ∧ ¬N4(op) ∧ ¬N5(op)

where:
  A1-A5 = positive criteria (must be met)
  N1-N5 = negative criteria (must NOT be met)
```

### 6.4 Precedence Table

When criteria conflict, apply this precedence:

| Priority | Criterion | Effect |
|----------|-----------|--------|
| 1 (highest) | N4: Destroying operation | Force boundary to binary |
| 2 | N3: Dynamic shape without bounds | Reject ND |
| 3 | N1: Shape all powers of 2 | Reject ND |
| 4 | N5: Unfavorable cost | Reject ND |
| 5 | N2: Single access | Reject ND |
| 6 (lowest) | A1-A5: Positive criteria | Activate ND if all met |

### 6.5 Confidence Levels

The MCP assigns confidence levels to its recommendations:

| Level | Range | Interpretation | Compiler Action |
|-------|-------|----------------|-----------------|
| High | [0.8, 1.0] | Strong evidence | Accept recommendation |
| Medium | [0.5, 0.8) | Partial evidence | Accept with logging |
| Low | [0.3, 0.5) | Weak evidence | Manual review |
| Minimal | [0.0, 0.3) | No evidence | Reject, use binary |

### 6.6 Compiler Policies

The compiler can configure its acceptance policy:

```
CONSERVATIVE POLICY (default):
  Accept if confidence ≥ 0.7
  Requires A1 ∧ A2 ∧ A3 ∧ A4 ∧ A5
  Cost margin ε = 0.20 (20% tolerance)

BALANCED POLICY:
  Accept if confidence ≥ 0.5
  Requires A1 ∧ A3 ∧ (A2 ∨ A4)
  Cost margin ε = 0.10 (10% tolerance)

AGGRESSIVE POLICY:
  Accept if confidence ≥ 0.3
  Requires A1 ∧ A3
  Cost margin ε = 0.05 (5% tolerance)

EXPERIMENTAL POLICY:
  Accept whenever confidence > 0
  No additional requirements
  Mandatory logging for post-hoc analysis
```

### 6.7 Criteria Evaluation Example

```
OPERATION: Iteration over tensor T of shape (2, 3, 6)

POSITIVE CRITERIA EVALUATION:
┌──────┬─────────────────────────────────────────────┬────────┐
│ Crit │ Evaluation                                  │ Result │
├──────┼─────────────────────────────────────────────┼────────┤
│ A1   │ dims = [2, 3, 6]                            │   ✓    │
│      │ 3 is not a power of 2                       │        │
│      │ 6 = 2×3, contains factor 3                  │        │
├──────┼─────────────────────────────────────────────┼────────┤
│ A2   │ access_pattern.type = "sequential"          │   ✓    │
│      │ access_pattern.in_loop = true               │        │
├──────┼─────────────────────────────────────────────┼────────┤
│ A3   │ estimated_accesses = 36                     │   ✓    │
│      │ break_even_accesses = 2                     │        │
│      │ 36 ≥ 2                                      │        │
├──────┼─────────────────────────────────────────────┼────────┤
│ A4   │ No boolean_index, flatten, etc.             │   ✓    │
├──────┼─────────────────────────────────────────────┼────────┤
│ A5   │ dims = [2, 3, 6] (static)                   │   ✓    │
└──────┴─────────────────────────────────────────────┴────────┘

NEGATIVE CRITERIA EVALUATION:
┌──────┬─────────────────────────────────────────────┬────────┐
│ Crit │ Evaluation                                  │ Result │
├──────┼─────────────────────────────────────────────┼────────┤
│ N1   │ 3 is not power of 2 → shape compatible      │   ✗    │
├──────┼─────────────────────────────────────────────┼────────┤
│ N2   │ In loop → not single access                 │   ✗    │
├──────┼─────────────────────────────────────────────┼────────┤
│ N3   │ Static shape → does not apply               │   ✗    │
├──────┼─────────────────────────────────────────────┼────────┤
│ N4   │ No destroying operations                    │   ✗    │
├──────┼─────────────────────────────────────────────┼────────┤
│ N5   │ nd_cost (36) < binary_cost (144) × 1.1     │   ✗    │
└──────┴─────────────────────────────────────────────┴────────┘

FINAL DECISION:
  ACTIVATE_ND = (A1∧A2∧A3∧A4∧A5) ∧ ¬(N1∨N2∨N3∨N4∨N5)
              = (✓∧✓∧✓∧✓∧✓) ∧ ¬(✗∨✗∨✗∨✗∨✗)
              = true ∧ ¬false
              = true

  → ACTIVATE ND with mixed representation (2, 3, 6)
```

---

## Section 7: Compiler Invariants

### 7.1 Fundamental Principle

> **ND is an optional optimization that cannot alter program semantics.**
> The compiler must guarantee that activating or deactivating ND produces
> identical results. ND is ignorable, deterministic, and semantically neutral.

### 7.2 Formal Invariants

#### Invariant I1: Semantic Neutrality

```
INVARIANT I1 (Semantic Neutrality):
───────────────────────────────────

∀ program P, ∀ input I:
  eval(compile(P, nd=true), I) = eval(compile(P, nd=false), I)

Definition:
  The observable result of a program compiled with ND activated
  is identical to the result of the same program compiled without ND.

Consequences:
  - ND cannot change computed values
  - ND cannot change order of side effects
  - ND cannot change thrown exceptions
  - ND cannot change termination (if P terminates, P_nd terminates with same result)

Verification:
  - Testing: same tests pass with nd=true and nd=false
  - Formal: bisimulation between generated code
```

#### Invariant I2: Ignorability

```
INVARIANT I2 (Ignorability):
────────────────────────────

∀ recommendation R from MCP:
  The compiler may reject R without violating correctness.

Definition:
  ND is always optional. The compiler may:
  - Ignore all MCP recommendations
  - Ignore recommendations selectively
  - Deactivate ND completely

Consequences:
  - No operation REQUIRES ND to be correct
  - Default mode (binary) is always valid
  - No compilation error depends on ND

Formalization:
  Let R = MCP(op) be the recommendation for operation op.
  Let C_nd = compile(op, R) be the code with ND.
  Let C_bin = compile(op, binary) be the code without ND.

  Then:
    semantics(C_nd) = semantics(C_bin)
```

#### Invariant I3: Determinism

```
INVARIANT I3 (Determinism):
───────────────────────────

∀ input X to MCP:
  MCP(X) = MCP(X)  (idempotence)

∀ sequence of inputs X₁, X₂, ..., Xₙ:
  MCP applied in any order produces same individual recommendations.

Definition:
  The MCP is a pure function. It has no mutable internal state,
  does not depend on time, does not use randomness.

Consequences:
  - Repeated compilations produce same code
  - Analysis is reproducible
  - Traces are verifiable

Prohibitions:
  - No random() in decisions
  - No timestamps in heuristics
  - No mutable global state
  - No dependency on analysis order of independent operations
```

#### Invariant I4: Index Correspondence

```
INVARIANT I4 (Index Correspondence):
────────────────────────────────────

∀ tensor T of shape S = (d₁, ..., dₖ):
∀ valid coordinates (i₁, ..., iₖ):
∀ linear index n:

  If (i₁, ..., iₖ) corresponds to n in row-major linearization,
  then:
    T_nd[i₁, ..., iₖ] accesses the same element as T_bin[n]

Definition:
  Mixed representation must be isomorphic to binary representation.
  Every access in mixed system must correspond exactly to the same
  memory element as the equivalent access in binary system.

Formalization:
  Let φ: R_mix → N be the linearization function.
  Let ψ: N → R_mix be the decoding function.

  Then:
    φ(ψ(n)) = n           ∀ n ∈ [0, |T| - 1]
    ψ(φ(c)) = c           ∀ valid c ∈ R_mix

  And for accesses:
    memory_address(T, φ(c)) = memory_address(T, n)
    when φ(c) = n
```

#### Invariant I5: Overhead Bound

```
INVARIANT I5 (Overhead Bound):
──────────────────────────────

∀ operation op where ND activates:
  overhead_nd(op) ≤ ε × cost_bin(op) + C_fixed

  where:
    ε = allowed overhead margin (configurable, default 0.1)
    C_fixed = fixed setup cost (known constant)

Definition:
  ND cannot degrade performance beyond a known margin.
  If estimated overhead exceeds threshold, ND does not activate.

Consequences:
  - ND never drastically worsens performance
  - Worst case is quantifiable
  - Performance regression is bounded

Verification:
  - Cost analysis before activation
  - Post-compilation benchmark (optional)
```

#### Invariant I6: Zone Consistency

```
INVARIANT I6 (Zone Consistency):
────────────────────────────────

∀ point p in the program:
  repr(p) ∈ {R_mix, R_bin}  (exactly one representation)

∀ zone Z:
  ∀ p, q ∈ Z: repr(p) = repr(q)  (internal homogeneity)

∀ boundary B between zones Z₁ and Z₂:
  ∃ explicit conversion at B

Definition:
  At any program point, tensor indices have exactly one
  representation. There are no ambiguous states.
  Transitions between representations are explicit.

Consequences:
  - No "partially converted indices"
  - Every boundary has known cost
  - Representation flow is traceable
```

### 7.3 Safety Invariants

```
INVARIANT S1 (No Out-of-Bounds Access):
───────────────────────────────────────

∀ index i generated by ND:
  0 ≤ i < size(T)

Definition:
  ND cannot generate indices that access outside the tensor.
  Mixed representation must respect each dimension's range.

Verification:
  - Range check on digits: 0 ≤ digitⱼ < dⱼ
  - Linearization check: 0 ≤ φ(digits) < ∏dⱼ


INVARIANT S2 (No Index Arithmetic Overflow):
────────────────────────────────────────────

∀ arithmetic operation on mixed indices:
  Result is within representable range.

Definition:
  Increment, carry propagation, etc. operations cannot
  produce undetected overflow.

Overflow handling:
  - Increment beyond tensor: return "end of iteration"
  - Decrement beyond zero: error or saturate to zero
```

### 7.4 Derived Properties

From the above invariants, the following properties are derived:

```
PROPERTY D1: ND is a Pure Optimization
──────────────────────────────────────
  From I1 (neutrality) + I2 (ignorability):

  ND only affects performance, never correctness.
  Deactivating ND globally is always safe.


PROPERTY D2: Reproducible Compilation
─────────────────────────────────────
  From I3 (determinism):

  Given same source and same configuration,
  generated code is identical byte by byte.


PROPERTY D3: Invariant Testing
──────────────────────────────
  From I1 + D1:

  Every test that passes with ND deactivated must pass with ND activated.
  (Contrapositive: if a test fails only with ND, there is a bug in ND.)


PROPERTY D4: Safe Fallback
──────────────────────────
  From I2 + I5:

  Given any doubt, uncertainty, or timeout,
  the compiler can use binary without semantic penalty.
```

### 7.5 Verification Matrix

| Invariant | Static Verification | Dynamic Verification | Testing |
|-----------|---------------------|---------------------|---------|
| I1: Neutrality | IR bisimulation | Output comparison | ✓ |
| I2: Ignorability | By construction | N/A | ✓ |
| I3: Determinism | Purity analysis | Output hash | ✓ |
| I4: Correspondence | Isomorphism proof | Access verification | ✓ |
| I5: Bound | Cost model | Benchmark | ✓ |
| I6: Consistency | Flow analysis | Instrumentation | ✓ |
| S1: Bounds | Range analysis | Bounds checking | ✓ |
| S2: Overflow | Range analysis | Runtime checks (debug) | ✓ |

### 7.6 Verification Contract

```
┌─────────────────────────────────────────────────────────────────────┐
│              INVARIANT VERIFICATION CONTRACT                         │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  BEFORE RELEASE:                                                    │
│  ────────────────                                                   │
│  □ I1 verified: complete test suite passes with nd=true and nd=false│
│  □ I3 verified: repeated compilation produces same hash            │
│  □ I4 verified: index correspondence tests pass                    │
│  □ S1 verified: no out-of-bounds accesses in tests                 │
│                                                                      │
│  ON EACH COMPILATION:                                               │
│  ────────────────────                                               │
│  □ I2 guaranteed: fallback to binary always available              │
│  □ I5 verified: cost model evaluated before activation             │
│  □ I6 verified: representation flow analysis                       │
│                                                                      │
│  IN DEBUG MODE:                                                     │
│  ──────────────                                                     │
│  □ S1 runtime: bounds checking active                              │
│  □ S2 runtime: overflow checking active                            │
│  □ I4 runtime: correspondence verification on each access          │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 7.7 Violation and Detection Example

```
SCENARIO: Hypothetical bug where ND generates incorrect index

CODE:
  T = Tensor(shape=(2, 3, 6))
  for i, j, k in iterate_nd(T):
      result += T[i, j, k]

BUG: The iterate_nd function has an off-by-one in carry propagation.
     At iteration 18, it generates (1, 0, 1) instead of (1, 0, 0).

DETECTION BY INVARIANTS:

  I1 (Neutrality):
    → Test fails: result with nd=true ≠ result with nd=false
    → Detected in CI

  I4 (Correspondence):
    → φ(1, 0, 1) = 19, but iteration 18 should access index 18
    → Detected by correspondence test

  S1 (Bounds):
    → If the bug generated (2, 0, 0), it would access outside tensor
    → Detected by bounds checking in debug mode

RESOLUTION:
  The fastest invariant to detect is I1 (semantic neutrality)
  because any result difference triggers the test.
```

### 7.8 Guarantee Summary

```
┌─────────────────────────────────────────────────────────────────────┐
│                     ND GUARANTEES TO COMPILER                        │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  1. IGNORABLE                                                       │
│     The compiler can reject any ND recommendation.                  │
│     No code requires ND to be correct.                              │
│                                                                      │
│  2. DETERMINISTIC                                                   │
│     Same inputs → same outputs. No randomness, no state.            │
│     Repeated compilations are identical.                            │
│                                                                      │
│  3. SEMANTICALLY NEUTRAL                                            │
│     ND does not change program meaning.                             │
│     Only affects performance, never correctness.                    │
│                                                                      │
│  4. BOUNDED                                                         │
│     ND overhead is limited by configuration.                        │
│     Worst case is known and acceptable.                             │
│                                                                      │
│  5. VERIFIABLE                                                      │
│     All invariants are checkable.                                   │
│     Testing, static analysis, and runtime verification available.  │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Section 8: Limitations, Risks, and Future Work

### 8.1 Explicit Limitations of ND v0.1

#### 8.1.1 Scope Limitations

| Limitation | Description | Implication |
|------------|-------------|-------------|
| **Tensor indexing only** | ND v0.1 does not address general arithmetic, floating-point operations, or symbolic computation | Application domain is narrow |
| **Static or bounded shapes only** | Completely dynamic shapes are not supported | Excludes cases where shape is known only at runtime without bounds |
| **Structured patterns only** | Random accesses, scatter/gather, boolean indexing are out of scope | Most "irregular" operations do not benefit |
| **Factors 2, 3, and 6 only** | v0.1 does not generalize to other primes (5, 7, etc.) | Theory is extensible but not validated |

#### 8.1.2 Technical Limitations

```
L1: No compiler implementation
──────────────────────────────
  ND v0.1 is a conceptual design. No compiler exists that implements
  the MCP protocol or code generation with mixed representation.

  Status: Only instrumented Python experiment (ND-E1).


L2: No validation on real hardware
──────────────────────────────────
  Cost metrics assume a simplified model where division/modulo
  are "expensive" and addition/multiplication are "cheap".

  Not measured on:
  - Specific CPUs (x86, ARM, RISC-V)
  - GPUs
  - Tensor accelerators (TPU, etc.)

  Real cost ratios may differ from model.


L3: No cache effect analysis
────────────────────────────
  Cost model counts arithmetic operations but ignores:
  - Cache locality
  - Prefetching
  - Memory alignment
  - Branch prediction effects

  These factors may dominate real performance.


L4: No integration with existing frameworks
───────────────────────────────────────────
  Not studied how ND would interact with:
  - NumPy, PyTorch, TensorFlow
  - LLVM, GCC
  - Existing languages (Python, Rust, Julia)

  Integration may be non-trivial or impossible.
```

#### 8.1.3 Conceptual Limitations

```
L5: Central hypothesis not generalized
──────────────────────────────────────
  ND-E1 validates ONE case: sequential iteration over tensor (2,3,6).

  Not validated for:
  - Other shapes
  - Other access patterns
  - Operation combinations
  - High-rank tensors (k > 5)


L6: MCP is heuristic, not optimal
─────────────────────────────────
  The MCP proposes based on rules derived from manual analysis.
  No guarantee that rules capture all beneficial cases
  or reject all detrimental cases.

  The confidence score is not a calibrated probability.


L7: Complexity trade-off not quantified
───────────────────────────────────────
  ND adds complexity to the compiler. Not evaluated whether benefit
  justifies this complexity versus simpler alternatives
  (e.g., strength reduction, standard loop unrolling).
```

### 8.2 Unvalidated Assumptions

| # | Assumption | Status | Risk if False |
|---|------------|--------|---------------|
| S1 | Division and modulo by non-power-of-2 are significantly more expensive than by power of 2 | Plausible, not measured on specific hardware | ND benefit disappears |
| S2 | Overhead of maintaining dual representation is less than repeated decoding cost | Theoretically derived, not measured | ND could be counterproductive |
| S3 | Structured access patterns are common in real code | Assumed, not empirically studied | ND would rarely apply |
| S4 | Static shape analysis is feasible in real languages | Assumed | Would require extensive type annotations |
| S5 | MCP can execute in acceptable compile time | Assumed | Compilation could be too slow |
| S6 | Shapes with non-2 factors are common in real applications | Assumed | ND would apply only to artificial cases |

### 8.3 Technical Risks

#### 8.3.1 Viability Risks

```
RISK R1: Practical Irrelevance
──────────────────────────────
Probability: Medium
Impact: High

Description:
  Theoretical benefit of ND may not translate to measurable
  improvements in real applications due to:
  - Dominance of other bottlenecks (memory, I/O)
  - Existing compiler optimizations achieving the same
  - Rarity of access patterns that ND optimizes

Mitigation:
  - Identify real candidate applications before implementing
  - Measure baseline in existing applications
  - Define minimum success criterion (e.g., ≥5% improvement in real case)


RISK R2: Implementation Complexity
──────────────────────────────────
Probability: High
Impact: Medium

Description:
  Implementing ND in a real compiler may require:
  - Deep modifications to IR
  - New analysis passes
  - Integration with existing type systems
  - Ongoing maintenance

  Implementation cost may exceed benefit.

Mitigation:
  - Start with standalone prototype, not integrated
  - Evaluate cost/benefit before full integration
  - Consider implementation as optional plugin


RISK R3: Interaction with Other Optimizations
─────────────────────────────────────────────
Probability: Medium
Impact: Medium

Description:
  ND could interfere with existing optimizations:
  - Vectorization (SIMD)
  - Loop tiling
  - Polyhedral transformations
  - Auto-vectorization

  Interaction may be negative or unpredictable.

Mitigation:
  - Study interaction before combining
  - Define optimization application order
  - Allow selective deactivation
```

#### 8.3.2 Correctness Risks

```
RISK R4: Bugs in Carry Logic
────────────────────────────
Probability: Medium
Impact: High

Description:
  Carry propagation in mixed-base arithmetic is subtle.
  Off-by-one or edge condition errors could cause
  silent incorrect accesses.

Mitigation:
  - Exhaustive testing of edge cases
  - Formal verification of carry algorithms
  - Mandatory bounds checking in debug mode


RISK R5: Invariant Violation in Edge Cases
──────────────────────────────────────────
Probability: Low
Impact: High

Description:
  Unconsidered cases could violate I1 (semantic neutrality):
  - Integer overflow
  - Degenerate shapes (size-1 dimensions)
  - Empty tensors

Mitigation:
  - Enumerate and test edge cases explicitly
  - Reject degenerate cases in MCP
```

### 8.4 Future Work

#### 8.4.1 Theoretical Research Lines

```
T1: Complete Mathematical Formalization
───────────────────────────────────────
Objective:
  Develop a formal theory of mixed-radix number systems
  applied to tensor indexing.

Open questions:
  - Is there a general theorem characterizing when mixed
    representation is advantageous?
  - What is the computational complexity of deciding optimal activation?
  - Is there a canonical representation for arbitrary shapes?

Status: Not started.


T2: MCP Complexity Analysis
───────────────────────────
Objective:
  Characterize computational complexity of MCP analysis.

Open questions:
  - Is access pattern analysis decidable in polynomial time?
  - What approximations are needed for dynamic shapes?

Status: Not started.


T3: Extension to Other Primes
─────────────────────────────
Objective:
  Generalize v0.1 theory (only 2, 3, 6) to arbitrary primes.

Open questions:
  - Do benefits hold for factors like 5, 7, 11?
  - Is there a practical limit on distinct factor count?

Status: Not started.
```

#### 8.4.2 Compiler Research Lines

```
C1: Code Generation Prototype
─────────────────────────────
Objective:
  Implement a minimal code generator that produces executable
  code with mixed representation.

Deliverable:
  - Toy compiler for a tensor sublanguage
  - Benchmark against binary baseline

Prerequisite: Validation of assumptions S1, S2.
Status: Not started.


C2: LLVM/MLIR Integration
─────────────────────────
Objective:
  Explore if ND can be implemented as an LLVM pass or
  MLIR dialect.

Open questions:
  - Can LLVM IR represent mixed indices?
  - Does MLIR have suitable abstractions for this analysis?

Prerequisite: C1.
Status: Not started.


C3: Vectorization Interaction Analysis
──────────────────────────────────────
Objective:
  Study if ND is compatible with SIMD vectorization.

Open questions:
  - Does mixed representation prevent vectorization?
  - Can a variant be designed that preserves vectorization?

Status: Not started.
```

#### 8.4.3 Experimental Research Lines

```
E1: Assumption S1 Validation (Division Cost)
────────────────────────────────────────────
Objective:
  Measure real cost of division/modulo vs shift on specific hardware.

Method:
  - Microbenchmarks on x86-64, ARM64
  - Measure latency and throughput of div vs shift
  - Consider pipelining effects

Deliverable:
  - Cost table by architecture
  - Validation or refutation of S1

Status: Not started.


E2: Experiment ND-E2 (Boundary Amortization)
────────────────────────────────────────────
Objective:
  Validate that conversion cost is amortized in real cases.

Method:
  - Extend ND-E1 with explicit boundaries
  - Measure real vs theoretical break-even point

Prerequisite: E1.
Status: Not started.


E3: Non-Binary Shape Frequency Study
────────────────────────────────────
Objective:
  Determine how common shapes with non-2 factors are
  in real code.

Method:
  - Static analysis of open source repositories
  - NumPy/PyTorch instrumentation to collect shapes

Deliverable:
  - Shape distribution in real code
  - ND applicability estimate

Status: Not started.


E4: Real Application Benchmark
──────────────────────────────
Objective:
  Measure ND impact on a selected real application.

Prerequisites: C1, E1, E3.
Status: Not started.
```

### 8.5 Continuation Criteria

ND should continue development only if the following criteria are met:

```
MINIMUM CRITERIA FOR v0.2:
──────────────────────────
□ E1 confirms S1 is valid (div >> shift on real hardware)
□ E3 shows ≥10% of shapes in real code have non-2 factors
□ No simpler alternative is identified that achieves the same

If any criterion fails, ND must:
  - Document the learning
  - Archive the project
  - Not continue development
```

### 8.6 Status Statement

```
┌─────────────────────────────────────────────────────────────────────┐
│                      ND v0.1 STATUS                                  │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Classification:  CONCEPTUAL PROPOSAL                               │
│  Maturity:        PRE-ALPHA (design only, no implementation)        │
│  Validation:      ONE experiment (ND-E1), limited scope              │
│                                                                      │
│  ND v0.1 is a working hypothesis, not a proven solution.            │
│                                                                      │
│  Next milestone:  Assumption validation (E1, E3)                    │
│  Decision:        Continue or archive based on results              │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Completed Sections Summary

| Section | Content | Status |
|---------|---------|--------|
| Section 1 | Abstract | ✓ Complete |
| Section 2 | Motivation and Delimitation | ✓ Complete |
| Section 3 | Case ND-E1 (Empirical validation) | ✓ Complete |
| Section 4 | Non-Activation Criteria | ✓ Complete |
| Section 5 | MCP → Compiler Contract | ✓ Complete |
| Section 6 | Activation Criteria | ✓ Complete |
| Section 7 | Compiler Invariants | ✓ Complete |
| Section 8 | Limitations, Risks, and Future Work | ✓ Complete |

---

## Appendices

| Appendix | Content | Location |
|----------|---------|----------|
| Appendix A | ND-E1 Experiment Code | `experiment_001_tensor_indexing.py` |

---

## Document Version Control

| Version | Date | Changes |
|---------|------|---------|
| v0.1-draft | 2026-01 | Initial complete document |
