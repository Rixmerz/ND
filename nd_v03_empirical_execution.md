# ND v0.3: Ejecución Empírica

---

## 1. Codebases Seleccionadas

### Nivel 1: Controlado

**Codebase:** `numpy/numpy` - directorio `numpy/core/tests/`

```
URL: https://github.com/numpy/numpy
Path: numpy/core/tests/
Razón: Tests unitarios con shapes explícitos y patrones predecibles
Tamaño estimado: ~50 archivos, ~15K líneas
```

### Nivel 2: Semi-Real

**Codebase:** `pytorch/tutorials` - tutoriales oficiales

```
URL: https://github.com/pytorch/tutorials
Path: beginner_source/, intermediate_source/
Razón: Código didáctico pero con patrones reales de ML
Tamaño estimado: ~30 archivos, ~10K líneas
```

### Nivel 3: Real

**Codebase:** `huggingface/transformers` - directorio `src/transformers/models/`

```
URL: https://github.com/huggingface/transformers
Path: src/transformers/models/bert/, src/transformers/models/gpt2/
Razón: Código de producción usado en industria
Tamaño estimado: ~20 archivos, ~8K líneas
```

---

## 2. Protocolo de Ejecución

### 2.1 Secuencia

```
NIVEL 1 (Controlado)
    │
    ├─ Ejecutar nd-probe
    ├─ Recolectar métricas
    ├─ Evaluar umbrales
    │
    ├─ SI FALLA → ARCHIVE (pero continuar a Nivel 2 para datos)
    └─ SI PASA  → Continuar a Nivel 2

NIVEL 2 (Semi-Real)
    │
    ├─ Ejecutar nd-probe
    ├─ Recolectar métricas
    ├─ Evaluar umbrales
    │
    ├─ SI FALLA → ARCHIVE (definitivo, sin mitigaciones)
    └─ SI PASA  → Continuar a Nivel 3

NIVEL 3 (Real)
    │
    ├─ Ejecutar nd-probe
    ├─ Recolectar métricas
    ├─ Evaluar umbrales
    │
    ├─ SI FALLA → ARCHIVE (definitivo, sin mitigaciones)
    └─ SI PASA  → CONTINUE a fase E1
```

### 2.2 Comandos de Ejecución

```bash
# Nivel 1
git clone --depth 1 https://github.com/numpy/numpy /tmp/numpy
python3 -m nd_probe /tmp/numpy/numpy/core/tests -o nd_v03_level1.json

# Nivel 2
git clone --depth 1 https://github.com/pytorch/tutorials /tmp/pytorch-tutorials
python3 -m nd_probe /tmp/pytorch-tutorials -o nd_v03_level2.json

# Nivel 3
git clone --depth 1 https://github.com/huggingface/transformers /tmp/transformers
python3 -m nd_probe /tmp/transformers/src/transformers/models/bert \
                    /tmp/transformers/src/transformers/models/gpt2 \
                    -o nd_v03_level3.json
```

---

## 3. Métricas a Recolectar

### 3.1 Métricas por Nivel

| Métrica | Tipo | Descripción |
|---------|------|-------------|
| `files_analyzed` | int | Archivos Python analizados |
| `lines_analyzed` | int | Líneas de código totales |
| `shapes_detected` | int | Shapes extraídos |
| `shapes_static` | int | Shapes resueltos estáticamente |
| `shapes_dynamic` | int | Shapes no resolubles |
| `patterns_total` | int | Patrones de acceso detectados |
| `patterns_activable` | int | Patrones donde ND aplicaría |
| `patterns_rejected` | int | Patrones rechazados |
| `activation_rate` | float | patterns_activable / patterns_total |
| `non_power_of_2_rate` | float | shapes con factor no-2 / shapes_static |
| `rejection_N1` | int | Rechazos por "todo potencia de 2" |
| `rejection_N2` | int | Rechazos por "acceso único" |
| `rejection_N3` | int | Rechazos por "shape dinámico" |
| `rejection_N4` | int | Rechazos por "operación destructora" |

### 3.2 Métricas Agregadas (Cross-Level)

| Métrica | Fórmula |
|---------|---------|
| `total_patterns` | Σ patterns_total (niveles 1-3) |
| `total_activable` | Σ patterns_activable (niveles 1-3) |
| `global_activation_rate` | total_activable / total_patterns |
| `global_non_power_of_2_rate` | Σ shapes no-2 / Σ shapes_static |
| `consistency_score` | 1 - stddev(activation_rates) / mean(activation_rates) |

---

## 4. Formato del Reporte Final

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

## 5. Umbrales Finales

### 5.1 Umbrales por Nivel

| Umbral | Valor | Aplica a |
|--------|-------|----------|
| `MIN_PATTERNS` | 20 | Cada nivel |
| `MIN_ACTIVATION_RATE` | 0.10 (10%) | Cada nivel |
| `MIN_NON_POWER_OF_2_RATE` | 0.10 (10%) | Cada nivel |

### 5.2 Umbrales Agregados

| Umbral | Valor | Descripción |
|--------|-------|-------------|
| `GLOBAL_MIN_ACTIVATION` | 0.10 (10%) | Tasa global mínima |
| `MIN_CONSISTENCY` | 0.50 | Consistencia entre niveles |

### 5.3 Lógica de Decisión

```
FUNCIÓN evaluate_level(metrics):
    IF metrics.patterns_total < MIN_PATTERNS:
        RETURN "INCONCLUSIVE"

    IF metrics.non_power_of_2_rate < MIN_NON_POWER_OF_2_RATE:
        RETURN "FAIL"

    IF metrics.activation_rate < MIN_ACTIVATION_RATE:
        RETURN "FAIL"

    RETURN "PASS"


FUNCIÓN final_decision(level_results, aggregate):
    # Nivel 1 puede fallar sin archivar (datos de referencia)
    # Niveles 2 y 3 son decisivos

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

## 6. Criterios de ARCHIVE (Sin Mitigaciones)

Si ND falla en Nivel 2 o 3, el proyecto se archiva. No se permite:

| Prohibido | Razón |
|-----------|-------|
| Ajustar umbrales | Sería p-hacking |
| Cambiar codebases | Sería cherry-picking |
| Modificar criterios A/N | Invalidaría v0.1 |
| Proponer "versión simplificada" | Scope creep |
| Sugerir "casos especiales" | Pérdida de generalidad |

### Acción en caso de ARCHIVE

```
1. Documentar resultados completos
2. Publicar reporte final con datos crudos
3. Escribir post-mortem de aprendizajes
4. Cerrar proyecto ND
5. No continuar desarrollo
```

---

## 7. Criterios de CONTINUE

Si ND pasa todos los niveles:

```
Requisitos cumplidos:
  □ Nivel 1 (controlado): activation_rate ≥ 10%
  □ Nivel 2 (semi-real): activation_rate ≥ 10%
  □ Nivel 3 (real): activation_rate ≥ 10%
  □ Global: activation_rate ≥ 10%
  □ Consistencia: ≥ 50%

Siguiente fase: E1 (Validación de costo de hardware)
  - Medir costo real de div/mod en CPUs específicos
  - Validar modelo de costo de ND
```

---

## 8. Estado

```
ND v0.3 - Ejecución Empírica

Codebases seleccionadas: 3
Umbrales definidos: Finales (no modificables)
Protocolo: Secuencial con fail-fast en niveles 2-3

Próximo paso: Ejecutar nd-probe sobre codebases
```
