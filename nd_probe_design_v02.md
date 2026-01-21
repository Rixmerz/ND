# nd-probe: Diseño v0.2

**Propósito:** Detectar en código Python real patrones de indexación donde ND
sería activable según criterios A1–A5 y N1–N5 definidos en v0.1.

**No hace:**
- Optimizar código
- Generar código
- Usar LLVM
- Agregar criterios nuevos
- Extender el dominio

**Restricción:** Implementable en <500 líneas de Python.

---

## 1. Diseño del Ejecutable

### 1.1 Interfaz

```
nd-probe <target> [options]

ARGUMENTOS:
  <target>           Archivo .py o directorio a analizar

OPCIONES:
  --output, -o       Archivo de salida (default: stdout)
  --format, -f       Formato: json | csv (default: json)
  --verbose, -v      Mostrar progreso
  --min-accesses N   Mínimo de accesos para reportar (default: 2)

EJEMPLOS:
  nd-probe script.py
  nd-probe ./src --output report.json
  nd-probe model.py -f csv -o shapes.csv
```

### 1.2 Inputs

```
INPUT PRIMARIO: Código fuente Python (.py)

ANÁLISIS:
  - Parseo con ast.parse() (stdlib, sin dependencias)
  - Extracción de:
    1. Llamadas a numpy/torch que crean tensores con shape explícito
    2. Loops que iteran sobre rangos relacionados con shapes
    3. Accesos a tensores con índices estructurados

NO ANALIZA:
  - Código compilado (.pyc, .so)
  - Shapes dinámicos sin cotas visibles
  - Código fuera de Python (C extensions, etc.)
```

### 1.3 Outputs

```
OUTPUT: Reporte de patrones detectados

ESTRUCTURA (JSON):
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

## 2. Algoritmo de Detección

### 2.1 Pipeline

```
┌─────────────────────────────────────────────────────────────────────┐
│                      PIPELINE DE nd-probe                            │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  [1. FILE DISCOVERY]                                                │
│       │                                                              │
│       │  Glob *.py en target                                        │
│       ▼                                                              │
│  [2. AST PARSING]                                                   │
│       │                                                              │
│       │  ast.parse() cada archivo                                   │
│       ▼                                                              │
│  [3. SHAPE EXTRACTION]                                              │
│       │                                                              │
│       │  Detectar shapes en llamadas a np.zeros, torch.tensor, etc. │
│       ▼                                                              │
│  [4. LOOP ANALYSIS]                                                 │
│       │                                                              │
│       │  Identificar loops que iteran sobre dimensiones             │
│       ▼                                                              │
│  [5. ACCESS PATTERN DETECTION]                                      │
│       │                                                              │
│       │  Extraer patrones de acceso T[i,j,k] dentro de loops        │
│       ▼                                                              │
│  [6. CRITERIA EVALUATION]                                           │
│       │                                                              │
│       │  Evaluar A1-A5, N1-N5 para cada patrón                      │
│       ▼                                                              │
│  [7. AGGREGATION]                                                   │
│       │                                                              │
│       │  Calcular métricas globales                                  │
│       ▼                                                              │
│  [8. VERDICT]                                                       │
│       │                                                              │
│       │  Determinar CONTINUE / INCONCLUSIVE / ARCHIVE               │
│       ▼                                                              │
│  [OUTPUT]                                                           │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 2.2 Paso 3: Shape Extraction

```python
# Patrones a detectar en AST:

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

    # Anotaciones de tipo
    "Tensor[d1, d2, d3]",
    "NDArray[shape]"
]

EXTRACCIÓN:
  Para cada llamada que matchea:
    1. Extraer argumentos de shape
    2. Si son literales → shape conocido
    3. Si son variables → buscar asignación
    4. Si no resolvible → marcar como "dynamic"
```

### 2.3 Paso 4: Loop Analysis

```python
# Detectar loops sobre rangos

LOOP_PATTERNS = [
    "for i in range(n)",
    "for i in range(len(T))",
    "for i in range(T.shape[0])",
    "for i, j, k in itertools.product(range(a), range(b), range(c))"
]

EXTRACCIÓN:
  Para cada loop:
    1. Identificar variable de iteración
    2. Extraer bounds del range
    3. Si bounds matchea dimensión de tensor conocido → vincular
    4. Contar niveles de anidamiento
```

### 2.4 Paso 5: Access Pattern Detection

```python
# Detectar accesos a tensores

ACCESS_PATTERNS = [
    "T[i]",
    "T[i, j]",
    "T[i, j, k]",
    "T[i, :, k]",
    "T[i:j, k]"
]

CLASIFICACIÓN:
  - SEQUENTIAL: índice es variable de loop, incremento +1
  - STRIDED: índice es variable de loop con stride constante
  - SLICE: uso de : o rango
  - RANDOM: índice no predecible
  - DESTRUCTIVE: boolean indexing, fancy indexing
```

### 2.5 Paso 6: Criteria Evaluation

```
Para cada patrón (shape, loop, access) detectado:

EVALUAR CRITERIOS POSITIVOS:
┌──────┬─────────────────────────────────────────────────┬───────────┐
│ Crit │ Condición                                        │ Evaluación│
├──────┼─────────────────────────────────────────────────┼───────────┤
│ A1   │ ∃ dⱼ que no es potencia de 2                    │ factorize │
│ A2   │ access_type ∈ {SEQUENTIAL, STRIDED, SLICE}      │ pattern   │
│ A3   │ estimated_accesses ≥ 2                          │ loop bound│
│ A4   │ access_type ≠ DESTRUCTIVE                       │ pattern   │
│ A5   │ shape es literal o variable con valor conocido  │ resolution│
└──────┴─────────────────────────────────────────────────┴───────────┘

EVALUAR CRITERIOS NEGATIVOS:
┌──────┬─────────────────────────────────────────────────┬───────────┐
│ Crit │ Condición                                        │ Evaluación│
├──────┼─────────────────────────────────────────────────┼───────────┤
│ N1   │ ∀ dⱼ es potencia de 2                           │ factorize │
│ N2   │ acceso único (no en loop o loop bound = 1)     │ context   │
│ N3   │ shape dinámico sin cota visible                 │ resolution│
│ N4   │ access_type = DESTRUCTIVE                       │ pattern   │
│ N5   │ (no evaluable sin costo real, asumir false)    │ skip      │
└──────┴─────────────────────────────────────────────────┴───────────┘

DECISIÓN:
  nd_activable = (A1 ∧ A2 ∧ A3 ∧ A4 ∧ A5) ∧ ¬(N1 ∨ N2 ∨ N3 ∨ N4)
```

---

## 3. Métricas a Recolectar

### 3.1 Métricas por Archivo

| Métrica | Tipo | Descripción |
|---------|------|-------------|
| `file_path` | string | Ruta del archivo |
| `lines_of_code` | int | Líneas totales |
| `shapes_detected` | int | Shapes extraídos |
| `loops_detected` | int | Loops relevantes |
| `accesses_detected` | int | Accesos a tensores |

### 3.2 Métricas por Patrón

| Métrica | Tipo | Descripción |
|---------|------|-------------|
| `pattern_id` | string | Identificador único |
| `file` | string | Archivo donde se encontró |
| `line` | int | Línea del código |
| `shape` | int[] \| "dynamic" | Shape detectado |
| `shape_source` | string | Cómo se determinó el shape |
| `dimensions` | int | Número de dimensiones |
| `factors` | dict | Factorización de cada dimensión |
| `has_non_power_of_2` | bool | ¿Tiene factor no-2? |
| `access_type` | enum | SEQUENTIAL\|STRIDED\|SLICE\|RANDOM\|DESTRUCTIVE |
| `loop_depth` | int | Niveles de anidamiento |
| `estimated_accesses` | int \| "unknown" | Accesos estimados |
| `criteria_passed` | string[] | Lista de A1-A5 que pasan |
| `criteria_failed` | string[] | Lista de N1-N5 que aplican |
| `nd_activable` | bool | Resultado final |
| `rejection_reason` | string \| null | Por qué no activa |

### 3.3 Métricas Globales

| Métrica | Tipo | Descripción |
|---------|------|-------------|
| `total_files` | int | Archivos analizados |
| `total_lines` | int | Líneas analizadas |
| `total_shapes` | int | Shapes detectados |
| `shapes_static` | int | Shapes resueltos estáticamente |
| `shapes_dynamic` | int | Shapes no resueltos |
| `total_patterns` | int | Patrones de acceso |
| `nd_activable_count` | int | Patrones donde ND aplicaría |
| `nd_rejected_count` | int | Patrones rechazados |
| `activation_rate` | float | nd_activable / total_patterns |
| `non_power_of_2_rate` | float | shapes con factor no-2 / total |

### 3.4 Distribución de Rechazos

| Métrica | Tipo | Descripción |
|---------|------|-------------|
| `rejected_by_N1` | int | Rechazos por shape todo potencia de 2 |
| `rejected_by_N2` | int | Rechazos por acceso único |
| `rejected_by_N3` | int | Rechazos por shape dinámico |
| `rejected_by_N4` | int | Rechazos por operación destructora |

---

## 4. Ejemplo de Output

### 4.1 Output JSON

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

### 4.2 Output CSV (simplificado)

```csv
pattern_id,file,line,shape,has_non_power_of_2,access_type,estimated_accesses,nd_activable,rejection_reason
P001,models/transformer.py,142,"[8,12,64]",true,SEQUENTIAL,96,true,
P002,models/cnn.py,78,"[32,32,3]",true,SEQUENTIAL,3072,true,
P003,models/vae.py,203,"[128,256]",false,SEQUENTIAL,32768,false,N1
P004,models/attention.py,89,dynamic,null,SEQUENTIAL,unknown,false,N3
```

---

## 5. Criterio de Decisión: ND Muere vs Continúa

### 5.1 Umbrales

```
UMBRAL_MINIMO_ACTIVACION = 0.10  (10%)
UMBRAL_MINIMO_NON_POWER_2 = 0.10  (10%)
UMBRAL_MINIMO_PATTERNS = 20
```

### 5.2 Lógica de Decisión

```
FUNCIÓN compute_verdict(summary):

  # Datos insuficientes
  IF summary.total_patterns < UMBRAL_MINIMO_PATTERNS:
    RETURN {
      decision: "INCONCLUSIVE",
      rationale: "Insufficient patterns detected",
      recommendation: "Analyze larger codebase"
    }

  # ND no aplica: todos los shapes son potencia de 2
  IF summary.non_power_of_2_rate < UMBRAL_MINIMO_NON_POWER_2:
    RETURN {
      decision: "ARCHIVE",
      rationale: f"Only {summary.non_power_of_2_rate*100:.1f}% shapes have non-power-of-2 factors",
      recommendation: "ND hypothesis not supported by real code"
    }

  # ND no aplica: muy pocos patrones activables
  IF summary.activation_rate < UMBRAL_MINIMO_ACTIVACION:
    RETURN {
      decision: "ARCHIVE",
      rationale: f"Only {summary.activation_rate*100:.1f}% patterns would activate ND",
      recommendation: "ND applicability too narrow"
    }

  # ND tiene potencial
  IF summary.activation_rate >= UMBRAL_MINIMO_ACTIVACION:
    confidence = "HIGH" if summary.activation_rate > 0.30 else "MEDIUM"
    RETURN {
      decision: "CONTINUE",
      rationale: f"activation_rate ({summary.activation_rate*100:.1f}%) exceeds threshold",
      confidence: confidence,
      recommendation: "Proceed to E1 (hardware cost validation)"
    }
```

### 5.3 Tabla de Decisión

| Condición | Decisión | Acción |
|-----------|----------|--------|
| `total_patterns < 20` | INCONCLUSIVE | Analizar más código |
| `non_power_of_2_rate < 10%` | ARCHIVE | Hipótesis refutada |
| `activation_rate < 10%` | ARCHIVE | Aplicabilidad insuficiente |
| `activation_rate ≥ 10%` | CONTINUE | Proceder a E1 |
| `activation_rate ≥ 30%` | CONTINUE (HIGH) | Fuerte evidencia |

### 5.4 Interpretación de Verdicts

```
ARCHIVE:
  ND v0.2 termina. El análisis de código real no soporta la hipótesis.
  Documentar hallazgos y cerrar proyecto.

INCONCLUSIVE:
  Datos insuficientes. Buscar codebase más grande o más representativo.
  No tomar decisión hasta tener suficientes patrones.

CONTINUE:
  La hipótesis tiene soporte en código real.
  Proceder a siguiente validación (E1: costo de hardware).
```

---

## 6. Estructura de Implementación

### 6.1 Módulos

```
nd_probe/
├── __main__.py          # CLI entry point (~50 líneas)
├── parser.py            # AST parsing y extracción (~150 líneas)
├── analyzer.py          # Evaluación de criterios (~100 líneas)
├── factors.py           # Factorización de enteros (~30 líneas)
├── reporter.py          # Generación de output (~80 líneas)
└── verdict.py           # Lógica de decisión (~40 líneas)

Total estimado: ~450 líneas
```

### 6.2 Dependencias

```
STDLIB ONLY:
  - ast (parsing)
  - json (output)
  - csv (output alternativo)
  - pathlib (file discovery)
  - argparse (CLI)
  - dataclasses (estructuras)

NO DEPENDENCIAS EXTERNAS
```

### 6.3 Limitaciones Conocidas

```
L1: Solo analiza código Python
    No detecta shapes en C extensions, Cython, etc.

L2: Resolución de shapes limitada
    Solo resuelve literales y asignaciones simples.
    No hace análisis de flujo de datos completo.

L3: Estimación de accesos aproximada
    Usa bounds de loops cuando están disponibles.
    "unknown" para casos complejos.

L4: No detecta todos los patrones
    Heurísticas basadas en patrones comunes.
    Puede haber falsos negativos.
```

---

## 7. Criterio de Éxito de nd-probe

```
nd-probe es exitoso si:

1. EJECUTABLE
   □ Corre sin errores en codebases reales (NumPy, PyTorch tutorials)
   □ Completa análisis en tiempo razonable (<1 min para 10K líneas)

2. INFORMATIVO
   □ Detecta ≥50% de shapes explícitos en código analizado
   □ Clasifica correctamente patrones de acceso

3. DECISIVO
   □ Produce verdict CONTINUE o ARCHIVE (no siempre INCONCLUSIVE)
   □ El verdict es reproducible (determinista)

4. ACCIONABLE
   □ Si ARCHIVE: provee evidencia clara de por qué ND no aplica
   □ Si CONTINUE: provee métricas para siguiente fase (E1)
```

---

## 8. Próximo Paso

```
SI este diseño es aprobado:
  → Implementar nd-probe (~450 líneas Python)
  → Ejecutar sobre codebase de referencia
  → Obtener verdict

SI verdict = CONTINUE:
  → Proceder a E1 (validación de costo de hardware)

SI verdict = ARCHIVE:
  → Documentar hallazgos
  → Cerrar ND con aprendizajes
```

---

## Control de Versiones

| Versión | Fecha | Cambios |
|---------|-------|---------|
| v0.2-design | 2026-01 | Diseño inicial de nd-probe |