# Skill: analisis-viabilidad-negocio

Skill para **Antigravity CLI** (`agy`) que genera informes en español sobre
tendencias, validación y viabilidad de negocio, y que gestiona un banco de 50
ideas para analizarlas una a una.

## Instalación

La skill se descubre automáticamente porque vive en `.agents/skills/` en la raíz
del proyecto. Basta con abrir Antigravity CLI en el repositorio:

```bash
agy
```

Comprueba que aparece pidiéndole que liste sus skills, y úsala con peticiones como:

- «Analiza la viabilidad de un servicio de reparación de electrodomésticos por
  suscripción, para inversores, tono ejecutivo, 30 páginas.»
- «Búscame 50 ideas de negocio con señal verificable y guárdalas para iterar.»
- «Del banco de ideas, analiza la siguiente con profundidad estándar y 10 páginas.»

Para copiarla a otro proyecto, basta con copiar la carpeta completa
`.agents/skills/analisis-viabilidad-negocio/`.

## Requisitos

| Componente | Necesario | Para qué |
|---|---|---|
| Python 3.8+ | **sí** | todos los scripts (solo biblioteca estándar) |
| `@mermaid-js/mermaid-cli` o `npx` | opcional | rasterizar diagramas a SVG |
| weasyprint, wkhtmltopdf o navegador headless | opcional | generar PDF |
| pandoc | opcional | mayor cobertura de LaTeX |
| MCP de navegador | opcional | investigar portales interactivos |

Sin ninguno de los opcionales, la skill sigue produciendo Markdown, EPUB y HTML
válidos.

## Estructura

```
analisis-viabilidad-negocio/
├── SKILL.md                     # instrucciones principales para el agente
├── README.md
├── referencias/
│   ├── parametros.md            # qué medir: dimensiones, KPI y fórmulas
│   ├── estructura.md            # qué va en cada sección según profundidad
│   ├── fuentes.md               # dónde documentarse y cómo citar
│   ├── rubrica.md               # puntuación 0-100, vetos y Go/Pivot/Stop
│   ├── mermaid.md               # catálogo de diagramas
│   ├── latex.md                 # catálogo de fórmulas
│   ├── investigacion-web.md     # uso de MCP de navegador
│   └── publicacion.md           # EPUB, PDF y solución de problemas
└── scripts/
    ├── plan_informe.py          # configura y anda-mia el informe
    ├── banco_ideas.py           # 50 ideas + estado de iteración
    ├── publicar.py              # MD, EPUB, HTML y PDF
    ├── verificar.py             # puerta de calidad (exit 1 si falla)
    └── ag_lib/                  # config, LaTeX→MathML, Markdown→XHTML, EPUB, Mermaid
```

## Uso directo de los scripts

```bash
SK=.agents/skills/analisis-viabilidad-negocio

# Informe único
python3 $SK/scripts/plan_informe.py --tema "Tu tendencia" \
    --publico inversor --tono ejecutivo-directo --profundidad profundo --paginas 30
python3 $SK/scripts/verificar.py --informe informes/<slug>/informe.md
python3 $SK/scripts/publicar.py  --informe informes/<slug>/informe.md \
    --formatos md,epub,html,pdf

# Banco de 50 ideas
python3 $SK/scripts/banco_ideas.py plantilla --n 50
python3 $SK/scripts/banco_ideas.py registrar --json ideas/ideas.json
python3 $SK/scripts/banco_ideas.py siguiente --marcar
python3 $SK/scripts/banco_ideas.py completar --id <id> --puntuacion 58 --decision pivot
python3 $SK/scripts/banco_ideas.py resumen
```

Cada script admite `--help`.

## Parámetros

| Parámetro | Valores |
|---|---|
| `--publico` | `inversor`, `emprendedor`, `directivo`, `banco`, `administracion`, `academico`, `general` |
| `--tono` | `neutral-tecnico`, `ejecutivo-directo`, `divulgativo`, `academico`, `comercial-sobrio`, `critico-esceptico` |
| `--profundidad` | `express` (~2.500 palabras), `estandar` (~7.000), `profundo` (~14.000), `exhaustivo` (~22.000) |
| extensión | `--palabras N` o `--paginas N` (A4), con `--palabras-por-pagina` ajustable (defecto 550) |
| `--formatos` | `md`, `epub`, `html`, `pdf` |
| `--mermaid` | `auto`, `local`, `remoto`, `off` (con qué se renderiza) |
| `--figuras` | `auto`, `svg`, `png` (en qué formato se incrustan) |
| `--matematicas` | `mathml`, `svg`, `verbatim` |

## Base metodológica

Los parámetros, fórmulas, rúbrica y checklist provienen del informe
[`INFORME_TENDENCIAS_Y_VIABILIDAD_DE_NEGOCIO.md`](../../../INFORME_TENDENCIAS_Y_VIABILIDAD_DE_NEGOCIO.md)
de este repositorio.

## Aviso

Material metodológico. **No constituye asesoramiento legal, fiscal, laboral,
financiero ni de inversión.** Verifica toda norma, ayuda, tipo o trámite en
fuentes oficiales vigentes y, cuando proceda, con profesionales habilitados. El
contenido de las fuentes citadas debe parafrasearse respetando sus licencias.
