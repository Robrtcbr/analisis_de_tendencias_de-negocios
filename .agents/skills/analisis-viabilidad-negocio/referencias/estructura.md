# Qué va en cada sección

`plan_informe.py` genera solo las secciones que corresponden al nivel de
profundidad y reparte el presupuesto de palabras. Aquí tienes qué debe contener
cada una y cuál es su prueba de suficiencia.

## 1. Secciones por nivel

| Nivel | Secciones | Uso típico |
|---|---|---|
| `express` | las 16 marcadas con ● | cribado rápido de una idea |
| `estandar` | ● y ○ (28) | prefactibilidad |
| `profundo` | ● ○ y ◐ (29) | business case |
| `exhaustivo` | todas (30) | due diligence con anexos |

| Sección | Nivel | Prueba de suficiencia |
|---|---|---|
| Resumen ejecutivo | ● | ¿Se entiende el veredicto y su motivo sin leer el resto? |
| Alcance, método y lenguaje de evidencia | ○ | ¿Se sabe qué no cubre y cómo se etiquetan las cifras? |
| Definición de la tendencia o modelo | ● | ¿Podría otra persona medir lo mismo con esta definición? |
| Protocolo de investigación y fuentes | ○ | ¿Se puede reproducir cada consulta? |
| PESTEL | ○ | ¿Cada factor tiene indicador temprano y respuesta? |
| Análisis cuantitativo de la tendencia | ● | ¿Hay tres señales independientes y mecanismo causal? |
| Demanda y tamaño de mercado | ● | ¿Hay doble método y el SOM está limitado por capacidad? |
| Clientela, segmentación y JTBD | ● | ¿Está identificado quién paga y con qué presupuesto? |
| Producto, propuesta de valor y MVP | ● | ¿La propuesta es falsable y hay escalera de validación? |
| Precio y disposición a pagar | ○ | ¿El precio neto descuenta comisiones e impagos? |
| Estimación de ingresos y escenarios | ● | ¿El escenario adverso mueve varias palancas a la vez? |
| Costes iniciales, CAPEX, OPEX | ● | ¿Hay rango por partida y contingencia razonada? |
| Unit economics | ● | ¿La contribución es positiva y el payback cabe en el runway? |
| Comercialización, canales y embudo | ● | ¿Hay criterio de entrada y salida por etapa? |
| Marketing, adquisición y atribución | ○ | ¿Se distingue atribución de incrementalidad? |
| Competencia, fortalezas y debilidades | ● | ¿Está el «no consumo» como competidor? |
| Operaciones, equipo y tecnología | ○ | ¿La capacidad soporta el SOM declarado? |
| Riesgos, sensibilidad y premortem | ● | ¿Se sabe qué hipótesis destruye el caso? |
| Requisitos legales y normativa | ● | ¿Están las capas UE, Estado, CCAA, local y destino? |
| Financiación y estructura de capital | ○ | ¿La caja llega al siguiente hito? |
| Expansión e internacionalización | ○ | ¿Hay métrica de puerta antes de expandir? |
| Innovación, investigación y PI | ○ | ¿Se distingue innovación de I+D y hay libertad de operación? |
| Sostenibilidad, impacto y ética | ◐ | ¿Hay doble materialidad y alegaciones verificables? |
| Errores comunes y señales de alerta | ○ | ¿Están aplicados **a este caso**, no en abstracto? |
| Rúbrica, vetos y decisión | ● | ¿Cuadra la suma y está justificada cada nota? |
| Cuadro de mando y KPIs | ○ | ¿Cada KPI tiene fórmula, fuente y responsable? |
| Plan 30/60/90 y 12 meses | ● | ¿Los entregables son verificables? |
| Conclusiones y próximos pasos | ● | ¿Se dice qué falta por probar? |
| Fuentes y bibliografía | ● | ¿Cada fuente tiene fecha y limitación? |
| Anexos: plantillas y glosario | exhaustivo | ¿Sirven sin leer el informe? |

## 2. Guías por sección

### Resumen ejecutivo
Veredicto, puntuación, vetos y tesis en una frase. Tabla de cinco dimensiones con
hallazgo, evidencia e implicación. Escríbelo **al final**, cuando ya conozcas el
resultado, pero colócalo primero.

### Definición de la tendencia
Definición operativa (qué cuenta y qué no), geografía, unidad, horizonte,
mecanismo causal y **al menos una explicación rival**. Clasifica: moda, tendencia,
ciclo o cambio estructural, y justifica la clasificación.

### Análisis cuantitativo
YoY, CAGR, aceleración y volatilidad con la misma base temporal. Declara
normalización, estacionalidad y deflactor. Si usas Google Trends, recuerda que es
un índice relativo sobre una muestra.

### Mercado
Top-down y bottom-up con fuentes independientes. Si difieren más de 2-3 veces,
explica por qué. Presenta rango, nunca un único número con decimales falsos.

### Clientela
Segmentos accionables, medibles y alcanzables. En B2B, el *buying center*
completo. Evidencia primaria con su sesgo declarado. Nada de «todo el mundo».

### Unit economics
Define qué incluye cada coste. Calcula por cohorte y canal, no en agregado.
Comprueba que el punto de equilibrio cabe dentro de la capacidad instalada.

### Competencia
Directa, indirecta, sustitutos, **no consumo** y construcción interna. Cinco
fuerzas con efecto sobre el margen. Respuesta competitiva lícita y ética.

### Requisitos legales
Checklist con obligación, fundamento, autoridad, evidencia, coste, plazo y estado.
Capas: UE, Estado, comunidad autónoma, provincia, municipio y mercado de destino.
Incluye el aviso de que **no es asesoramiento** y de que hay que verificar en
fuentes oficiales vigentes. Marca «no aplica» solo con razonamiento.

### Rúbrica y decisión
Tabla completa con nota, puntos y evidencia por criterio. Suma comprobada. Vetos
declarados aunque sea para decir que no hay. Decisión con condiciones y fecha de
la siguiente puerta.

### Plan de acción
Entregables verificables, no intenciones. Presupuesto máximo por tramo y
criterios de abandono. Un diagrama `gantt` ayuda a ver dependencias.

## 3. Adaptación al público

| Público | Refuerza | Reduce |
|---|---|---|
| `inversor` | tesis, mercado, unit economics, riesgo, salida | detalle operativo |
| `emprendedor` | siguientes experimentos, costes reales, caja | teoría sin plantilla |
| `directivo` | encaje estratégico, cartera, capacidades | implementación técnica |
| `banco` | capacidad de pago, garantías, escenario adverso | proyecciones optimistas |
| `administracion` | elegibilidad, impacto, efecto incentivador | lenguaje comercial |
| `academico` | metodología, límites, reproducibilidad | conclusiones sin evidencia |
| `general` | ejemplos y explicación de conceptos | jerga y fórmulas sin interpretar |

## 4. Adaptación al tono

| Tono | Cómo se nota en el texto |
|---|---|
| `neutral-tecnico` | frases declarativas, sin adjetivación comercial |
| `ejecutivo-directo` | conclusión primero; cada párrafo acaba en implicación |
| `divulgativo` | cada concepto se explica al aparecer; analogías sobrias |
| `academico` | estructura formal, cautela, limitaciones explícitas |
| `comercial-sobrio` | orientado a oportunidad, pero toda ventaja con evidencia |
| `critico-esceptico` | prioriza refutar la tesis y el coste de equivocarse |

El tono cambia la **forma**, nunca los hechos ni la decisión. Si el resultado es
STOP, un tono comercial no lo convierte en GO.

## 5. Control de extensión

Cada sección lleva su presupuesto en el comentario del andamiaje. Si te pasas en
una, recorta en ella, no en el resto. `verificar.py` avisa de las secciones que
quedan por debajo del 45 % de su presupuesto y del total fuera de la tolerancia
(±12 %). Rellenar con paja para llegar a la extensión es un error: es mejor subir
la profundidad de análisis o reducir la extensión pedida.
