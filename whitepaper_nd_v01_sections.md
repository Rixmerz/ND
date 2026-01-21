# ND Whitepaper v0.1 — Semantic Multi-Basis Evaluation

**Version:** 0.1 (Draft)
**Status:** Conceptual / Pre-implementation
**Scope:** Tensor indexing with factorizable shapes

---

## Sección 1: Abstract

ND es una propuesta de capa de análisis estático que evalúa, en tiempo de
compilación, si una operación matemática sobre tensores se beneficia de
representación en sistema de numeración mixta (mixed-radix) antes de su
ejecución en hardware binario convencional.

**ND no es:**
- Un lenguaje de programación de propósito general
- Un reemplazo de aritmética binaria
- Un runtime alternativo
- Una optimización automática garantizada

**ND es:**
- Un protocolo de decisión entre representaciones
- Una capa advisory que el compilador puede ignorar
- Un sistema de análisis estático con criterios explícitos
- Una propuesta falsificable con métricas definidas

El objetivo de este documento es delimitar con precisión qué problema
aborda ND, bajo qué condiciones es aplicable, y cuándo debe rechazarse.

---

## Sección 2: Motivación y Delimitación

### 2.1 El Problema Específico

Cuando un tensor de shape `(d₁, d₂, ..., dₖ)` se almacena en memoria lineal,
la conversión entre coordenadas e índice lineal requiere operaciones de
división y módulo:

```
Coordenadas → Lineal:  n = Σⱼ iⱼ · strideⱼ        (multiplicación, suma)
Lineal → Coordenadas:  iⱼ = ⌊n / strideⱼ⌋ mod dⱼ  (división, módulo)
```

La segunda operación es costosa cuando `dⱼ` no es potencia de 2.

**Observación:** Si las dimensiones contienen factores no binarios (3, 5, 6, etc.),
la decodificación de coordenadas tiene costo `O(k)` operaciones de división/módulo
por acceso. En iteraciones sobre el tensor, este costo se multiplica por el
número de elementos.

**Hipótesis de ND:** Para ciertos patrones de acceso estructurado sobre tensores
con shapes factorizables, mantener una representación dual (mixta + lineal)
reduce el costo total de operaciones.

### 2.2 Qué NO Resuelve ND

#### ND no mejora la aritmética binaria

ND no propone que base 3 o base 6 sean "mejores" que base 2 para cómputo.
La ejecución final siempre ocurre en hardware binario. ND solo propone que
*ciertas operaciones de indexación* pueden beneficiarse de una representación
intermedia durante el análisis y la generación de código.

```
┌─────────────────────────────────────────────────────────────────┐
│                    FLUJO DE EJECUCIÓN                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   Source Code                                                    │
│       │                                                          │
│       ▼                                                          │
│   ┌─────────────────┐                                           │
│   │  Análisis ND    │  ← Representación mixta (conceptual)      │
│   │  (tiempo de     │                                           │
│   │   compilación)  │                                           │
│   └────────┬────────┘                                           │
│            │                                                     │
│            ▼                                                     │
│   ┌─────────────────┐                                           │
│   │  Código binario │  ← Ejecución real (siempre binario)       │
│   │  (runtime)      │                                           │
│   └─────────────────┘                                           │
│                                                                  │
│   ND NO MODIFICA EL RUNTIME. Solo influye en qué código se genera.
└─────────────────────────────────────────────────────────────────┘
```

#### ND no es un optimizador automático

ND no garantiza mejoras. El MCP (Meta-Cognitive Protocol) *propone* una
representación basada en análisis estático. El compilador puede rechazarla.
Si el análisis falla o es inconcluso, el sistema usa binario estándar.

```
Garantía de ND:
  - Si ND se activa, existe evidencia cuantificable de beneficio
  - Si no hay evidencia, ND NO se activa
  - El comportamiento por defecto es binario
```

#### ND no aplica a operaciones arbitrarias

ND v0.1 tiene scope limitado:

| Dentro de scope | Fuera de scope |
|-----------------|----------------|
| Indexación de tensores | Aritmética de punto flotante |
| Iteración estructurada | Operaciones simbólicas |
| Slicing dimensional | Grafos, árboles, estructuras dinámicas |
| Shapes con factores mixtos | Shapes puramente potencia de 2 |

#### ND no es magia

No existe un "runtime ND" que ejecute operaciones en base 3.
No hay hardware ternario involucrado.
No hay conversión de datos en memoria.

ND es exclusivamente una técnica de *generación de código* que:
1. Analiza patrones de acceso
2. Decide si mantener índices en representación dual durante la iteración
3. Genera código que evita divisiones/módulos innecesarios

### 2.3 Por Qué Es Una Capa de Decisión

#### Arquitectura de Separación de Concerns

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│   ┌─────────────┐      ┌─────────────┐      ┌─────────────┐    │
│   │   Source    │      │     MCP     │      │  Compiler   │    │
│   │   (qué)     │ ───▶ │  (análisis) │ ───▶ │  (cómo)     │    │
│   └─────────────┘      └─────────────┘      └─────────────┘    │
│                              │                     │            │
│                              ▼                     ▼            │
│                        Recomendación          Decisión          │
│                        (advisory)             (final)           │
│                                                                  │
│   El MCP NO ejecuta código. El MCP NO decide unilateralmente.   │
│   El MCP propone. El compilador valida y decide.                │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

#### El MCP No Es Inteligencia Artificial

El término "Meta-Cognitive Protocol" puede sugerir un sistema inteligente.
No lo es. El MCP es un conjunto de reglas determinísticas con:

- Inputs formalizados (AST, shape, patrón de acceso)
- Outputs formalizados (recomendación, justificación, costo estimado)
- Criterios explícitos de activación y rechazo
- Trazabilidad completa de decisiones

```
MCP = Σ reglas determinísticas, no IA

Propiedades garantizadas:
  - Determinismo: f(x) = f(x) siempre
  - Explicabilidad: toda recomendación tiene justificación
  - Auditabilidad: todo trace es reproducible
  - Falsificabilidad: los criterios son verificables
```

### 2.4 Condiciones de Aplicabilidad

ND es aplicable si y solo si TODAS las siguientes condiciones se cumplen:

| # | Condición | Verificación |
|---|-----------|--------------|
| 1 | Shape conocido o acotado en compilación | Análisis de tipos |
| 2 | Al menos una dimensión no es potencia de 2 | Factorización |
| 3 | Patrón de acceso estructurado (loop, slice) | Análisis de AST |
| 4 | Múltiples accesos (≥ break-even) | Conteo estático |
| 5 | Sin operaciones destructoras de estructura | Escaneo de ops |
| 6 | Costo estimado favorable | Modelo de costo |

**Si alguna condición falla, ND no se activa.**

### 2.5 Declaración de Falsificabilidad

ND hace claims verificables. Si alguno de estos se demuestra falso,
la hipótesis de ND requiere revisión:

```
CLAIM 1: Para iteración secuencial sobre tensor (2,3,6), la representación
         mixta reduce operaciones de div/mod en ≥90%.

         Estado: VALIDADO (Experimento ND-E1: 100% reducción)

CLAIM 2: El costo de conversión inicial se amortiza con ≥2 accesos
         cuando se requieren coordenadas.

         Estado: DERIVADO TEÓRICAMENTE, pendiente validación empírica

CLAIM 3: Para shapes puramente potencia de 2, ND no ofrece ventaja
         sobre indexación binaria estándar.

         Estado: ASUMIDO POR DISEÑO (ND no se activa en este caso)
```

### 2.6 Relación con Trabajo Previo

ND no es el primer sistema en considerar bases alternativas:

| Antecedente | Relación con ND |
|-------------|-----------------|
| Setun (computadora ternaria) | ND no propone hardware ternario |
| Balanced ternary (Knuth) | ND usa mixed-radix, no balanced ternary |
| Mixed-radix FFT | Inspiración, pero ND es para indexación general |
| Polyhedral compilation | Complementario, no competidor |

**Diferencia clave:** ND no propone cambiar la representación de *datos*,
solo la representación de *índices* durante análisis/generación de código.

---

## Sección 3: Caso ND-E1 — Validación Empírica de Indexación de Tensores

### Configuración del Experimento

```
Shape:           (2, 3, 6)
Total elementos: 36
Patrón:          Iteración secuencial completa
Métrica:         Conteo de operaciones costosas (div, mod)
```

### Resultados

| Enfoque | Div | Mod | Total costosas | Mul | Add | Total baratas |
|---------|-----|-----|----------------|-----|-----|---------------|
| A1: Binary decode | 72 | 72 | **144** | 0 | 0 | 0 |
| A2: Binary encode | 0 | 0 | 0 | 72 | 72 | 144 |
| B: Mixed-radix | 0 | 0 | **0** | 0 | 36 | 36 |

### Conclusión

- Reducción de operaciones costosas: **100%** (144 → 0)
- Reducción de operaciones totales: **75%** (144 → 36)
- Criterio de éxito (≥30%): **Superado**

### Limitación del Experimento

Caso óptimo sin boundary crossings. La amortización de conversión inicial
requiere análisis separado (ver Sección 4.3).

---

---

## Sección 4: Criterios de No-Activación de ND

### 4.1 Principio Fundamental

> ND debe activarse solo cuando existe evidencia cuantificable de ventaja.
> El modo por defecto es binario; ND es opt-in basado en análisis estático.

### 4.2 Taxonomía de Casos de No-Activación

#### 4.2.1 N1: Shape Incompatible

**Definición:** Un shape es incompatible con ND cuando no ofrece ventaja estructural.

```
CONDICIÓN N1:
  Shape S = (d₁, d₂, ..., dₖ) es INCOMPATIBLE si:
    ∀j: dⱼ = 2^nⱼ para algún nⱼ ≥ 0

  Es decir: todas las dimensiones son potencias de 2.
```

**Razón:** Division y módulo por potencias de 2 son operaciones de shift,
tan baratas como incremento. No hay ventaja en representación mixta.

**Ejemplos:**

| Shape | Factorización | ND Activado |
|-------|---------------|-------------|
| (2, 4, 8) | 2¹ × 2² × 2³ | NO — todo potencia de 2 |
| (2, 3, 8) | 2¹ × 3¹ × 2³ | SÍ — factor 3 presente |
| (4, 9, 16) | 2² × 3² × 2⁴ | SÍ — factor 3 presente |
| (8, 8, 8) | 2³ × 2³ × 2³ | NO — todo potencia de 2 |

#### 4.2.2 N2: Operación de Acceso Único

**Definición:** Acceso aislado sin iteración ni reutilización.

```
CONDICIÓN N2:
  Operación O tiene ACCESO ÚNICO si:
    - No está dentro de un loop
    - El índice no se reutiliza en operaciones posteriores
    - No hay slicing ni broadcasting involucrado
```

**Razón:** El costo de conversión (si es necesaria) no se amortiza.

**Ejemplo de rechazo:**

```python
# Acceso único — ND no conviene
value = T[1, 2, 4]
return value * 2
```

**Ejemplo de aceptación:**

```python
# Acceso en loop — ND sí conviene
for i in range(T.shape[0]):
    process(T[i, :, :])
```

#### 4.2.3 N3: Shape Dinámico Sin Cotas

**Definición:** Shape no conocido en tiempo de compilación y sin restricciones.

```
CONDICIÓN N3:
  Shape S es DINÁMICO SIN COTAS si:
    - Al menos un dⱼ es variable de runtime
    - No existe anotación de tipo que acote dⱼ
    - No existe assert o contrato que restrinja dⱼ
```

**Razón:** Sin conocer el shape, no se puede determinar el sistema mixto
ni preasignar estructuras de dígitos.

**Ejemplo de rechazo:**

```python
def process(T):  # Shape completamente desconocido
    ...
```

**Ejemplo de aceptación:**

```python
def process(T: Tensor[2, 3, int]):  # Primeras dims fijas
    assert T.shape[2] <= 1000       # Cota explícita
    ...
```

#### 4.2.4 N4: Operaciones Destructoras de Estructura

**Definición:** Operaciones que eliminan la correspondencia índice ↔ coordenadas.

```
CONDICIÓN N4:
  Operación O es DESTRUCTORA DE ESTRUCTURA si:
    - Boolean indexing: T[mask]
    - Scatter/gather con índices arbitrarios
    - Reshape incompatible (ver Teorema 2.3 previo)
    - Flatten sin reshape posterior estructurado
```

**Razón:** Post-operación, los índices no tienen semántica dimensional.

**Lista de operaciones destructoras:**

| Operación | Por qué destruye estructura |
|-----------|---------------------------|
| `T[bool_mask]` | Output shape depende de valores, no de estructura |
| `T.flatten()` | Reduce a 1D, pierde todas las dimensiones |
| `T.reshape(incompatible)` | No existe partición válida de dimensiones |
| `gather(T, arbitrary_indices)` | Patrón de acceso no predecible |
| `T.nonzero()` | Índices de salida dependen de contenido |

#### 4.2.5 N5: Costo Estimado Desfavorable

**Definición:** Análisis de costo indica que ND es más costoso.

```
CONDICIÓN N5:
  ND es DESFAVORABLE si:
    C_nd > C_bin × (1 + ε)

  donde:
    C_nd  = costo estimado con representación mixta
    C_bin = costo estimado con representación binaria
    ε     = margen de tolerancia (default: 0.10)
```

**Fórmula de costo simplificada:**

```
C_nd = C_conversion_inicial + n_accesos × C_acceso_mixto
C_bin = n_accesos × C_acceso_binario

C_conversion_inicial = 2k operaciones costosas (k = dimensiones)
C_acceso_mixto ≈ 1 operación barata (incremento)
C_acceso_binario ≈ 2k operaciones costosas (si necesita coords)
                 ≈ 2k operaciones baratas (si solo necesita lineal)
```

**Punto de equilibrio:**

```
C_nd = C_bin
2k + n × 1 = n × 2k
2k = n × (2k - 1)
n = 2k / (2k - 1)

Para k = 3: n = 6/5 = 1.2 accesos
Para k = 5: n = 10/9 = 1.1 accesos

Conclusión: Con más de 2 accesos, ND ya es favorable si se necesitan coords.
```

### 4.3 Tabla de Decisión Rápida

| Condición | Verificación | Decisión |
|-----------|--------------|----------|
| Shape todo potencias de 2 | Estática | NO activar ND |
| Acceso único sin loop | Estática | NO activar ND |
| Shape dinámico sin cotas | Estática | NO activar ND |
| Operación destructora presente | Estática | Boundary a binario |
| Costo estimado > threshold | Estática | NO activar ND |
| Loop con ≥2 iteraciones | Estática | Candidato a ND |
| Shape con factores no-2 | Estática | Candidato a ND |

### 4.4 Diagrama de Decisión

```
                    ┌─────────────────┐
                    │  Analizar Shape │
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │ ¿Todo potencia  │───YES───▶ NO ACTIVAR ND
                    │    de 2?        │
                    └────────┬────────┘
                             │NO
                    ┌────────▼────────┐
                    │ ¿Shape dinámico │───YES───▶ ¿Tiene cotas?
                    │   sin cotas?    │              │
                    └────────┬────────┘              │NO
                             │NO                     ▼
                             │              NO ACTIVAR ND
                    ┌────────▼────────┐
                    │ ¿Acceso único   │───YES───▶ NO ACTIVAR ND
                    │   sin loop?     │
                    └────────┬────────┘
                             │NO
                    ┌────────▼────────┐
                    │ ¿Contiene op    │───YES───▶ BOUNDARY +
                    │  destructora?   │           MODO HÍBRIDO
                    └────────┬────────┘
                             │NO
                    ┌────────▼────────┐
                    │ ¿Costo_ND >     │───YES───▶ NO ACTIVAR ND
                    │  Costo_bin×1.1? │
                    └────────┬────────┘
                             │NO
                             ▼
                    ┌─────────────────┐
                    │   ACTIVAR ND    │
                    └─────────────────┘
```

---

## Sección 5: Contrato MCP → Compilador

### 5.1 Principios del Contrato

1. **MCP es advisory**: El MCP propone, el compilador decide
2. **Transparencia**: Toda recomendación incluye justificación auditable
3. **Determinismo**: Mismos inputs producen mismos outputs
4. **Fail-safe**: Ante incertidumbre, recomendar binario

### 5.2 Interfaz Formal

```
┌─────────────────────────────────────────────────────────────────────┐
│                     CONTRATO MCP-COMPILER v0.1                       │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ENTRADA (MCP recibe del front-end):                                │
│  ─────────────────────────────────────                              │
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
│  SALIDA (MCP entrega al compilador):                                │
│  ───────────────────────────────────                                │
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
│    "trace_id": UUID  // Para auditoría                              │
│  }                                                                   │
│                                                                      │
│  CÓDIGOS DE RECHAZO (RejectionCode):                                │
│  ───────────────────────────────────                                │
│  N1_SHAPE_INCOMPATIBLE     // Todo potencias de 2                   │
│  N2_SINGLE_ACCESS          // Acceso único sin loop                 │
│  N3_DYNAMIC_UNBOUNDED      // Shape dinámico sin cotas              │
│  N4_DESTRUCTIVE_OP         // Operación destructora                 │
│  N5_COST_UNFAVORABLE       // Costo estimado desfavorable           │
│  N6_ANALYSIS_TIMEOUT       // Timeout en análisis                   │
│  N7_INSUFFICIENT_INFO      // Información insuficiente              │
│                                                                      │
│  CÓDIGOS DE RAZÓN (ReasonCode):                                     │
│  ──────────────────────────────                                     │
│  DIVISIBILITY              // Base divide naturalmente              │
│  PERIODICITY               // Patrón periódico explotable           │
│  SYMMETRY                  // Simetría dimensional                  │
│  SPARSITY                  // Representación más compacta           │
│  ALGEBRAIC_CLOSURE         // Operaciones cerradas en base          │
│  ITERATION_PATTERN         // Patrón de iteración favorable         │
│  NO_ADVANTAGE              // Sin ventaja detectada                 │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 5.3 Garantías del Contrato

#### Garantías del MCP hacia el Compilador:

| Garantía | Descripción | Verificable |
|----------|-------------|-------------|
| G1: Completitud | Siempre retorna respuesta (nunca null) | Sí |
| G2: Determinismo | f(x) = f(x) para todo x | Sí |
| G3: Timeout acotado | Respuesta en < T_max ms | Sí |
| G4: Justificación | Si activate_nd=true, justification no vacía | Sí |
| G5: Honestidad | Si confidence > 0.5, counter_arguments presente | Sí |
| G6: Consistencia | rejection_reason ↔ activate_nd=false | Sí |

#### Garantías del Compilador hacia el MCP:

| Garantía | Descripción |
|----------|-------------|
| C1: Input válido | AST bien formado, shape_info consistente |
| C2: Contexto completo | Toda información disponible es proporcionada |
| C3: Respeto al rechazo | Si rejection_reason ≠ null, no forzar ND |

### 5.4 Protocolo de Interacción

```
SECUENCIA NORMAL:

  Compiler                           MCP
     │                                │
     │  ───── MCPRequest ──────▶      │
     │         (operation_ast,        │
     │          shape_info,           │
     │          access_pattern)       │
     │                                │
     │                         [Análisis]
     │                                │
     │  ◀───── MCPResponse ─────      │
     │         (recommendation,       │
     │          cost_estimate,        │
     │          justification)        │
     │                                │
  [Decisión final]                    │
     │                                │
     │  ───── MCPAck ───────▶         │  (opcional, para logging)
     │         (accepted: bool,       │
     │          override_reason)      │
     │                                │


SECUENCIA CON TIMEOUT:

  Compiler                           MCP
     │                                │
     │  ───── MCPRequest ──────▶      │
     │                                │
     │                         [Análisis...]
     │                                │
     │         (T_max alcanzado)      │
     │                                │
     │  ◀───── MCPResponse ─────      │
     │         (activate_nd: false,   │
     │          rejection_reason:     │
     │            N6_ANALYSIS_TIMEOUT,│
     │          partial_result: ...)  │
     │                                │
```

### 5.5 Ejemplo de Interacción Completa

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

## Sección 6: Criterios de Activación

### 6.1 Definición de Activación

> **Activación ND** es la decisión del compilador de usar representación
> mixta para una operación o región de código, basada en recomendación
> del MCP y validación de invariantes.

### 6.2 Criterios Positivos (Todos deben cumplirse)

```
CRITERIO A1: Shape con factores no-2
────────────────────────────────────
  ∃j: dⱼ no es potencia de 2

  Verificación: Factorizar cada dimensión, detectar primos ≠ 2


CRITERIO A2: Patrón de acceso estructurado
──────────────────────────────────────────
  access_pattern.type ∈ {"sequential", "strided"}
  ∧ access_pattern.in_loop = true

  Verificación: Análisis de AST del loop


CRITERIO A3: Multiplicidad de accesos
─────────────────────────────────────
  access_pattern.estimated_accesses ≥ break_even_accesses

  donde break_even_accesses = ⌈conversion_overhead / savings_per_access⌉

  Verificación: Contar accesos estáticamente o usar cota inferior


CRITERIO A4: Ausencia de operaciones destructoras
─────────────────────────────────────────────────
  ∀ op ∈ region: op ∉ DESTRUCTIVE_OPS

  donde DESTRUCTIVE_OPS = {boolean_index, flatten, incompatible_reshape, ...}

  Verificación: Escanear AST de la región


CRITERIO A5: Shape estático o acotado
─────────────────────────────────────
  shape_info.dims ≠ "dynamic"
  ∨ shape_info.bounds ≠ null

  Verificación: Análisis de tipos o aserciones
```

### 6.3 Fórmula de Activación

```
ACTIVAR_ND(op) = A1(op) ∧ A2(op) ∧ A3(op) ∧ A4(op) ∧ A5(op)
                 ∧ ¬N1(op) ∧ ¬N2(op) ∧ ¬N3(op) ∧ ¬N4(op) ∧ ¬N5(op)

donde:
  A1-A5 = criterios positivos (deben cumplirse)
  N1-N5 = criterios negativos (deben NO cumplirse)
```

### 6.4 Tabla de Precedencia

Cuando hay conflicto entre criterios, aplicar esta precedencia:

| Prioridad | Criterio | Efecto |
|-----------|----------|--------|
| 1 (máxima) | N4: Operación destructora | Forzar boundary a binario |
| 2 | N3: Shape dinámico sin cotas | Rechazar ND |
| 3 | N1: Shape todo potencias de 2 | Rechazar ND |
| 4 | N5: Costo desfavorable | Rechazar ND |
| 5 | N2: Acceso único | Rechazar ND |
| 6 (mínima) | A1-A5: Criterios positivos | Activar ND si todos cumplen |

### 6.5 Niveles de Confianza

El MCP asigna niveles de confianza a sus recomendaciones:

| Nivel | Rango | Interpretación | Acción del Compilador |
|-------|-------|----------------|----------------------|
| Alto | [0.8, 1.0] | Evidencia fuerte | Aceptar recomendación |
| Medio | [0.5, 0.8) | Evidencia parcial | Aceptar con logging |
| Bajo | [0.3, 0.5) | Evidencia débil | Revisar manualmente |
| Mínimo | [0.0, 0.3) | Sin evidencia | Rechazar, usar binario |

### 6.6 Políticas del Compilador

El compilador puede configurar su política de aceptación:

```
POLÍTICA CONSERVADORA (default):
  Aceptar si confidence ≥ 0.7
  Requiere A1 ∧ A2 ∧ A3 ∧ A4 ∧ A5
  Margen de costo ε = 0.20 (20% tolerancia)

POLÍTICA BALANCEADA:
  Aceptar si confidence ≥ 0.5
  Requiere A1 ∧ A3 ∧ (A2 ∨ A4)
  Margen de costo ε = 0.10 (10% tolerancia)

POLÍTICA AGRESIVA:
  Aceptar si confidence ≥ 0.3
  Requiere A1 ∧ A3
  Margen de costo ε = 0.05 (5% tolerancia)

POLÍTICA EXPERIMENTAL:
  Aceptar siempre que confidence > 0
  Sin requisitos adicionales
  Logging obligatorio para análisis post-hoc
```

### 6.7 Ejemplo de Evaluación de Criterios

```
OPERACIÓN: Iteración sobre tensor T de shape (2, 3, 6)

EVALUACIÓN DE CRITERIOS POSITIVOS:
┌──────┬─────────────────────────────────────────────┬────────┐
│ Crit │ Evaluación                                  │ Result │
├──────┼─────────────────────────────────────────────┼────────┤
│ A1   │ dims = [2, 3, 6]                            │   ✓    │
│      │ 3 no es potencia de 2                       │        │
│      │ 6 = 2×3, contiene factor 3                  │        │
├──────┼─────────────────────────────────────────────┼────────┤
│ A2   │ access_pattern.type = "sequential"          │   ✓    │
│      │ access_pattern.in_loop = true               │        │
├──────┼─────────────────────────────────────────────┼────────┤
│ A3   │ estimated_accesses = 36                     │   ✓    │
│      │ break_even_accesses = 2                     │        │
│      │ 36 ≥ 2                                      │        │
├──────┼─────────────────────────────────────────────┼────────┤
│ A4   │ No hay boolean_index, flatten, etc.         │   ✓    │
├──────┼─────────────────────────────────────────────┼────────┤
│ A5   │ dims = [2, 3, 6] (estático)                 │   ✓    │
└──────┴─────────────────────────────────────────────┴────────┘

EVALUACIÓN DE CRITERIOS NEGATIVOS:
┌──────┬─────────────────────────────────────────────┬────────┐
│ Crit │ Evaluación                                  │ Result │
├──────┼─────────────────────────────────────────────┼────────┤
│ N1   │ 3 no es potencia de 2 → shape compatible    │   ✗    │
├──────┼─────────────────────────────────────────────┼────────┤
│ N2   │ Está en loop → no es acceso único          │   ✗    │
├──────┼─────────────────────────────────────────────┼────────┤
│ N3   │ Shape estático → no aplica                  │   ✗    │
├──────┼─────────────────────────────────────────────┼────────┤
│ N4   │ Sin operaciones destructoras                │   ✗    │
├──────┼─────────────────────────────────────────────┼────────┤
│ N5   │ nd_cost (36) < binary_cost (144) × 1.1     │   ✗    │
└──────┴─────────────────────────────────────────────┴────────┘

DECISIÓN FINAL:
  ACTIVAR_ND = (A1∧A2∧A3∧A4∧A5) ∧ ¬(N1∨N2∨N3∨N4∨N5)
             = (✓∧✓∧✓∧✓∧✓) ∧ ¬(✗∨✗∨✗∨✗∨✗)
             = true ∧ ¬false
             = true

  → ACTIVAR ND con representación mixta (2, 3, 6)
```

---

## Sección 7: Invariantes del Compilador

### 7.1 Principio Fundamental

> **ND es una optimización opcional que no puede alterar la semántica del programa.**
> El compilador debe garantizar que activar o desactivar ND produce resultados
> idénticos. ND es ignorable, determinista y semánticamente neutro.

### 7.2 Invariantes Formales

#### Invariante I1: Neutralidad Semántica

```
INVARIANTE I1 (Neutralidad Semántica):
────────────────────────────────────────

∀ programa P, ∀ input I:
  eval(compile(P, nd=true), I) = eval(compile(P, nd=false), I)

Definición:
  El resultado observable de un programa compilado con ND activado
  es idéntico al resultado del mismo programa compilado sin ND.

Consecuencias:
  - ND no puede cambiar valores computados
  - ND no puede cambiar orden de efectos secundarios
  - ND no puede cambiar excepciones lanzadas
  - ND no puede cambiar terminación (si P termina, P_nd termina con mismo resultado)

Verificación:
  - Testing: mismos tests pasan con nd=true y nd=false
  - Formal: bisimulación entre código generado
```

#### Invariante I2: Ignorabilidad

```
INVARIANTE I2 (Ignorabilidad):
──────────────────────────────

∀ recomendación R del MCP:
  El compilador puede rechazar R sin violar correctitud.

Definición:
  ND es siempre opcional. El compilador puede:
  - Ignorar todas las recomendaciones del MCP
  - Ignorar recomendaciones selectivamente
  - Desactivar ND completamente

Consecuencias:
  - No existe operación que REQUIERA ND para ser correcta
  - El modo por defecto (binario) es siempre válido
  - Ningún error de compilación depende de ND

Formalización:
  Sea R = MCP(op) la recomendación para operación op.
  Sea C_nd = compile(op, R) el código con ND.
  Sea C_bin = compile(op, binary) el código sin ND.

  Entonces:
    semantics(C_nd) = semantics(C_bin)
```

#### Invariante I3: Determinismo

```
INVARIANTE I3 (Determinismo):
─────────────────────────────

∀ input X al MCP:
  MCP(X) = MCP(X)  (idempotencia)

∀ secuencia de inputs X₁, X₂, ..., Xₙ:
  MCP aplicado en cualquier orden produce mismas recomendaciones individuales.

Definición:
  El MCP es una función pura. No tiene estado interno mutable,
  no depende de tiempo, no usa randomness.

Consecuencias:
  - Compilaciones repetidas producen mismo código
  - El análisis es reproducible
  - Los traces son verificables

Prohibiciones:
  - No random() en decisiones
  - No timestamps en heurísticas
  - No estado global mutable
  - No dependencia de orden de análisis de operaciones independientes
```

#### Invariante I4: Correspondencia de Índices

```
INVARIANTE I4 (Correspondencia de Índices):
───────────────────────────────────────────

∀ tensor T de shape S = (d₁, ..., dₖ):
∀ coordenadas válidas (i₁, ..., iₖ):
∀ índice lineal n:

  Si (i₁, ..., iₖ) corresponde a n en linearización row-major,
  entonces:
    T_nd[i₁, ..., iₖ] accede al mismo elemento que T_bin[n]

Definición:
  La representación mixta debe ser isomorfa a la representación binaria.
  Todo acceso en sistema mixto debe corresponder exactamente al mismo
  elemento de memoria que el acceso equivalente en sistema binario.

Formalización:
  Sea φ: R_mix → N la función de linearización.
  Sea ψ: N → R_mix la función de decodificación.

  Entonces:
    φ(ψ(n)) = n           ∀ n ∈ [0, |T| - 1]
    ψ(φ(c)) = c           ∀ c ∈ R_mix válido

  Y para accesos:
    memory_address(T, φ(c)) = memory_address(T, n)
    cuando φ(c) = n
```

#### Invariante I5: Acotación de Overhead

```
INVARIANTE I5 (Acotación de Overhead):
──────────────────────────────────────

∀ operación op donde ND se activa:
  overhead_nd(op) ≤ ε × cost_bin(op) + C_fixed

  donde:
    ε = margen de overhead permitido (configurable, default 0.1)
    C_fixed = costo fijo de setup (constante conocida)

Definición:
  ND no puede degradar el rendimiento más allá de un margen conocido.
  Si el overhead estimado excede el umbral, ND no se activa.

Consecuencias:
  - ND nunca empeora drásticamente el rendimiento
  - El peor caso es cuantificable
  - La regresión de rendimiento está acotada

Verificación:
  - Análisis de costo antes de activación
  - Benchmark post-compilación (opcional)
```

#### Invariante I6: Consistencia de Zonas

```
INVARIANTE I6 (Consistencia de Zonas):
──────────────────────────────────────

∀ punto p en el programa:
  repr(p) ∈ {R_mix, R_bin}  (exactamente una representación)

∀ zona Z:
  ∀ p, q ∈ Z: repr(p) = repr(q)  (homogeneidad interna)

∀ boundary B entre zonas Z₁ y Z₂:
  ∃ conversión explícita en B

Definición:
  En cualquier punto del programa, los índices de tensor tienen
  exactamente una representación. No hay estados ambiguos.
  Las transiciones entre representaciones son explícitas.

Consecuencias:
  - No hay "índices parcialmente convertidos"
  - Todo boundary tiene costo conocido
  - El flujo de representaciones es rastreable
```

### 7.3 Invariantes de Seguridad

```
INVARIANTE S1 (Sin Acceso Fuera de Límites):
────────────────────────────────────────────

∀ índice i generado por ND:
  0 ≤ i < size(T)

Definición:
  ND no puede generar índices que accedan fuera del tensor.
  La representación mixta debe respetar los rangos de cada dimensión.

Verificación:
  - Chequeo de rangos en dígitos: 0 ≤ digitⱼ < dⱼ
  - Chequeo de linealización: 0 ≤ φ(digits) < ∏dⱼ


INVARIANTE S2 (Sin Overflow en Aritmética de Índices):
──────────────────────────────────────────────────────

∀ operación aritmética sobre índices mixtos:
  El resultado está dentro del rango representable.

Definición:
  Las operaciones de incremento, carry propagation, etc., no pueden
  producir overflow no detectado.

Manejo de overflow:
  - Incremento más allá del tensor: retornar "fin de iteración"
  - Decremento más allá de cero: error o saturación a cero
```

### 7.4 Propiedades Derivadas

De los invariantes anteriores se derivan las siguientes propiedades:

```
PROPIEDAD D1: ND es una Optimización Pura
─────────────────────────────────────────
  De I1 (neutralidad) + I2 (ignorabilidad):

  ND solo afecta rendimiento, nunca correctitud.
  Desactivar ND globalmente es siempre seguro.


PROPIEDAD D2: Compilación Reproducible
──────────────────────────────────────
  De I3 (determinismo):

  Dado el mismo source y misma configuración,
  el código generado es idéntico byte a byte.


PROPIEDAD D3: Testing Invariante
────────────────────────────────
  De I1 + D1:

  Todo test que pasa con ND desactivado debe pasar con ND activado.
  (Contrarecíproco: si un test falla solo con ND, hay un bug en ND.)


PROPIEDAD D4: Fallback Seguro
─────────────────────────────
  De I2 + I5:

  Ante cualquier duda, incertidumbre o timeout,
  el compilador puede usar binario sin penalidad semántica.
```

### 7.5 Matriz de Verificación

| Invariante | Verificación Estática | Verificación Dinámica | Testing |
|------------|----------------------|----------------------|---------|
| I1: Neutralidad | Bisimulación de IR | Comparación de outputs | ✓ |
| I2: Ignorabilidad | Por construcción | N/A | ✓ |
| I3: Determinismo | Análisis de pureza | Hash de outputs | ✓ |
| I4: Correspondencia | Prueba de isomorfismo | Verificación de accesos | ✓ |
| I5: Acotación | Modelo de costo | Benchmark | ✓ |
| I6: Consistencia | Análisis de flujo | Instrumentación | ✓ |
| S1: Límites | Análisis de rangos | Bounds checking | ✓ |
| S2: Overflow | Análisis de rangos | Runtime checks (debug) | ✓ |

### 7.6 Contrato de Verificación

```
┌─────────────────────────────────────────────────────────────────────┐
│              CONTRATO DE VERIFICACIÓN DE INVARIANTES                 │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ANTES DE RELEASE:                                                  │
│  ─────────────────                                                  │
│  □ I1 verificado: test suite completa pasa con nd=true y nd=false   │
│  □ I3 verificado: compilación repetida produce mismo hash          │
│  □ I4 verificado: tests de correspondencia de índices pasan        │
│  □ S1 verificado: no hay accesos fuera de límites en tests         │
│                                                                      │
│  EN CADA COMPILACIÓN:                                               │
│  ────────────────────                                               │
│  □ I2 garantizado: fallback a binario siempre disponible           │
│  □ I5 verificado: modelo de costo evaluado antes de activación     │
│  □ I6 verificado: análisis de flujo de representaciones            │
│                                                                      │
│  EN MODO DEBUG:                                                     │
│  ──────────────                                                     │
│  □ S1 runtime: bounds checking activo                               │
│  □ S2 runtime: overflow checking activo                             │
│  □ I4 runtime: verificación de correspondencia en cada acceso      │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 7.7 Ejemplo de Violación y Detección

```
ESCENARIO: Bug hipotético donde ND genera índice incorrecto

CÓDIGO:
  T = Tensor(shape=(2, 3, 6))
  for i, j, k in iterate_nd(T):
      result += T[i, j, k]

BUG: La función iterate_nd tiene un off-by-one en carry propagation.
     En la iteración 18, genera (1, 0, 1) en lugar de (1, 0, 0).

DETECCIÓN POR INVARIANTES:

  I1 (Neutralidad):
    → Test falla: resultado con nd=true ≠ resultado con nd=false
    → Detectado en CI

  I4 (Correspondencia):
    → φ(1, 0, 1) = 19, pero iteración 18 debería acceder a índice 18
    → Detectado por test de correspondencia

  S1 (Límites):
    → Si el bug generara (2, 0, 0), accedería fuera del tensor
    → Detectado por bounds checking en modo debug

RESOLUCIÓN:
  El invariante más rápido en detectar es I1 (neutralidad semántica)
  porque cualquier diferencia en resultado dispara el test.
```

### 7.8 Resumen de Garantías

```
┌─────────────────────────────────────────────────────────────────────┐
│                     GARANTÍAS DE ND AL COMPILADOR                    │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  1. IGNORABLE                                                       │
│     El compilador puede rechazar cualquier recomendación de ND.     │
│     No existe código que requiera ND para ser correcto.             │
│                                                                      │
│  2. DETERMINISTA                                                    │
│     Mismos inputs → mismos outputs. Sin randomness, sin estado.     │
│     Compilaciones repetidas son idénticas.                          │
│                                                                      │
│  3. SEMÁNTICAMENTE NEUTRO                                           │
│     ND no cambia el significado del programa.                       │
│     Solo afecta rendimiento, nunca correctitud.                     │
│                                                                      │
│  4. ACOTADO                                                         │
│     El overhead de ND está limitado por configuración.              │
│     El peor caso es conocido y aceptable.                           │
│                                                                      │
│  5. VERIFICABLE                                                     │
│     Todos los invariantes son chequeables.                          │
│     Testing, análisis estático, y verificación runtime disponibles. │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Resumen de Secciones Completadas

| Sección | Contenido | Estado |
|---------|-----------|--------|
| Sección 1 | Abstract | ✓ Completo |
| Sección 2 | Motivación y Delimitación | ✓ Completo |
| Sección 3 | Caso ND-E1 (Validación empírica) | ✓ Completo |
| Sección 4 | Criterios de No-Activación | ✓ Completo |
| Sección 5 | Contrato MCP → Compilador | ✓ Completo |
| Sección 6 | Criterios de Activación | ✓ Completo |
| Sección 7 | Invariantes del Compilador | ✓ Completo |

---

## Sección 8: Limitaciones, Riesgos y Trabajo Futuro

### 8.1 Limitaciones Explícitas de ND v0.1

#### 8.1.1 Limitaciones de Scope

| Limitación | Descripción | Implicación |
|------------|-------------|-------------|
| **Solo indexación de tensores** | ND v0.1 no aborda aritmética general, operaciones de punto flotante, ni cómputo simbólico | El dominio de aplicación es estrecho |
| **Solo shapes estáticos o acotados** | Shapes completamente dinámicos no son soportados | Excluye casos donde el shape se conoce solo en runtime sin cotas |
| **Solo patrones estructurados** | Accesos aleatorios, scatter/gather, boolean indexing quedan fuera | La mayoría de operaciones "irregulares" no se benefician |
| **Solo factores 2, 3 y 6** | v0.1 no generaliza a otros primos (5, 7, etc.) | La teoría es extensible pero no está validada |

#### 8.1.2 Limitaciones Técnicas

```
L1: Sin implementación de compilador
────────────────────────────────────
  ND v0.1 es un diseño conceptual. No existe compilador que implemente
  el protocolo MCP ni la generación de código con representación mixta.

  Estado: Solo experimento Python instrumentado (ND-E1).


L2: Sin validación en hardware real
───────────────────────────────────
  Las métricas de costo asumen un modelo simplificado donde
  división/módulo son "costosos" y suma/multiplicación son "baratos".

  No se ha medido en:
  - CPUs específicos (x86, ARM, RISC-V)
  - GPUs
  - Aceleradores de tensores (TPU, etc.)

  El ratio real de costos puede diferir del modelo.


L3: Sin análisis de efectos de caché
────────────────────────────────────
  El modelo de costo cuenta operaciones aritméticas pero ignora:
  - Localidad de caché
  - Prefetching
  - Alineación de memoria
  - Efectos de branch prediction

  Estos factores pueden dominar el rendimiento real.


L4: Sin integración con frameworks existentes
─────────────────────────────────────────────
  No se ha estudiado cómo ND interactuaría con:
  - NumPy, PyTorch, TensorFlow
  - LLVM, GCC
  - Lenguajes existentes (Python, Rust, Julia)

  La integración puede ser no trivial o imposible.
```

#### 8.1.3 Limitaciones Conceptuales

```
L5: Hipótesis central no generalizada
─────────────────────────────────────
  ND-E1 valida UN caso: iteración secuencial sobre tensor (2,3,6).

  No está validado para:
  - Otros shapes
  - Otros patrones de acceso
  - Combinaciones de operaciones
  - Tensores de alto rango (k > 5)


L6: MCP es heurístico, no óptimo
────────────────────────────────
  El MCP propone basándose en reglas derivadas de análisis manual.
  No hay garantía de que las reglas capturen todos los casos beneficiosos
  ni que rechacen todos los casos perjudiciales.

  El confidence score no es una probabilidad calibrada.


L7: Trade-off de complejidad no cuantificado
────────────────────────────────────────────
  ND añade complejidad al compilador. No se ha evaluado si el beneficio
  justifica esta complejidad frente a alternativas más simples
  (ej: strength reduction, loop unrolling estándar).
```

### 8.2 Supuestos No Validados

| # | Supuesto | Estado | Riesgo si es Falso |
|---|----------|--------|-------------------|
| S1 | División y módulo por no-potencia-de-2 son significativamente más costosos que por potencia de 2 | Plausible, no medido en hardware específico | El beneficio de ND desaparece |
| S2 | El overhead de mantener representación dual es menor que el costo de decodificación repetida | Derivado teóricamente, no medido | ND podría ser contraproducente |
| S3 | Los patrones de acceso estructurado son comunes en código real | Asumido, no estudiado empíricamente | ND aplicaría raramente |
| S4 | El análisis estático de shapes es factible en lenguajes reales | Asumido | Requeriría anotaciones de tipos extensivas |
| S5 | El MCP puede ejecutarse en tiempo de compilación aceptable | Asumido | Compilación podría ser demasiado lenta |
| S6 | Los shapes con factores no-2 son comunes en aplicaciones reales | Asumido | ND aplicaría solo a casos artificiales |

### 8.3 Riesgos Técnicos

#### 8.3.1 Riesgos de Viabilidad

```
RIESGO R1: Irrelevancia Práctica
────────────────────────────────
Probabilidad: Media
Impacto: Alto

Descripción:
  Es posible que el beneficio teórico de ND no se traduzca en mejoras
  medibles en aplicaciones reales debido a:
  - Dominancia de otros cuellos de botella (memoria, I/O)
  - Optimizaciones existentes en compiladores que logran lo mismo
  - Rareza de los patrones de acceso que ND optimiza

Mitigación:
  - Identificar aplicaciones reales candidatas antes de implementar
  - Medir baseline en aplicaciones existentes
  - Definir criterio de éxito mínimo (ej: ≥5% mejora en caso real)


RIESGO R2: Complejidad de Implementación
────────────────────────────────────────
Probabilidad: Alta
Impacto: Medio

Descripción:
  Implementar ND en un compilador real puede requerir:
  - Modificaciones profundas al IR
  - Nuevos passes de análisis
  - Integración con sistemas de tipos existentes
  - Mantenimiento continuo

  El costo de implementación puede exceder el beneficio.

Mitigación:
  - Comenzar con prototipo standalone, no integrado
  - Evaluar costo/beneficio antes de integración completa
  - Considerar implementación como plugin opcional


RIESGO R3: Interacción con Otras Optimizaciones
───────────────────────────────────────────────
Probabilidad: Media
Impacto: Medio

Descripción:
  ND podría interferir con optimizaciones existentes:
  - Vectorización (SIMD)
  - Loop tiling
  - Polyhedral transformations
  - Autovectorización

  La interacción puede ser negativa o impredecible.

Mitigación:
  - Estudiar interacción antes de combinar
  - Definir orden de aplicación de optimizaciones
  - Permitir desactivación selectiva
```

#### 8.3.2 Riesgos de Correctitud

```
RIESGO R4: Bugs en Lógica de Carry
──────────────────────────────────
Probabilidad: Media
Impacto: Alto

Descripción:
  La propagación de carry en aritmética de base mixta es sutil.
  Errores off-by-one o en condiciones de borde podrían causar
  accesos incorrectos silenciosos.

Mitigación:
  - Testing exhaustivo de casos borde
  - Verificación formal de algoritmos de carry
  - Bounds checking obligatorio en modo debug


RIESGO R5: Violación de Invariantes en Casos Borde
──────────────────────────────────────────────────
Probabilidad: Baja
Impacto: Alto

Descripción:
  Casos no considerados podrían violar I1 (neutralidad semántica):
  - Overflow de enteros
  - Shapes degenerados (dimensiones de tamaño 1)
  - Tensores vacíos

Mitigación:
  - Enumerar y testear casos borde explícitamente
  - Rechazar casos degenerados en MCP
```

### 8.4 Trabajo Futuro

#### 8.4.1 Líneas de Investigación Teórica

```
T1: Formalización Matemática Completa
─────────────────────────────────────
Objetivo:
  Desarrollar una teoría formal de sistemas de numeración mixta
  aplicados a indexación de tensores.

Preguntas abiertas:
  - ¿Existe un teorema general que caracterice cuándo la representación
    mixta es ventajosa?
  - ¿Cuál es la complejidad computacional de decidir la activación óptima?
  - ¿Existe una representación canónica para shapes arbitrarios?

Estado: No iniciado.


T2: Análisis de Complejidad del MCP
───────────────────────────────────
Objetivo:
  Caracterizar la complejidad computacional del análisis del MCP.

Preguntas abiertas:
  - ¿El análisis de patrones de acceso es decidible en tiempo polinomial?
  - ¿Qué aproximaciones son necesarias para shapes dinámicos?

Estado: No iniciado.


T3: Extensión a Otros Primos
────────────────────────────
Objetivo:
  Generalizar la teoría de v0.1 (solo 2, 3, 6) a primos arbitrarios.

Preguntas abiertas:
  - ¿Los beneficios se mantienen para factores como 5, 7, 11?
  - ¿Existe un límite práctico al número de factores distintos?

Estado: No iniciado.
```

#### 8.4.2 Líneas de Investigación de Compilador

```
C1: Prototipo de Generación de Código
─────────────────────────────────────
Objetivo:
  Implementar un generador de código mínimo que produzca código
  ejecutable con representación mixta.

Entregable:
  - Compilador toy para un sublenguaje de tensores
  - Benchmark contra baseline binario

Prerrequisito: Validación de supuestos S1, S2.
Estado: No iniciado.


C2: Integración con LLVM/MLIR
─────────────────────────────
Objetivo:
  Explorar si ND puede implementarse como un pass de LLVM o
  un dialecto de MLIR.

Preguntas abiertas:
  - ¿El IR de LLVM puede representar índices mixtos?
  - ¿MLIR tiene abstracciones adecuadas para este análisis?

Prerrequisito: C1.
Estado: No iniciado.


C3: Análisis de Interacción con Vectorización
─────────────────────────────────────────────
Objetivo:
  Estudiar si ND es compatible con vectorización SIMD.

Preguntas abiertas:
  - ¿La representación mixta impide vectorización?
  - ¿Puede diseñarse una variante que preserve vectorización?

Estado: No iniciado.
```

#### 8.4.3 Líneas de Investigación Experimental

```
E1: Validación de Supuesto S1 (Costo de División)
─────────────────────────────────────────────────
Objetivo:
  Medir el costo real de división/módulo vs shift en hardware específico.

Método:
  - Microbenchmarks en x86-64, ARM64
  - Medir latencia y throughput de div vs shift
  - Considerar efectos de pipelining

Entregable:
  - Tabla de costos por arquitectura
  - Validación o refutación de S1

Estado: No iniciado.


E2: Experimento ND-E2 (Amortización con Boundaries)
───────────────────────────────────────────────────
Objetivo:
  Validar que el costo de conversión se amortiza en casos reales.

Método:
  - Extender ND-E1 con boundaries explícitos
  - Medir punto de equilibrio real vs teórico

Prerrequisito: E1.
Estado: No iniciado.


E3: Estudio de Frecuencia de Shapes No-Binarios
───────────────────────────────────────────────
Objetivo:
  Determinar qué tan comunes son los shapes con factores no-2
  en código real.

Método:
  - Análisis estático de repositorios open source
  - Instrumentación de NumPy/PyTorch para recolectar shapes

Entregable:
  - Distribución de shapes en código real
  - Estimación de aplicabilidad de ND

Estado: No iniciado.


E4: Benchmark en Aplicación Real
────────────────────────────────
Objetivo:
  Medir el impacto de ND en una aplicación real seleccionada.

Prerrequisitos: C1, E1, E3.
Estado: No iniciado.
```

### 8.5 Criterios de Continuidad

ND debe continuar desarrollándose solo si se cumplen los siguientes criterios:

```
CRITERIO MÍNIMO PARA v0.2:
──────────────────────────
□ E1 confirma que S1 es válido (div >> shift en hardware real)
□ E3 muestra que ≥10% de shapes en código real tienen factores no-2
□ No se identifica alternativa más simple que logre lo mismo

Si algún criterio falla, ND debe:
  - Documentar el aprendizaje
  - Archivar el proyecto
  - No continuar desarrollo
```

### 8.6 Declaración de Estado

```
┌─────────────────────────────────────────────────────────────────────┐
│                      ESTADO DE ND v0.1                               │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Clasificación:  PROPUESTA CONCEPTUAL                               │
│  Madurez:        PRE-ALPHA (solo diseño, sin implementación)        │
│  Validación:     UN experimento (ND-E1), scope limitado              │
│                                                                      │
│  ND v0.1 es una hipótesis de trabajo, no una solución probada.      │
│                                                                      │
│  Próximo hito:   Validación de supuestos (E1, E3)                   │
│  Decisión:       Continuar o archivar basado en resultados          │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Resumen de Secciones Completadas

| Sección | Contenido | Estado |
|---------|-----------|--------|
| Sección 1 | Abstract | ✓ Completo |
| Sección 2 | Motivación y Delimitación | ✓ Completo |
| Sección 3 | Caso ND-E1 (Validación empírica) | ✓ Completo |
| Sección 4 | Criterios de No-Activación | ✓ Completo |
| Sección 5 | Contrato MCP → Compilador | ✓ Completo |
| Sección 6 | Criterios de Activación | ✓ Completo |
| Sección 7 | Invariantes del Compilador | ✓ Completo |
| Sección 8 | Limitaciones, Riesgos y Trabajo Futuro | ✓ Completo |

---

## Anexos

| Anexo | Contenido | Ubicación |
|-------|-----------|-----------|
| Anexo A | Código de Experimento ND-E1 | `experiment_001_tensor_indexing.py` |

---

## Control de Versiones del Documento

| Versión | Fecha | Cambios |
|---------|-------|---------|
| v0.1-draft | 2026-01 | Documento inicial completo |
