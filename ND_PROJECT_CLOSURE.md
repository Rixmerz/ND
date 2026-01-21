# ND Project Closure Report

**Version:** 0.3 (Final)
**Date:** 2026-01-21
**Status:** ARCHIVED

---

## 1. Executive Summary

ND (N Dimensions) was a proposed compile-time analysis layer designed to evaluate whether tensor indexing operations could benefit from mixed-radix numeric representation before execution on standard binary hardware. The hypothesis was that for tensors with shapes containing non-power-of-2 factors (e.g., 3, 6, 9), maintaining a dual representation (mixed-radix coordinates + linear index) would reduce expensive division and modulo operations during iteration.

The project progressed through three phases: conceptual design (v0.1), tooling implementation (v0.2), and empirical validation (v0.3). In v0.3, the `nd-probe` tool was executed against three codebases representing controlled, semi-real, and real-world code. All three levels failed to meet the pre-defined activation threshold of 10%. The global activation rate was 4.7%.

**Result: ARCHIVE**

---

## 2. Scope of Evaluation

### 2.1 Codebases Evaluated

| Level | Codebase | Classification | Rationale |
|-------|----------|----------------|-----------|
| 1 | `numpy/numpy/_core/tests` | Controlled | Unit tests with explicit shapes and predictable patterns |
| 2 | `pytorch/tutorials` | Semi-Real | Didactic code with realistic ML patterns |
| 3 | `huggingface/transformers` (bert, gpt2) | Real | Production code used in industry |

### 2.2 Pre-Registration of Criteria

All evaluation criteria, thresholds, and codebases were defined in document `nd_v03_empirical_execution.md` prior to execution. No criteria were modified during or after execution.

---

## 3. Evaluation Protocol

### 3.1 Tool Used

`nd-probe` v0.2: A static analysis tool that parses Python source code to detect tensor shapes, loop structures, and access patterns, then evaluates them against ND activation criteria.

### 3.2 Activation Criteria (from v0.1)

**Positive criteria (all must pass):**
- A1: Shape has at least one dimension that is not a power of 2
- A2: Access pattern is structured (sequential, strided, or slice)
- A3: Estimated accesses ≥ 2
- A4: No destructive operations (boolean indexing, flatten, etc.)
- A5: Shape is static or bounded at compile time

**Negative criteria (any triggers rejection):**
- N1: All dimensions are powers of 2
- N2: Single access (not in loop)
- N3: Shape is dynamic without bounds
- N4: Destructive access pattern

### 3.3 Thresholds (Non-Modifiable)

| Threshold | Value |
|-----------|-------|
| Minimum patterns per level | 20 |
| Minimum activation rate | 10% |
| Minimum non-power-of-2 rate | 10% |

### 3.4 Prohibitions

The following actions were explicitly prohibited by protocol:

- Adjusting thresholds after seeing results
- Changing codebases after seeing results
- Modifying A1–A5 or N1–N5 criteria
- Proposing "special cases" or "simplified versions"
- Reinterpreting failure as partial success

---

## 4. Empirical Results

### 4.1 Results by Level

| Level | Files | Lines | Patterns | Static Shapes | Activation Rate | Verdict |
|-------|-------|-------|----------|---------------|-----------------|---------|
| 1 (Controlled) | 70 | 62,080 | 3,556 | 1,861 | 5.2% | FAIL |
| 2 (Semi-Real) | 152 | 47,797 | 724 | 185 | 3.3% | FAIL |
| 3 (Real) | 13 | 4,509 | 114 | 0 | 0.0% | FAIL |

### 4.2 Aggregate Results

| Metric | Value |
|--------|-------|
| Total files analyzed | 235 |
| Total lines analyzed | 114,386 |
| Total patterns detected | 4,394 |
| Total static shapes | 2,046 |
| Total dynamic shapes | 2,348 |
| Total activable patterns | 208 |
| **Global activation rate** | **4.7%** |
| Global non-power-of-2 rate | 30.3% |

### 4.3 Point of Protocol Failure

The protocol specifies that failure at Level 2 or Level 3 results in immediate ARCHIVE status without mitigations.

**Level 2 failed with activation rate 3.3% (threshold: 10%).**

Per protocol, this triggers ARCHIVE.

---

## 5. Final Verdict

ND does not meet activation criteria in real-world code.

The global activation rate of 4.7% is below the 10% threshold required for continuation.

All three evaluation levels failed independently.

**Project status: ARCHIVED**

---

## 6. Interpretation Boundaries

### 6.1 What This Result Does NOT Mean

- It does not mean mixed-radix arithmetic is mathematically invalid
- It does not mean the v0.1 experiment (ND-E1) was incorrect
- It does not mean compile-time representation analysis is impossible
- It does not mean alternative approaches to the same problem would fail

### 6.2 What This Result DOES Mean

- The specific hypothesis tested by ND—that real Python tensor code contains sufficient structured access patterns over non-power-of-2 shapes to justify a mixed-radix indexing optimization—is not supported by the evaluated codebases
- The activation rate in real code (0.0%–5.2%) is below the pre-defined viability threshold (10%)
- The dominant pattern in production code (Level 3) is dynamic shapes, which ND cannot analyze
- The hypothesis was falsified under this specific protocol with these specific codebases and these specific criteria

### 6.3 Falsifiability Statement

The ND hypothesis was designed to be falsifiable. The criteria for falsification were:

1. Define activation criteria (v0.1)
2. Build measurement tool (v0.2)
3. Execute on real code with pre-defined thresholds (v0.3)
4. If activation rate < 10%, hypothesis is not supported

Condition 4 was met. The hypothesis is not supported.

---

## 7. Archival Statement

This document constitutes the formal closure of the ND project.

**Confirmations:**

- There will be no v0.4 or subsequent versions
- There will be no reinterpretation of results
- There will be no "lessons learned" proposals for continuation
- The project is closed as a complete experiment with a negative result
- All artifacts remain available for reference but are not maintained

**Final version:** v0.3
**Closure date:** 2026-01-21
**Status:** ARCHIVED

---

## Appendix: Generated Artifacts

### A.1 Project Files

| File | Description |
|------|-------------|
| `experiment_001_tensor_indexing.py` | v0.1 validation experiment |
| `whitepaper_nd_v01_sections.md` | v0.1 conceptual design |
| `nd_probe_design_v02.md` | v0.2 tool design |
| `nd_probe/` | v0.2 implementation (7 modules) |
| `nd_v03_empirical_execution.md` | v0.3 protocol definition |
| `nd_v03_level1.json` | Level 1 raw results |
| `nd_v03_level2.json` | Level 2 raw results |
| `nd_v03_level3_bert.json` | Level 3 raw results (BERT) |
| `nd_v03_level3_gpt2.json` | Level 3 raw results (GPT2) |
| `nd_v03_final_report.json` | Aggregate results |
| `ND_FINAL_VERDICT.md` | Verdict summary |
| `ND_PROJECT_CLOSURE.md` | This document |

### A.2 Reference to Final Report

The complete empirical data is available in `nd_v03_final_report.json`.

---

*End of document.*
