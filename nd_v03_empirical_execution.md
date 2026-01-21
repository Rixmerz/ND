# ND v0.3: Empirical Execution

---

## 1. Selected Codebases

### Level 1: Controlled

**Codebase:** `numpy/numpy` - directory `numpy/core/tests/`

```
URL: https://github.com/numpy/numpy
Path: numpy/core/tests/
Reason: Unit tests with explicit shapes and predictable patterns
Estimated size: ~50 files, ~15K lines
```

### Level 2: Semi-Real

**Codebase:** `pytorch/tutorials` - official tutorials

```
URL: https://github.com/pytorch/tutorials
Path: beginner_source/, intermediate_source/
Reason: Didactic code but with realistic ML patterns
Estimated size: ~30 files, ~10K lines
```

### Level 3: Real

**Codebase:** `huggingface/transformers` - directory `src/transformers/models/`

```
URL: https://github.com/huggingface/transformers
Path: src/transformers/models/bert/, src/transformers/models/gpt2/
Reason: Production code used in industry
Estimated size: ~20 files, ~8K lines
```

---

## 2. Execution Protocol

### 2.1 Sequence

```
LEVEL 1 (Controlled)
    │
    ├─ Execute nd-probe
    ├─ Collect metrics
    ├─ Evaluate thresholds
    │
    ├─ IF FAILS → ARCHIVE (but continue to Level 2 for data)
    └─ IF PASSES → Continue to Level 2

LEVEL 2 (Semi-Real)
    │
    ├─ Execute nd-probe
    ├─ Collect metrics
    ├─ Evaluate thresholds
    │
    ├─ IF FAILS → ARCHIVE (definitive, no mitigations)
    └─ IF PASSES → Continue to Level 3

LEVEL 3 (Real)
    │
    ├─ Execute nd-probe
    ├─ Collect metrics
    ├─ Evaluate thresholds
    │
    ├─ IF FAILS → ARCHIVE (definitive, no mitigations)
    └─ IF PASSES → CONTINUE to phase E1
```

### 2.2 Execution Commands

```bash
# Level 1
git clone --depth 1 https://github.com/numpy/numpy /tmp/numpy
python3 -m nd_probe /tmp/numpy/numpy/core/tests -o nd_v03_level1.json

# Level 2
git clone --depth 1 https://github.com/pytorch/tutorials /tmp/pytorch-tutorials
python3 -m nd_probe /tmp/pytorch-tutorials -o nd_v03_level2.json

# Level 3
git clone --depth 1 https://github.com/huggingface/transformers /tmp/transformers
python3 -m nd_probe /tmp/transformers/src/transformers/models/bert \
                    /tmp/transformers/src/transformers/models/gpt2 \
                    -o nd_v03_level3.json
```

---

## 3. Metrics to Collect

### 3.1 Per-Level Metrics

| Metric | Type | Description |
|--------|------|-------------|
| `files_analyzed` | int | Python files analyzed |
| `lines_analyzed` | int | Total lines of code |
| `shapes_detected` | int | Extracted shapes |
| `shapes_static` | int | Statically resolved shapes |
| `shapes_dynamic` | int | Unresolvable shapes |
| `patterns_total` | int | Access patterns detected |
| `patterns_activable` | int | Patterns where ND would apply |
| `patterns_rejected` | int | Rejected patterns |
| `activation_rate` | float | patterns_activable / patterns_total |
| `non_power_of_2_rate` | float | shapes with non-2 factor / shapes_static |
| `rejection_N1` | int | Rejections for "all powers of 2" |
| `rejection_N2` | int | Rejections for "single access" |
| `rejection_N3` | int | Rejections for "dynamic shape" |
| `rejection_N4` | int | Rejections for "destructive operation" |

### 3.2 Aggregate Metrics (Cross-Level)

| Metric | Formula |
|--------|---------|
| `total_patterns` | Σ patterns_total (levels 1-3) |
| `total_activable` | Σ patterns_activable (levels 1-3) |
| `global_activation_rate` | total_activable / total_patterns |
| `global_non_power_of_2_rate` | Σ non-2 shapes / Σ shapes_static |
| `consistency_score` | 1 - stddev(activation_rates) / mean(activation_rates) |

---

## 4. Final Report Format

```json
{
  "version": "0.3",
  "execution_date": "ISO-8601",

  "levels": {
    "level_1_controlled": {
      "codebase": "numpy/numpy/core/tests",
      "files_analyzed": 0,
      "lines_analyzed": 0,
      "shapes_detected": 0,
      "shapes_static": 0,
      "shapes_dynamic": 0,
      "patterns_total": 0,
      "patterns_activable": 0,
      "activation_rate": 0.0,
      "non_power_of_2_rate": 0.0,
      "rejection_distribution": {
        "N1": 0, "N2": 0, "N3": 0, "N4": 0
      },
      "level_verdict": "PASS|FAIL"
    },
    "level_2_semi_real": { ... },
    "level_3_real": { ... }
  },

  "aggregate": {
    "total_patterns": 0,
    "total_activable": 0,
    "global_activation_rate": 0.0,
    "global_non_power_of_2_rate": 0.0,
    "consistency_score": 0.0
  },

  "final_verdict": {
    "decision": "CONTINUE|ARCHIVE",
    "failed_at_level": null|1|2|3,
    "rationale": "string",
    "recommendation": "string"
  }
}
```

---

## 5. Final Thresholds

### 5.1 Per-Level Thresholds

| Threshold | Value | Applies to |
|-----------|-------|------------|
| `MIN_PATTERNS` | 20 | Each level |
| `MIN_ACTIVATION_RATE` | 0.10 (10%) | Each level |
| `MIN_NON_POWER_OF_2_RATE` | 0.10 (10%) | Each level |

### 5.2 Aggregate Thresholds

| Threshold | Value | Description |
|-----------|-------|-------------|
| `GLOBAL_MIN_ACTIVATION` | 0.10 (10%) | Minimum global rate |
| `MIN_CONSISTENCY` | 0.50 | Consistency across levels |

### 5.3 Decision Logic

```
FUNCTION evaluate_level(metrics):
    IF metrics.patterns_total < MIN_PATTERNS:
        RETURN "INCONCLUSIVE"

    IF metrics.non_power_of_2_rate < MIN_NON_POWER_OF_2_RATE:
        RETURN "FAIL"

    IF metrics.activation_rate < MIN_ACTIVATION_RATE:
        RETURN "FAIL"

    RETURN "PASS"


FUNCTION final_decision(level_results, aggregate):
    # Level 1 can fail without archiving (reference data)
    # Levels 2 and 3 are decisive

    IF level_results[2] == "FAIL":
        RETURN {
            decision: "ARCHIVE",
            failed_at_level: 2,
            rationale: "Failed at semi-real codebase",
            recommendation: "ND hypothesis not supported. Archive project."
        }

    IF level_results[3] == "FAIL":
        RETURN {
            decision: "ARCHIVE",
            failed_at_level: 3,
            rationale: "Failed at real codebase",
            recommendation: "ND hypothesis not supported. Archive project."
        }

    IF aggregate.global_activation_rate < GLOBAL_MIN_ACTIVATION:
        RETURN {
            decision: "ARCHIVE",
            failed_at_level: null,
            rationale: "Global activation rate below threshold",
            recommendation: "ND applicability insufficient. Archive project."
        }

    IF aggregate.consistency_score < MIN_CONSISTENCY:
        RETURN {
            decision: "ARCHIVE",
            failed_at_level: null,
            rationale: "Inconsistent results across levels",
            recommendation: "ND behavior unpredictable. Archive project."
        }

    RETURN {
        decision: "CONTINUE",
        failed_at_level: null,
        rationale: "All thresholds met",
        recommendation: "Proceed to E1 (hardware cost validation)"
    }
```

---

## 6. ARCHIVE Criteria (No Mitigations)

If ND fails at Level 2 or 3, the project is archived. The following are NOT permitted:

| Prohibited | Reason |
|------------|--------|
| Adjust thresholds | Would be p-hacking |
| Change codebases | Would be cherry-picking |
| Modify A/N criteria | Would invalidate v0.1 |
| Propose "simplified version" | Scope creep |
| Suggest "special cases" | Loss of generality |

### Action on ARCHIVE

```
1. Document complete results
2. Publish final report with raw data
3. Write post-mortem of learnings
4. Close ND project
5. Do not continue development
```

---

## 7. CONTINUE Criteria

If ND passes all levels:

```
Requirements met:
  □ Level 1 (controlled): activation_rate ≥ 10%
  □ Level 2 (semi-real): activation_rate ≥ 10%
  □ Level 3 (real): activation_rate ≥ 10%
  □ Global: activation_rate ≥ 10%
  □ Consistency: ≥ 50%

Next phase: E1 (Hardware cost validation)
  - Measure real div/mod cost on specific CPUs
  - Validate ND cost model
```

---

## 8. Status

```
ND v0.3 - Empirical Execution

Codebases selected: 3
Thresholds defined: Final (non-modifiable)
Protocol: Sequential with fail-fast on levels 2-3

Next step: Execute nd-probe on codebases
```
