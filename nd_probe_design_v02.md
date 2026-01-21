# nd-probe: Design v0.2

**Purpose:** Detect patterns in real Python code where ND would be activable according to criteria A1–A5 and N1–N5 defined in v0.1.

**Does NOT:**
- Optimize code
- Generate code
- Use LLVM
- Add new criteria
- Extend the domain

**Constraint:** Implementable in <500 lines of Python.

---

## 1. Executable Design

### 1.1 Interface

```
nd-probe <target> [options]

ARGUMENTS:
  <target>           .py file or directory to analyze

OPTIONS:
  --output, -o       Output file (default: stdout)
  --format, -f       Format: json | csv (default: json)
  --verbose, -v      Show progress
  --min-accesses N   Minimum accesses to report (default: 2)

EXAMPLES:
  nd-probe script.py
  nd-probe ./src --output report.json
  nd-probe model.py -f csv -o shapes.csv
```

### 1.2 Inputs

```
PRIMARY INPUT: Python source code (.py)

ANALYSIS:
  - Parsing with ast.parse() (stdlib, no dependencies)
  - Extraction of:
    1. Calls to numpy/torch that create tensors with explicit shape
    2. Loops that iterate over ranges related to shapes
    3. Tensor accesses with structured indices

DOES NOT ANALYZE:
  - Compiled code (.pyc, .so)
  - Dynamic shapes without visible bounds
  - Code outside Python (C extensions, etc.)
```

### 1.3 Outputs

```
OUTPUT: Report of detected patterns

STRUCTURE (JSON):
{
  "metadata": {
    "version": "0.2",
    "timestamp": "ISO-8601",
    "target": "path/to/target",
    "files_analyzed": 10,
    "lines_analyzed": 1500
  },
  "summary": {
    "total_shapes_detected": 25,
    "nd_activable": 8,
    "nd_rejected": 17,
    "activation_rate": 0.32
  },
  "patterns": [
    { ... pattern object ... }
  ],
  "verdict": "CONTINUE" | "INCONCLUSIVE" | "ARCHIVE"
}
```

---

## 2. Detection Algorithm

### 2.1 Pipeline

```
┌─────────────────────────────────────────────────────────────────────┐
│                      nd-probe PIPELINE                              │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  [1. FILE DISCOVERY]                                                │
│       │                                                              │
│       │  Glob *.py in target                                        │
│       ▼                                                              │
│  [2. AST PARSING]                                                   │
│       │                                                              │
│       │  ast.parse() each file                                      │
│       ▼                                                              │
│  [3. SHAPE EXTRACTION]                                              │
│       │                                                              │
│       │  Detect shapes in calls to np.zeros, torch.tensor, etc.     │
│       ▼                                                              │
│  [4. LOOP ANALYSIS]                                                 │
│       │                                                              │
│       │  Identify loops that iterate over dimensions                │
│       ▼                                                              │
│  [5. ACCESS PATTERN DETECTION]                                      │
│       │                                                              │
│       │  Extract access patterns T[i,j,k] within loops              │
│       ▼                                                              │
│  [6. CRITERIA EVALUATION]                                           │
│       │                                                              │
│       │  Evaluate A1-A5, N1-N5 for each pattern                     │
│       ▼                                                              │
│  [7. AGGREGATION]                                                   │
│       │                                                              │
│       │  Calculate global metrics                                   │
│       ▼                                                              │
│  [8. VERDICT]                                                       │
│       │                                                              │
│       │  Determine CONTINUE / INCONCLUSIVE / ARCHIVE                │
│       ▼                                                              │
│  [OUTPUT]                                                           │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 2.2 Step 3: Shape Extraction

```python
# Patterns to detect in AST:

SHAPE_PATTERNS = [
    # NumPy
    "np.zeros(shape)",
    "np.ones(shape)",
    "np.empty(shape)",
    "np.ndarray(shape)",
    "np.reshape(tensor, shape)",
    "tensor.reshape(shape)",

    # PyTorch
    "torch.zeros(shape)",
    "torch.ones(shape)",
    "torch.empty(shape)",
    "torch.tensor(...).reshape(shape)",
    "tensor.view(shape)",

    # Type annotations
    "Tensor[d1, d2, d3]",
    "NDArray[shape]"
]

EXTRACTION:
  For each matching call:
    1. Extract shape arguments
    2. If literals → known shape
    3. If variables → search for assignment
    4. If not resolvable → mark as "dynamic"
```

### 2.3 Step 4: Loop Analysis

```python
# Detect loops over ranges

LOOP_PATTERNS = [
    "for i in range(n)",
    "for i in range(len(T))",
    "for i in range(T.shape[0])",
    "for i, j, k in itertools.product(range(a), range(b), range(c))"
]

EXTRACTION:
  For each loop:
    1. Identify iteration variable
    2. Extract range bounds
    3. If bounds match known tensor dimension → link
    4. Count nesting levels
```

### 2.4 Step 5: Access Pattern Detection

```python
# Detect tensor accesses

ACCESS_PATTERNS = [
    "T[i]",
    "T[i, j]",
    "T[i, j, k]",
    "T[i, :, k]",
    "T[i:j, k]"
]

CLASSIFICATION:
  - SEQUENTIAL: index is loop variable, increment +1
  - STRIDED: index is loop variable with constant stride
  - SLICE: use of : or range
  - RANDOM: unpredictable index
  - DESTRUCTIVE: boolean indexing, fancy indexing
```

### 2.5 Step 6: Criteria Evaluation

```
For each detected pattern (shape, loop, access):

EVALUATE POSITIVE CRITERIA:
┌──────┬─────────────────────────────────────────────────┬───────────┐
│ Crit │ Condition                                        │ Evaluation│
├──────┼─────────────────────────────────────────────────┼───────────┤
│ A1   │ ∃ dⱼ that is not a power of 2                   │ factorize │
│ A2   │ access_type ∈ {SEQUENTIAL, STRIDED, SLICE}      │ pattern   │
│ A3   │ estimated_accesses ≥ 2                          │ loop bound│
│ A4   │ access_type ≠ DESTRUCTIVE                       │ pattern   │
│ A5   │ shape is literal or variable with known value   │ resolution│
└──────┴─────────────────────────────────────────────────┴───────────┘

EVALUATE NEGATIVE CRITERIA:
┌──────┬─────────────────────────────────────────────────┬───────────┐
│ Crit │ Condition                                        │ Evaluation│
├──────┼─────────────────────────────────────────────────┼───────────┤
│ N1   │ ∀ dⱼ is power of 2                              │ factorize │
│ N2   │ single access (not in loop or loop bound = 1)  │ context   │
│ N3   │ dynamic shape without visible bounds            │ resolution│
│ N4   │ access_type = DESTRUCTIVE                       │ pattern   │
│ N5   │ (not evaluable without real cost, assume false)│ skip      │
└──────┴─────────────────────────────────────────────────┴───────────┘

DECISION:
  nd_activable = (A1 ∧ A2 ∧ A3 ∧ A4 ∧ A5) ∧ ¬(N1 ∨ N2 ∨ N3 ∨ N4)
```

---

## 3. Metrics to Collect

### 3.1 Per-File Metrics

| Metric | Type | Description |
|--------|------|-------------|
| `file_path` | string | File path |
| `lines_of_code` | int | Total lines |
| `shapes_detected` | int | Extracted shapes |
| `loops_detected` | int | Relevant loops |
| `accesses_detected` | int | Tensor accesses |

### 3.2 Per-Pattern Metrics

| Metric | Type | Description |
|--------|------|-------------|
| `pattern_id` | string | Unique identifier |
| `file` | string | File where found |
| `line` | int | Code line |
| `shape` | int[] \| "dynamic" | Detected shape |
| `shape_source` | string | How shape was determined |
| `dimensions` | int | Number of dimensions |
| `factors` | dict | Factorization of each dimension |
| `has_non_power_of_2` | bool | Has non-2 factor? |
| `access_type` | enum | SEQUENTIAL\|STRIDED\|SLICE\|RANDOM\|DESTRUCTIVE |
| `loop_depth` | int | Nesting levels |
| `estimated_accesses` | int \| "unknown" | Estimated accesses |
| `criteria_passed` | string[] | List of A1-A5 that pass |
| `criteria_failed` | string[] | List of N1-N5 that apply |
| `nd_activable` | bool | Final result |
| `rejection_reason` | string \| null | Why not activated |

### 3.3 Global Metrics

| Metric | Type | Description |
|--------|------|-------------|
| `total_files` | int | Files analyzed |
| `total_lines` | int | Lines analyzed |
| `total_shapes` | int | Shapes detected |
| `shapes_static` | int | Statically resolved shapes |
| `shapes_dynamic` | int | Unresolved shapes |
| `total_patterns` | int | Access patterns |
| `nd_activable_count` | int | Patterns where ND would apply |
| `nd_rejected_count` | int | Rejected patterns |
| `activation_rate` | float | nd_activable / total_patterns |
| `non_power_of_2_rate` | float | shapes with non-2 factor / total |

### 3.4 Rejection Distribution

| Metric | Type | Description |
|--------|------|-------------|
| `rejected_by_N1` | int | Rejections for all-power-of-2 shape |
| `rejected_by_N2` | int | Rejections for single access |
| `rejected_by_N3` | int | Rejections for dynamic shape |
| `rejected_by_N4` | int | Rejections for destructive operation |

---

## 4. Output Example

### 4.1 JSON Output

```json
{
  "metadata": {
    "version": "0.2",
    "timestamp": "2026-01-21T15:30:00Z",
    "target": "./ml_project/models",
    "files_analyzed": 12,
    "lines_analyzed": 3420
  },
  "summary": {
    "total_shapes": 45,
    "shapes_static": 38,
    "shapes_dynamic": 7,
    "total_patterns": 32,
    "nd_activable_count": 11,
    "nd_rejected_count": 21,
    "activation_rate": 0.344,
    "non_power_of_2_rate": 0.289,
    "rejection_distribution": {
      "N1_all_power_of_2": 14,
      "N2_single_access": 3,
      "N3_dynamic_shape": 4,
      "N4_destructive_op": 0
    }
  },
  "patterns": [
    {
      "pattern_id": "P001",
      "file": "models/transformer.py",
      "line": 142,
      "shape": [8, 12, 64],
      "shape_source": "literal",
      "dimensions": 3,
      "factors": {
        "d0": {"value": 8, "factorization": "2^3", "is_power_of_2": true},
        "d1": {"value": 12, "factorization": "2^2 * 3", "is_power_of_2": false},
        "d2": {"value": 64, "factorization": "2^6", "is_power_of_2": true}
      },
      "has_non_power_of_2": true,
      "access_type": "SEQUENTIAL",
      "loop_depth": 2,
      "estimated_accesses": 96,
      "criteria_passed": ["A1", "A2", "A3", "A4", "A5"],
      "criteria_failed": [],
      "nd_activable": true,
      "rejection_reason": null
    },
    {
      "pattern_id": "P002",
      "file": "models/cnn.py",
      "line": 78,
      "shape": [32, 32, 3],
      "shape_source": "literal",
      "dimensions": 3,
      "factors": {
        "d0": {"value": 32, "factorization": "2^5", "is_power_of_2": true},
        "d1": {"value": 32, "factorization": "2^5", "is_power_of_2": true},
        "d2": {"value": 3, "factorization": "3", "is_power_of_2": false}
      },
      "has_non_power_of_2": true,
      "access_type": "SEQUENTIAL",
      "loop_depth": 3,
      "estimated_accesses": 3072,
      "criteria_passed": ["A1", "A2", "A3", "A4", "A5"],
      "criteria_failed": [],
      "nd_activable": true,
      "rejection_reason": null
    },
    {
      "pattern_id": "P003",
      "file": "models/vae.py",
      "line": 203,
      "shape": [128, 256],
      "shape_source": "literal",
      "dimensions": 2,
      "factors": {
        "d0": {"value": 128, "factorization": "2^7", "is_power_of_2": true},
        "d1": {"value": 256, "factorization": "2^8", "is_power_of_2": true}
      },
      "has_non_power_of_2": false,
      "access_type": "SEQUENTIAL",
      "loop_depth": 2,
      "estimated_accesses": 32768,
      "criteria_passed": ["A2", "A3", "A4", "A5"],
      "criteria_failed": ["N1"],
      "nd_activable": false,
      "rejection_reason": "N1: all dimensions are powers of 2"
    },
    {
      "pattern_id": "P004",
      "file": "models/attention.py",
      "line": 89,
      "shape": "dynamic",
      "shape_source": "runtime_variable",
      "dimensions": null,
      "factors": null,
      "has_non_power_of_2": null,
      "access_type": "SEQUENTIAL",
      "loop_depth": 1,
      "estimated_accesses": "unknown",
      "criteria_passed": ["A2", "A4"],
      "criteria_failed": ["N3"],
      "nd_activable": false,
      "rejection_reason": "N3: shape not statically determinable"
    }
  ],
  "verdict": {
    "decision": "CONTINUE",
    "rationale": "activation_rate (34.4%) exceeds threshold (10%)",
    "confidence": "MEDIUM",
    "recommendation": "Proceed to E1 (hardware cost validation)"
  }
}
```

### 4.2 CSV Output (simplified)

```csv
pattern_id,file,line,shape,has_non_power_of_2,access_type,estimated_accesses,nd_activable,rejection_reason
P001,models/transformer.py,142,"[8,12,64]",true,SEQUENTIAL,96,true,
P002,models/cnn.py,78,"[32,32,3]",true,SEQUENTIAL,3072,true,
P003,models/vae.py,203,"[128,256]",false,SEQUENTIAL,32768,false,N1
P004,models/attention.py,89,dynamic,null,SEQUENTIAL,unknown,false,N3
```

---

## 5. Decision Criteria: ND Dies vs Continues

### 5.1 Thresholds

```
MINIMUM_ACTIVATION_THRESHOLD = 0.10  (10%)
MINIMUM_NON_POWER_2_THRESHOLD = 0.10  (10%)
MINIMUM_PATTERNS_THRESHOLD = 20
```

### 5.2 Decision Logic

```
FUNCTION compute_verdict(summary):

  # Insufficient data
  IF summary.total_patterns < MINIMUM_PATTERNS_THRESHOLD:
    RETURN {
      decision: "INCONCLUSIVE",
      rationale: "Insufficient patterns detected",
      recommendation: "Analyze larger codebase"
    }

  # ND does not apply: all shapes are powers of 2
  IF summary.non_power_of_2_rate < MINIMUM_NON_POWER_2_THRESHOLD:
    RETURN {
      decision: "ARCHIVE",
      rationale: f"Only {summary.non_power_of_2_rate*100:.1f}% shapes have non-power-of-2 factors",
      recommendation: "ND hypothesis not supported by real code"
    }

  # ND does not apply: too few activable patterns
  IF summary.activation_rate < MINIMUM_ACTIVATION_THRESHOLD:
    RETURN {
      decision: "ARCHIVE",
      rationale: f"Only {summary.activation_rate*100:.1f}% patterns would activate ND",
      recommendation: "ND applicability too narrow"
    }

  # ND has potential
  IF summary.activation_rate >= MINIMUM_ACTIVATION_THRESHOLD:
    confidence = "HIGH" if summary.activation_rate > 0.30 else "MEDIUM"
    RETURN {
      decision: "CONTINUE",
      rationale: f"activation_rate ({summary.activation_rate*100:.1f}%) exceeds threshold",
      confidence: confidence,
      recommendation: "Proceed to E1 (hardware cost validation)"
    }
```

### 5.3 Decision Table

| Condition | Decision | Action |
|-----------|----------|--------|
| `total_patterns < 20` | INCONCLUSIVE | Analyze more code |
| `non_power_of_2_rate < 10%` | ARCHIVE | Hypothesis refuted |
| `activation_rate < 10%` | ARCHIVE | Insufficient applicability |
| `activation_rate >= 10%` | CONTINUE | Proceed to E1 |
| `activation_rate >= 30%` | CONTINUE (HIGH) | Strong evidence |

### 5.4 Verdict Interpretation

```
ARCHIVE:
  ND v0.2 ends. Real code analysis does not support the hypothesis.
  Document findings and close project.

INCONCLUSIVE:
  Insufficient data. Look for larger or more representative codebase.
  Do not make decision until there are sufficient patterns.

CONTINUE:
  The hypothesis has support in real code.
  Proceed to next validation (E1: hardware cost).
```

---

## 6. Implementation Structure

### 6.1 Modules

```
nd_probe/
├── __main__.py          # CLI entry point (~50 lines)
├── parser.py            # AST parsing and extraction (~150 lines)
├── analyzer.py          # Criteria evaluation (~100 lines)
├── factors.py           # Integer factorization (~30 lines)
├── reporter.py          # Output generation (~80 lines)
└── verdict.py           # Decision logic (~40 lines)

Estimated total: ~450 lines
```

### 6.2 Dependencies

```
STDLIB ONLY:
  - ast (parsing)
  - json (output)
  - csv (alternative output)
  - pathlib (file discovery)
  - argparse (CLI)
  - dataclasses (structures)

NO EXTERNAL DEPENDENCIES
```

### 6.3 Known Limitations

```
L1: Only analyzes Python code
    Does not detect shapes in C extensions, Cython, etc.

L2: Limited shape resolution
    Only resolves literals and simple assignments.
    Does not perform complete data flow analysis.

L3: Approximate access estimation
    Uses loop bounds when available.
    "unknown" for complex cases.

L4: Does not detect all patterns
    Heuristics based on common patterns.
    May have false negatives.
```

---

## 7. Success Criteria for nd-probe

```
nd-probe is successful if:

1. EXECUTABLE
   □ Runs without errors on real codebases (NumPy, PyTorch tutorials)
   □ Completes analysis in reasonable time (<1 min for 10K lines)

2. INFORMATIVE
   □ Detects ≥50% of explicit shapes in analyzed code
   □ Correctly classifies access patterns

3. DECISIVE
   □ Produces CONTINUE or ARCHIVE verdict (not always INCONCLUSIVE)
   □ Verdict is reproducible (deterministic)

4. ACTIONABLE
   □ If ARCHIVE: provides clear evidence of why ND does not apply
   □ If CONTINUE: provides metrics for next phase (E1)
```

---

## 8. Next Step

```
IF this design is approved:
  → Implement nd-probe (~450 lines Python)
  → Execute on reference codebase
  → Obtain verdict

IF verdict = CONTINUE:
  → Proceed to E1 (hardware cost validation)

IF verdict = ARCHIVE:
  → Document findings
  → Close ND with learnings
```

---

## Version Control

| Version | Date | Changes |
|---------|------|---------|
| v0.2-design | 2026-01 | Initial nd-probe design |
