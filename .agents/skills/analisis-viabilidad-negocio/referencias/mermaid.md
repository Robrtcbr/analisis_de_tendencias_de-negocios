# Catálogo de diagramas Mermaid

Copia, adapta y **cambia el tipo según lo que quieras mostrar**: un informe con
ocho `flowchart` iguales aporta menos que cuatro diagramas bien elegidos.

Reglas para que el render no falle:

- Evita acentos y `ñ` **dentro de los identificadores** de nodo; en las etiquetas
  entre corchetes o comillas sí son seguros.
- Entrecomilla las etiquetas que contengan `(`, `)`, `:`, `,` o `-->`.
- No uses `end` en minúscula como identificador en `flowchart` (lo interpreta como
  fin de bloque); usa `fin` o `Fin`.
- Un `title` da pie de figura automático (`pie title ...`, `title: ...`). Sin él,
  el pie queda como «Figura N. Diagrama N».
- Comprueba con `verificar.py`, que valida el tipo y el balance de paréntesis.

## 0. Por qué algunos diagramas salían sin texto

Mermaid puede escribir las etiquetas de dos maneras y **solo una se ve en un
EPUB o en un PDF**:

| Ajuste | Cómo escribe el texto | Se ve en navegador | Se ve en EPUB y PDF |
|---|---|---|---|
| `htmlLabels: true` | `<foreignObject>` con HTML dentro | sí | **no** en muchos lectores |
| `htmlLabels: false` | `<text>` y `<tspan>` nativos de SVG | sí | sí |

Con `htmlLabels: true`, `flowchart`, `mindmap` y `stateDiagram-v2` generaban
**cero elementos de texto**: el diagrama aparecía dibujado pero vacío. La skill
ahora fuerza `htmlLabels: false` en el nivel superior de la configuración, que es
el único sitio donde surte efecto en Mermaid 11.

Queda una limitación de Mermaid: con `htmlLabels: false` se pierden las
**etiquetas sobre las flechas** (`A -->|texto| B`). Por eso `publicar.py` detecta
esos diagramas y los **rasteriza a PNG** automáticamente, donde sí se conservan.

Consecuencias prácticas al escribir diagramas:

- Si el diagrama lleva etiquetas en las flechas, saldrá como PNG (nítido, pero no
  escalable). Es correcto y no hay que hacer nada.
- Si prefieres SVG escalable, mueve esa información a los nodos:
  `D -->|3 de 3| E` puede escribirse como `D --> E["Investigar (3 de 3 senales)"]`.
- Con `--figuras png` todo sale rasterizado; con `--figuras svg` todo en SVG,
  aceptando que se pierdan las etiquetas de las flechas.

## 1. Proceso y triangulación de señales — `flowchart`

```mermaid
flowchart LR
    A["Senal estructural: norma, demografia, coste"] --> T{Triangulacion}
    B["Senal conductual: compras, busquedas, uso"] --> T
    C["Senal economica: precio, inversion, empleo"] --> T
    T -->|3 de 3 coinciden| I["Investigar: prueba de pago"]
    T -->|2 de 3| V["Vigilar con indicador y fecha"]
    T -->|1 de 3| D["Descartar por ahora"]
    I --> P{"Pago real?"}
    P -->|Si| E["Escala limitada"]
    P -->|No| R["Pivotar oferta o segmento"]
```

## 2. Mapa competitivo — `quadrantChart`

```mermaid
quadrantChart
    title Mapa competitivo por precio y especializacion
    x-axis "Precio bajo" --> "Precio alto"
    y-axis "Generalista" --> "Especializado"
    quadrant-1 "Prima especializada"
    quadrant-2 "Nicho asequible"
    quadrant-3 "Volumen generalista"
    quadrant-4 "Prima generalista"
    "Competidor A": [0.75, 0.80]
    "Competidor B": [0.30, 0.25]
    "No consumo": [0.05, 0.15]
    "Propuesta propia": [0.55, 0.85]
```

## 3. Entorno PESTEL — `mindmap`

```mermaid
mindmap
  root(("PESTEL del caso"))
    Politico
      "Prioridades y ayudas"
      "Contratacion publica"
    Economico
      "Inflacion y tipos"
      "Renta disponible"
    Social
      "Envejecimiento"
      "Habitos de consumo"
    Tecnologico
      "Coste de la tecnologia"
      "Estandares"
    Ecologico
      "Energia y residuos"
      "Riesgo climatico"
    Legal
      "Licencias"
      "Datos y consumo"
```

## 4. Embudo de conversión — `journey`

```mermaid
journey
    title Recorrido del cliente hasta el pago
    section Descubrimiento
      Detecta el problema: 3: Cliente
      Busca alternativas: 4: Cliente
    section Evaluacion
      Solicita informacion: 4: Cliente
      Compara con la solucion actual: 3: Cliente, Compras
    section Decision
      Aprueba presupuesto: 2: Decisor
      Firma y paga: 5: Cliente
    section Uso
      Obtiene el resultado: 5: Cliente
      Renueva: 4: Cliente
```

## 5. Reparto de mercado o de costes — `pie`

```mermaid
pie title Reparto ficticio del SAM por segmento
    "Segmento A" : 45
    "Segmento B" : 30
    "Segmento C" : 25
```

## 6. Evolución cuantitativa — `xychart-beta`

```mermaid
xychart-beta
    title "Escenarios de ingresos (ejemplo ficticio)"
    x-axis [T1, T2, T3, T4, T5, T6]
    y-axis "Ingresos (miles EUR)" 0 --> 120
    line [8, 14, 22, 35, 52, 78]
    line [6, 9, 13, 18, 24, 31]
```

## 7. Plan de validación — `gantt`

```mermaid
gantt
    title Hoja de ruta de validacion
    dateFormat  YYYY-MM-DD
    axisFormat  %m/%y
    section Dias 0-30
    Fuentes y entrevistas      :a1, 2026-09-01, 30d
    section Dias 31-60
    Prototipo y precio         :a2, after a1, 20d
    Prueba de pago             :a3, after a2, 10d
    section Dias 61-90
    Segunda cohorte            :b1, after a3, 30d
    section Puertas
    Decision G2                :milestone, m1, after a3, 0d
    Decision G3                :milestone, m2, after b1, 0d
```

## 8. Proceso de venta B2B — `sequenceDiagram`

```mermaid
sequenceDiagram
    autonumber
    participant U as Usuario
    participant C as Champion
    participant D as Decisor economico
    participant L as Legal y seguridad
    participant N as Nosotros
    U->>N: Solicita diagnostico
    N->>U: Diagnostico y caso de uso
    U->>C: Traslada el problema
    C->>D: Pide presupuesto
    D->>N: Solicita propuesta y referencias
    N->>L: Documentacion de datos y seguridad
    L-->>D: Validacion con condiciones
    D->>N: Adjudica piloto pagado
    N-->>U: Implantacion y resultado medido
```

## 9. Estructura de costes y caja — `flowchart` con subgrafos

```mermaid
flowchart TB
    subgraph Entradas
        I1["Ingresos netos"]
    end
    subgraph Variables
        V1["Coste de servir"]
        V2["Comisiones y logistica"]
    end
    subgraph Fijos
        F1["Personal"]
        F2["Estructura y licencias"]
    end
    I1 --> M["Margen de contribucion"]
    V1 --> M
    V2 --> M
    M --> E["EBITDA"]
    F1 --> E
    F2 --> E
    E --> CC["Capital circulante: DIO + DSO - DPO"]
    CC --> CAJA["Caja disponible y runway"]
```

## 10. Estados de una idea en el banco — `stateDiagram-v2`

```mermaid
stateDiagram-v2
    [*] --> Pendiente
    Pendiente --> EnCurso: se asigna analisis
    EnCurso --> Analizada: informe verificado
    Analizada --> Go: puntuacion 75-100
    Analizada --> Pivot: puntuacion 55-74
    Analizada --> Stop: puntuacion 0-54 o veto
    Pivot --> EnCurso: nueva hipotesis
    Go --> [*]
    Stop --> [*]
```

## 11. Hitos de la tendencia — `timeline`

```mermaid
timeline
    title Hitos que explican la tendencia
    2023 : "Cambio normativo aprobado"
    2024 : "Caida del coste de la tecnologia"
    2025 : "Entrada de competidores especializados"
    2026 : "Obligacion aplicable y demanda observable"
```

## 12. Cuándo usar cada tipo

| Quieres mostrar | Tipo |
|---|---|
| Proceso, decisión o arquitectura | `flowchart` |
| Posición frente a competidores | `quadrantChart` |
| Panorama de factores | `mindmap` |
| Experiencia y fricción del cliente | `journey` |
| Reparto de un total | `pie` |
| Series y escenarios | `xychart-beta` |
| Calendario y dependencias | `gantt` |
| Interacción entre roles | `sequenceDiagram` |
| Ciclo de vida y estados | `stateDiagram-v2` |
| Cronología de causas | `timeline` |
| Flujo de valor entre etapas | `sankey-beta` |
