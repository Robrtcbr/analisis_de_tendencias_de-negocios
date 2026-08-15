# Publicación: Markdown, EPUB, HTML y PDF

`publicar.py` no depende de nada externo para producir Markdown, EPUB y HTML: usa
solo la biblioteca estándar de Python 3.8+. Las herramientas externas mejoran el
resultado, pero su ausencia **degrada de forma controlada**, nunca rompe la salida.

## 1. Qué genera

| Fichero | Contenido |
|---|---|
| `<slug>.md` | Markdown con índice generado y sin comentarios de trabajo; los bloques `mermaid` se conservan para que GitHub los dibuje |
| `<slug>.epub` | EPUB 3 con navegación, MathML, SVG y metadatos en español |
| `<slug>.html` | documento único con CSS de pantalla y de impresión A4 |
| `<slug>.pdf` | solo si hay motor de PDF disponible |
| `figuras/fig-NNN.svg` | diagramas Mermaid rasterizados |

## 2. Español: codificación y tipografía

- Todas las salidas se escriben en **UTF-8** con declaración explícita y `LF`.
- El EPUB fija `<dc:language>es</dc:language>` y `lang="es"` más `xml:lang="es"`
  en cada capítulo: eso es lo que activa la **partición de palabras** correcta.
- El CSS incluye `hyphens: auto` con sus prefijos `-webkit-` y `-epub-`, y
  `hyphenate-limit-chars: 6 3 3` para evitar cortes feos.
- Encabezados, tablas y código llevan `hyphens: none` para no partir siglas.
- `verificar.py` detecta **mojibake** (`Ã¡`, `Â¿`, `ï¿½`) típico de una doble
  codificación y exige corregirlo antes de publicar.

Si ves acentos rotos, el problema casi siempre está en el fichero fuente: guárdalo
en UTF-8 sin BOM y vuelve a publicar.

## 3. Fórmulas LaTeX

Orden de preferencia:

1. **pandoc**, si está instalado (mayor cobertura de LaTeX).
2. **Conversor propio** de la skill, que produce MathML nativo de EPUB 3.
3. `--matematicas verbatim`, que deja la fórmula como texto legible.

El MathML se ve sin JavaScript en Apple Books, Thorium, Calibre y lectores
basados en Readium. Cada fórmula de bloque incluye además una versión de texto
(`.formula-alt`) como red de seguridad para lectores antiguos, y un atributo
`alttext` con el LaTeX original para accesibilidad.

Los capítulos con fórmulas se declaran con `properties="mathml"` en el manifiesto,
requisito de EPUB 3 para que el lector active el motor matemático.

## 4. Diagramas Mermaid

Dos parámetros independientes: `--mermaid` decide **con qué** se renderiza y
`--figuras` decide **en qué formato**.

| `--mermaid` | Comportamiento |
|---|---|
| `auto` (defecto) | `mmdc` si existe → `npx @mermaid-js/mermaid-cli` → servicio remoto |
| `local` | solo herramienta local; si falla, deja el código visible |
| `remoto` | usa un servicio público de render (requiere red y **envía el diagrama**) |
| `off` | no rasteriza; conserva el código en un bloque |

| `--figuras` | Comportamiento |
|---|---|
| `auto` (defecto) | SVG con texto nativo; rasteriza a PNG el diagrama que perdería texto |
| `svg` | siempre SVG: escalable y ligero, pero pierde las etiquetas de las flechas |
| `png` | siempre PNG a 3x: conserva todo y se ve igual en cualquier lector |

### El problema del texto invisible

Mermaid escribe las etiquetas de dos formas y **solo una funciona fuera del
navegador**:

- `htmlLabels: true` → el texto va dentro de `<foreignObject>` como HTML.
  Lo dibuja un navegador, pero **no** muchos lectores EPUB ni los conversores a
  PDF basados en librsvg, WeasyPrint o WebKit antiguo: el diagrama sale sin texto.
- `htmlLabels: false` → el texto va en `<text>`/`<tspan>` nativos y se ve en todas
  partes.

La skill fuerza `htmlLabels: false` **en el nivel superior** de la configuración,
que es el único lugar donde surte efecto en Mermaid 11: ponerlo solo dentro de
`flowchart` se ignora.

Contrapartida conocida de Mermaid: con `htmlLabels: false` desaparecen las
etiquetas sobre las flechas (`A -->|texto| B`). El modo `auto` lo detecta y
rasteriza ese diagrama a PNG, donde sí se conservan.

Comprobación rápida de un SVG generado:

```bash
grep -c foreignObject figuras/fig-001.svg   # debe ser 0
grep -o '<text' figuras/fig-001.svg | wc -l # debe ser > 0
```

Cada diagrama se renderiza **una sola vez por ejecución** aunque se publiquen
EPUB y HTML a la vez, gracias a una caché por contenido.

Para instalar el render local:

```bash
npm i -g @mermaid-js/mermaid-cli    # aporta el comando mmdc
```

**Contenedores y CI:** mermaid-cli lanza Chromium. Al ejecutarse como root falla
con «Running as root without --no-sandbox is not supported». La skill ya pasa una
configuración de Puppeteer con `--no-sandbox` y `--disable-dev-shm-usage` porque
solo renderiza diagramas propios y locales. Si prefieres no desactivarlo:

```bash
export AGNB_PUPPETEER_NO_SANDBOX=0
```

Si un motor falla, la skill **no lo reintenta** con los diagramas siguientes: sin
esa caché, un informe con ocho diagramas multiplicaría la espera.

Aviso de privacidad: `--mermaid remoto` transmite el contenido del diagrama a un
tercero. No lo uses con información confidencial.

## 5. PDF

`publicar.py` intenta, en este orden: `weasyprint`, `wkhtmltopdf`, `prince`, un
navegador headless (`chromium`, `google-chrome`, `microsoft-edge`) y `pandoc`.

```bash
pip install weasyprint          # opción más limpia para A4
npm i -g puppeteer              # alternativa con navegador
```

Si no hay ninguno, abre el HTML en el navegador e **imprime a PDF** con tamaño A4:
el CSS ya define `@page { size: A4; margin: 25mm 20mm; }`, evita cortar tablas y
figuras, y añade la URL entre paréntesis tras cada enlace al imprimir.

La estimación de páginas usa 550 palabras por página A4. Ajústala con
`--palabras-por-pagina` si tu maquetación real difiere: con muchas tablas y
figuras conviene bajarla (450-500).

## 6. Ejemplos

```bash
SK=.agents/skills/analisis-viabilidad-negocio

# Todo, con render local de diagramas
python3 $SK/scripts/publicar.py --informe informes/caso/informe.md \
    --formatos md,epub,html,pdf

# Sin red y sin mermaid-cli: el código del diagrama queda visible
python3 $SK/scripts/publicar.py --informe informes/caso/informe.md \
    --formatos md,epub --mermaid off

# Solo EPUB, con render remoto y nombre de fichero propio
python3 $SK/scripts/publicar.py --informe informes/caso/informe.md \
    --formatos epub --mermaid remoto --nombre analisis-2026
```

## 7. Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| Acentos rotos en el EPUB | fuente guardada en Latin-1 | reescribir en UTF-8 sin BOM |
| Fórmulas como texto plano | lector sin MathML, o modo `verbatim` | probar Thorium o Apple Books; usar `--matematicas mathml` |
| Diagramas como bloque de código | no hay motor de Mermaid | instalar `mmdc` o usar `--mermaid remoto` |
| «Running as root without --no-sandbox» | Chromium en contenedor | ya resuelto; no fijes `AGNB_PUPPETEER_NO_SANDBOX=0` |
| El EPUB no abre | el fuente tenía HTML mal cerrado | `verificar.py` primero; revisar tablas y etiquetas |
| Tabla descuadrada | filas con distinto número de `\|` | `verificar.py` indica la línea exacta |
| PDF sin generar | no hay motor | imprimir el HTML a PDF A4 |
| Páginas reales ≠ estimadas | densidad distinta | ajustar `--palabras-por-pagina` |

## 8. Comprobación manual del EPUB

```bash
python3 - <<'PY'
import zipfile, glob
from xml.dom.minidom import parseString
z = zipfile.ZipFile(glob.glob("**/*.epub", recursive=True)[0])
assert z.infolist()[0].filename == "mimetype"
assert z.infolist()[0].compress_type == 0          # sin comprimir
for n in z.namelist():
    if n.endswith((".xhtml", ".opf", ".xml", ".svg")):
        parseString(z.read(n))                      # debe parsear
print("EPUB estructuralmente correcto:", len(z.namelist()), "entradas")
PY
```

Para una validación formal completa puedes usar
[EPUBCheck](https://www.w3.org/publishing/epubcheck/) si lo tienes disponible.
