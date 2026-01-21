# ND Final Verdict

**Decision: ARCHIVE**

---

## Métricas Crudas

### Nivel 1: Controlado (numpy/_core/tests)

| Métrica | Valor |
|---------|-------|
| Archivos | 70 |
| Líneas | 62,080 |
| Patrones | 3,556 |
| Shapes estáticos | 1,861 |
| Shapes dinámicos | 1,695 |
| Non-power-of-2 | 41.4% |
| **Activation rate** | **5.2%** |
| **Verdict** | **FAIL** |

### Nivel 2: Semi-Real (pytorch/tutorials)

| Métrica | Valor |
|---------|-------|
| Archivos | 152 |
| Líneas | 47,797 |
| Patrones | 724 |
| Shapes estáticos | 185 |
| Shapes dinámicos | 539 |
| Non-power-of-2 | 22.8% |
| **Activation rate** | **3.3%** |
| **Verdict** | **FAIL** |

### Nivel 3: Real (transformers/bert+gpt2)

| Métrica | Valor |
|---------|-------|
| Archivos | 13 |
| Líneas | 4,509 |
| Patrones | 114 |
| Shapes estáticos | 0 |
| Shapes dinámicos | 114 |
| Non-power-of-2 | 0.0% |
| **Activation rate** | **0.0%** |
| **Verdict** | **FAIL** |

---

## Agregado Global

| Métrica | Valor | Umbral | Estado |
|---------|-------|--------|--------|
| Total archivos | 235 | - | - |
| Total líneas | 114,386 | - | - |
| Total patrones | 4,394 | ≥20 | ✓ |
| Shapes estáticos | 2,046 | - | - |
| Shapes dinámicos | 2,348 | - | - |
| Non-power-of-2 rate | 30.3% | ≥10% | ✓ |
| **Global activation rate** | **4.7%** | ≥10% | **✗** |

---

## Verdict Final

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                      │
│                         DECISION: ARCHIVE                            │
│                                                                      │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Failed at: Level 2 (Semi-Real)                                     │
│                                                                      │
│  All levels failed: YES                                             │
│                                                                      │
│  Rationale:                                                         │
│    - Level 1: 5.2% activation (< 10% threshold)                     │
│    - Level 2: 3.3% activation (< 10% threshold)                     │
│    - Level 3: 0.0% activation (< 10% threshold)                     │
│    - Global:  4.7% activation (< 10% threshold)                     │
│                                                                      │
│  Recommendation:                                                    │
│    ND hypothesis not supported by empirical analysis.               │
│    Archive project.                                                 │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Observaciones (Sin Interpretación)

1. Los shapes en código de producción (Level 3) son predominantemente dinámicos
2. El ratio de shapes con factores no-2 es alto (30-41%) en código controlado
3. El ratio de activación cae dramáticamente en código real (5.2% → 3.3% → 0.0%)
4. La causa principal de rechazo en Level 3 es N3 (shapes dinámicos)

---

## Conclusión

ND no cumple los criterios de activación en ninguno de los tres niveles evaluados.

Según el protocolo v0.3:
- Nivel 2 falla → ARCHIVE definitivo
- Sin mitigaciones permitidas

**El proyecto ND se archiva.**
