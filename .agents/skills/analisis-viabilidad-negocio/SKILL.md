---
name: analisis-viabilidad-negocio
description: Genera informes profesionales en español sobre tendencias, validación y viabilidad de un negocio, con extensión configurable en palabras o páginas A4, y público, tono y profundidad ajustables; incluye diagramas Mermaid, fórmulas LaTeX renderizadas y salida en Markdown, EPUB, HTML y PDF. También busca y guarda un banco de 50 ideas o tendencias para iterar sobre ellas una a una. Úsala cuando el usuario pida analizar una tendencia, un modelo de negocio, una idea de negocio, su mercado, su viabilidad económica, su competencia, sus requisitos legales o un estudio de prefactibilidad, o cuando pida generar ideas de negocio.
---

# Análisis de tendencias, validación y viabilidad de negocio

Produce informes con disciplina de evidencia: cada cifra material lleva fuente y
etiqueta, cada conclusión es refutable y la decisión final es explícita
(**GO / PIVOT / STOP / ESPERAR**) con puntuación 0-100 y vetos.

## 1. Elige el flujo

| Petición del usuario | Flujo |
|---|---|
| «Analiza esta tendencia / idea / modelo de negocio» | **Flujo A: informe único** |
| «Dame 50 ideas de negocio» o «busca tendencias y analízalas» | **Flujo B: banco de ideas + iteración** |

Antes de empezar, confirma o asume de forma explícita estos cinco parámetros. Si
el usuario no los indica, **usa los valores por defecto y dilo en una línea**; no
bloquees el trabajo con preguntas innecesarias.

| Parámetro | Valores | Defecto |
|---|---|---|
| `--tema` | tendencia o modelo de negocio | obligatorio |
| `--publico` | `inversor`, `emprendedor`, `directivo`, `banco`, `administracion`, `academico`, `general` | `emprendedor` |
| `--tono` | `neutral-tecnico`, `ejecutivo-directo`, `divulgativo`, `academico`, `comercial-sobrio`, `critico-esceptico` | `neutral-tecnico` |
| `--profundidad` | `express`, `estandar`, `profundo`, `exhaustivo` | `estandar` |
| extensión | `--palabras N` **o** `--paginas N` (A4 de PDF) | según profundidad |

Extensión: 1 página A4 ≈ 550 palabras (ajustable con `--palabras-por-pagina`).
`express` ≈ 2.500 palabras, `estandar` ≈ 7.000, `profundo` ≈ 14.000,
`exhaustivo` ≈ 22.000.

## 2. Flujo A: informe único

```bash
cd <raíz del proyecto>
SK=.agents/skills/analisis-viabilidad-negocio

# 1) Planifica: crea informe.md con las secciones y el presupuesto de palabras
python3 $SK/scripts/plan_informe.py \
    --tema "Reparación de electrodomésticos por suscripción" \
    --publico inversor --tono ejecutivo-directo \
    --profundidad profundo --paginas 30

# 2) Investiga y redacta (pasos 4 y 5)

# 3) Verifica: la puerta de calidad devuelve 1 si algo falla
python3 $SK/scripts/verificar.py --informe informes/<slug>/informe.md

# 4) Publica en Markdown, EPUB, HTML y PDF
python3 $SK/scripts/publicar.py --informe informes/<slug>/informe.md \
    --formatos md,epub,html,pdf
```

`plan_informe.py` imprime el reparto de palabras por sección y deja en cada una
un comentario `<!-- SECCION: ... PRESUPUESTO: ... EXIGE: ... ESTADO: PENDIENTE -->`.
**Respeta el presupuesto** y cambia `ESTADO: PENDIENTE` por `ESTADO: REDACTADA` al
terminar cada sección. Esos comentarios se eliminan al publicar.

## 3. Flujo B: banco de 50 ideas e iteración

```bash
# 1) Lee el brief de investigación (reglas de calidad y categorías)
python3 $SK/scripts/banco_ideas.py plantilla --n 50

# 2) Investiga ideas en fuentes abiertas y escribe ideas/ideas.json
#    Cada idea necesita: titulo, categoria, descripcion y senal (con su fuente)

# 3) Registra: deduplica, valida y genera ideas/banco-ideas.md
python3 $SK/scripts/banco_ideas.py registrar --json ideas/ideas.json --objetivo 50

# 4) Itera: una idea cada vez
python3 $SK/scripts/banco_ideas.py siguiente --marcar   # devuelve el comando listo
#    ... ejecuta el Flujo A para esa idea ...
python3 $SK/scripts/banco_ideas.py completar --id <id> \
    --puntuacion 58 --decision pivot --informe informes/<slug>/publicado/<slug>.md

python3 $SK/scripts/banco_ideas.py resumen               # avance y mejor puntuadas
```

Para recorrer el lote completo usa `express` o `estandar` con pocas páginas
(cribado) y reserva `profundo` para las ideas que superen el corte. Informa del
avance cada pocas ideas y **pregunta antes de generar decenas de informes largos**.

## 4. Investiga antes de escribir

**No escribas ninguna cifra de mercado sin fuente.** Si no la tienes, describe la
señal en términos cualitativos y etiquétala como `SUPUESTO`.

1. Empieza por las fuentes oficiales de `referencias/fuentes.md` (INE, Eurostat,
   Banco de España, BCE, OCDE, Banco Mundial, BOE, EUR-Lex, datos.gob.es,
   DataComex, OEPM, EUIPO, WIPO, BDNS, CDTI, ENISA).
2. Si hay **MCP de navegador disponible** (Chrome DevTools, Playwright, Puppeteer
   o similar), sigue `referencias/investigacion-web.md` para navegar portales,
   aplicar filtros y leer tablas que no aparecen en una búsqueda simple. Si no hay
   MCP, usa las herramientas de búsqueda y descarga disponibles y dilo en el informe.
3. Exige **tres tipos de señal independientes** (estructural, conductual y
   económica) antes de afirmar que una tendencia es sólida.
4. Registra cada consulta en la tabla de la sección de protocolo: consulta,
   fuente, fecha, geografía, unidad, universo y limitación.

Google Trends es un **índice relativo sobre una muestra**, no un volumen absoluto:
un 100 es el máximo de esa consulta, no 100 búsquedas. Nunca lo uses como TAM.

## 5. Reglas de redacción

- Etiqueta cada cifra material: **DATO**, **SUPUESTO**, **ESTIMACIÓN**, **INFERENCIA**.
- Marca todo ejemplo numérico inventado como **ficticio** e indica que no es una previsión.
- Calcula TAM/SAM/SOM por **doble método** (top-down y bottom-up) y reconcilia.
- Limita el SOM por capacidad real de entrega y comercial, no solo por mercado.
- Incluye siempre escenario **base, adverso y favorable**, coherentes entre sí.
- No prometas retorno. Presenta rangos, sensibilidad y qué hipótesis lo rompe.
- Adapta densidad y vocabulario al `--publico` y al `--tono` elegidos.
- Los avisos de «no asesoramiento» y de licencias son **obligatorios**.
- Si el caso implica ilegalidad, daño a personas o engaño, aplica **veto** y dilo.

`referencias/parametros.md` reúne los 12 criterios, los KPI y las fórmulas;
`referencias/rubrica.md`, los umbrales y los vetos.

## 6. Diagramas y fórmulas

Diagramas en bloques ` ```mermaid ` (catálogo en `referencias/mermaid.md`).
Varía el tipo según lo que muestres: `flowchart` para procesos, `quadrantChart`
para el mapa competitivo, `gantt` para el plan, `pie` o `xychart-beta` para
repartos, `mindmap` para PESTEL y `journey` para el embudo.

Los diagramas con **etiquetas sobre las flechas** (`A -->|texto| B`) se
rasterizan a PNG automáticamente, porque en SVG esas etiquetas se pierden. Si
prefieres SVG escalable, pon esa información dentro de los nodos. Controlable con
`--figuras auto|svg|png`.

Fórmulas en LaTeX: `$...$` en línea y `$$...$$` en bloque (catálogo en
`referencias/latex.md`). Se convierten a **MathML nativo de EPUB 3**, así que se
ven sin JavaScript. Escribe importes como `1.200 EUR` o `1.200 €`, nunca
`$1.200`, para que no se confundan con matemáticas.

## 7. Publicación

`publicar.py` genera Markdown limpio con índice, EPUB 3 en español
(`dc:language=es`, partición de palabras activada), HTML con CSS A4 y PDF si hay
motor disponible.

| Salida | Requisito | Si falta |
|---|---|---|
| Markdown, EPUB, HTML | nada (solo Python 3.8+) | siempre funcionan |
| Diagramas a SVG o PNG | `mmdc` o `npx` | `--mermaid remoto`, o queda el código visible |
| PDF | weasyprint, wkhtmltopdf o navegador headless | abre el HTML e imprime a PDF A4 |

Si los diagramas aparecen **dibujados pero sin texto** en tu lector, es el
problema de `foreignObject` descrito en `referencias/publicacion.md`: usa
`--figuras png`.

Instalaciones opcionales útiles: `npm i -g @mermaid-js/mermaid-cli` y
`pip install weasyprint`.

## 8. Cierra el bucle de calidad

Ejecuta `verificar.py` **antes** de publicar y corrige los errores; devuelve
código 1 si el informe no es apto. Comprueba codificación UTF-8 y mojibake,
extensión real frente a la pedida, secciones obligatorias, huecos de plantilla,
tablas descuadradas, fórmulas inválidas, diagramas rotos, número de fuentes
oficiales, avisos obligatorios, puntuación y decisión.

Al terminar, informa al usuario de: ruta de los ficheros, palabras y páginas
reales, número de fuentes, puntuación, decisión y qué quedó sin verificar.

## 9. Referencias (léelas cuando las necesites)

| Fichero | Cuándo |
|---|---|
| `referencias/parametros.md` | qué medir: dimensiones, KPI, fórmulas y umbrales |
| `referencias/estructura.md` | qué va en cada sección según la profundidad |
| `referencias/fuentes.md` | dónde documentarse y cómo citar |
| `referencias/rubrica.md` | puntuar 0-100, vetos y Go/Pivot/Stop |
| `referencias/mermaid.md` | catálogo de diagramas listos para copiar |
| `referencias/latex.md` | catálogo de fórmulas y su interpretación |
| `referencias/investigacion-web.md` | usar MCP de navegador para investigar |
| `referencias/publicacion.md` | detalles de EPUB/PDF y solución de problemas |

## 10. Límites

Este material es metodológico y **no es asesoramiento legal, fiscal, laboral,
financiero ni de inversión**. La skill no valida el mercado por sí sola: sin
evidencia de pago real, el informe describe una hipótesis, no un negocio.
