"""Escritor de EPUB 3 en Python puro, con soporte de MathML, SVG y espanol.

Un EPUB es un ZIP con una estructura concreta. Este modulo la genera sin
dependencias externas para que la skill funcione aunque no exista pandoc ni
Calibre en la maquina del usuario.

Puntos criticos que se respetan:

* ``mimetype`` es la primera entrada del ZIP y va sin comprimir.
* ``dc:language`` y los atributos ``lang``/``xml:lang`` se fijan a espanol,
  lo que activa la particion de palabras correcta en los lectores.
* Todo el contenido se escribe en UTF-8 con declaracion explicita.
* Los capitulos con MathML se marcan con ``properties="mathml"`` en el
  manifiesto, requisito de EPUB 3 para que los lectores activen el motor.
* Se incluye ``dcterms:modified``, obligatorio en EPUB 3.
"""

from __future__ import annotations

import os
import uuid
import zipfile
from datetime import datetime

NS_OPF = "http://www.idpf.org/2007/opf"
NS_DC = "http://purl.org/dc/elements/1.1/"

CONTAINER_XML = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
"""

PLANTILLA_XHTML = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml"
      xmlns:epub="http://www.idpf.org/2007/ops"
      lang="%(idioma)s" xml:lang="%(idioma)s">
<head>
  <meta charset="utf-8"/>
  <title>%(titulo)s</title>
  <link rel="stylesheet" type="text/css" href="%(css)s"/>
</head>
<body>
<section epub:type="%(tipo)s" class="%(clase)s">
%(cuerpo)s
</section>
</body>
</html>
"""


def _ahora_iso():
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")


def _esc(txt):
    return (
        str(txt if txt is not None else "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


class Capitulo(object):
    def __init__(self, titulo, cuerpo_xhtml, nivel=1, tipo="chapter", clase="capitulo"):
        self.titulo = titulo or "Seccion"
        self.cuerpo = cuerpo_xhtml
        self.nivel = nivel
        self.tipo = tipo
        self.clase = clase
        self.nombre = None  # asignado al construir

    @property
    def tiene_mathml(self):
        return "<math" in self.cuerpo

    @property
    def tiene_svg(self):
        return "<svg" in self.cuerpo or ".svg" in self.cuerpo


class Recurso(object):
    """Recurso binario o textual incrustado (imagenes, fuentes)."""

    def __init__(self, ruta_origen, nombre_interno, media_type):
        self.ruta_origen = ruta_origen
        self.nombre_interno = nombre_interno
        self.media_type = media_type


class LibroEpub(object):
    def __init__(
        self,
        titulo,
        autor,
        idioma="es",
        identificador=None,
        descripcion=None,
        editor=None,
        materias=None,
        fecha=None,
        css=None,
    ):
        self.titulo = titulo
        self.autor = autor
        self.idioma = idioma or "es"
        self.identificador = identificador or ("urn:uuid:%s" % uuid.uuid4())
        self.descripcion = descripcion
        self.editor = editor
        self.materias = list(materias or [])
        self.fecha = fecha or datetime.utcnow().strftime("%Y-%m-%d")
        self.css = css or CSS_POR_DEFECTO
        self.capitulos = []
        self.recursos = []

    # -- construccion ---------------------------------------------------
    def agregar_capitulo(self, capitulo):
        capitulo.nombre = "texto/cap-%03d.xhtml" % (len(self.capitulos) + 1)
        self.capitulos.append(capitulo)
        return capitulo

    def agregar_recurso(self, ruta_origen, nombre_interno=None, media_type=None):
        base = nombre_interno or os.path.basename(ruta_origen)
        if media_type is None:
            media_type = adivinar_media_type(base)
        rec = Recurso(ruta_origen, base, media_type)
        self.recursos.append(rec)
        return rec

    # -- OPF ------------------------------------------------------------
    def _manifest(self):
        items = [
            '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
            '<item id="css" href="estilo.css" media-type="text/css"/>',
        ]
        for idx, cap in enumerate(self.capitulos, 1):
            props = []
            if cap.tiene_mathml:
                props.append("mathml")
            if cap.tiene_svg:
                props.append("svg")
            atributo = ' properties="%s"' % " ".join(props) if props else ""
            items.append(
                '<item id="cap%03d" href="%s" media-type="application/xhtml+xml"%s/>'
                % (idx, cap.nombre, atributo)
            )
        for idx, rec in enumerate(self.recursos, 1):
            items.append(
                '<item id="res%03d" href="%s" media-type="%s"/>'
                % (idx, rec.nombre_interno, rec.media_type)
            )
        return "\n    ".join(items)

    def _spine(self):
        refs = []
        for idx in range(1, len(self.capitulos) + 1):
            refs.append('<itemref idref="cap%03d"/>' % idx)
        return "\n    ".join(refs)

    def _opf(self):
        materias = "\n    ".join(
            "<dc:subject>%s</dc:subject>" % _esc(m) for m in self.materias
        )
        descripcion = (
            "<dc:description>%s</dc:description>" % _esc(self.descripcion)
            if self.descripcion
            else ""
        )
        editor = (
            "<dc:publisher>%s</dc:publisher>" % _esc(self.editor) if self.editor else ""
        )
        return """<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="%(ns_opf)s" version="3.0" unique-identifier="pub-id"
         xml:lang="%(idioma)s" prefix="dcterms: http://purl.org/dc/terms/">
  <metadata xmlns:dc="%(ns_dc)s">
    <dc:identifier id="pub-id">%(id)s</dc:identifier>
    <dc:title>%(titulo)s</dc:title>
    <dc:language>%(idioma)s</dc:language>
    <dc:creator id="creador">%(autor)s</dc:creator>
    <dc:date>%(fecha)s</dc:date>
    %(descripcion)s
    %(editor)s
    %(materias)s
    <meta refines="#creador" property="role" scheme="marc:relators">aut</meta>
    <meta property="dcterms:modified">%(modificado)s</meta>
    <meta property="schema:accessMode">textual</meta>
    <meta property="schema:accessMode">visual</meta>
    <meta property="schema:accessibilityFeature">structuralNavigation</meta>
    <meta property="schema:accessibilityFeature">MathML</meta>
    <meta property="schema:accessibilityFeature">tableOfContents</meta>
  </metadata>
  <manifest>
    %(manifest)s
  </manifest>
  <spine>
    %(spine)s
  </spine>
</package>
""" % {
            "ns_opf": NS_OPF,
            "ns_dc": NS_DC,
            "id": _esc(self.identificador),
            "titulo": _esc(self.titulo),
            "idioma": _esc(self.idioma),
            "autor": _esc(self.autor),
            "fecha": _esc(self.fecha),
            "descripcion": descripcion,
            "editor": editor,
            "materias": materias,
            "modificado": _ahora_iso(),
            "manifest": self._manifest(),
            "spine": self._spine(),
        }

    # -- navegacion -----------------------------------------------------
    def _nav(self):
        filas = []
        nivel_actual = 0
        for cap in self.capitulos:
            nivel = max(1, cap.nivel)
            if nivel_actual == 0:
                filas.append("<ol>")
                nivel_actual = nivel
            elif nivel > nivel_actual:
                filas.append("<ol>")
                nivel_actual = nivel
            elif nivel < nivel_actual:
                while nivel_actual > nivel:
                    filas.append("</li></ol>")
                    nivel_actual -= 1
                filas.append("</li>")
            else:
                filas.append("</li>")
            filas.append(
                '<li><a href="%s">%s</a>' % (cap.nombre, _esc(cap.titulo))
            )
        if nivel_actual:
            filas.append("</li>")
            while nivel_actual > 1:
                filas.append("</ol></li>")
                nivel_actual -= 1
            filas.append("</ol>")
        toc = "\n".join(filas)

        cuerpo = (
            '<nav epub:type="toc" id="toc" role="doc-toc">\n'
            "<h1>Indice</h1>\n%s\n</nav>\n"
            '<nav epub:type="landmarks" hidden="hidden">\n<h2>Referencias</h2>\n'
            '<ol><li><a epub:type="bodymatter" href="%s">Inicio del contenido</a></li></ol>\n'
            "</nav>"
        ) % (toc, self.capitulos[0].nombre if self.capitulos else "texto/cap-001.xhtml")

        return """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml"
      xmlns:epub="http://www.idpf.org/2007/ops"
      lang="%(idioma)s" xml:lang="%(idioma)s">
<head>
  <meta charset="utf-8"/>
  <title>Indice</title>
  <link rel="stylesheet" type="text/css" href="estilo.css"/>
</head>
<body>
%(cuerpo)s
</body>
</html>
""" % {"idioma": _esc(self.idioma), "cuerpo": cuerpo}

    # -- escritura ------------------------------------------------------
    def escribir(self, destino):
        carpeta = os.path.dirname(os.path.abspath(destino))
        if carpeta and not os.path.isdir(carpeta):
            os.makedirs(carpeta)

        if not self.capitulos:
            raise ValueError("El EPUB no tiene capitulos.")

        with zipfile.ZipFile(destino, "w") as z:
            # 1) mimetype sin comprimir y primero.
            info = zipfile.ZipInfo("mimetype")
            info.compress_type = zipfile.ZIP_STORED
            z.writestr(info, "application/epub+zip")

            def _add(nombre, contenido):
                z.writestr(
                    nombre,
                    contenido.encode("utf-8") if isinstance(contenido, str) else contenido,
                    zipfile.ZIP_DEFLATED,
                )

            _add("META-INF/container.xml", CONTAINER_XML)
            _add("OEBPS/content.opf", self._opf())
            _add("OEBPS/nav.xhtml", self._nav())
            _add("OEBPS/estilo.css", self.css)

            for cap in self.capitulos:
                profundidad = cap.nombre.count("/")
                css_rel = ("../" * profundidad) + "estilo.css"
                _add(
                    "OEBPS/" + cap.nombre,
                    PLANTILLA_XHTML
                    % {
                        "idioma": _esc(self.idioma),
                        "titulo": _esc(cap.titulo),
                        "css": css_rel,
                        "tipo": cap.tipo,
                        "clase": cap.clase,
                        "cuerpo": cap.cuerpo,
                    },
                )

            for rec in self.recursos:
                if os.path.isfile(rec.ruta_origen):
                    with open(rec.ruta_origen, "rb") as fh:
                        _add("OEBPS/" + rec.nombre_interno, fh.read())

        return destino


def adivinar_media_type(nombre):
    ext = os.path.splitext(nombre)[1].lower()
    return {
        ".svg": "image/svg+xml",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".gif": "image/gif",
        ".webp": "image/webp",
        ".css": "text/css",
        ".woff": "font/woff",
        ".woff2": "font/woff2",
        ".ttf": "font/ttf",
        ".otf": "font/otf",
    }.get(ext, "application/octet-stream")


CSS_POR_DEFECTO = """@charset "utf-8";

/* Tipografia y particion de palabras en espanol */
html { font-size: 100%; }

body {
  font-family: Georgia, "Times New Roman", serif;
  line-height: 1.55;
  margin: 0 1.1em;
  text-align: justify;
  -webkit-hyphens: auto;
  -epub-hyphens: auto;
  hyphens: auto;
  hyphenate-limit-chars: 6 3 3;
  orphans: 2;
  widows: 2;
}

h1, h2, h3, h4, h5, h6 {
  font-family: Helvetica, Arial, sans-serif;
  line-height: 1.25;
  text-align: left;
  hyphens: none;
  -webkit-hyphens: none;
  page-break-after: avoid;
  break-after: avoid;
}

h1 { font-size: 1.6em; margin: 1.2em 0 0.7em; border-bottom: 2px solid #333; padding-bottom: 0.25em; }
h2 { font-size: 1.32em; margin: 1.3em 0 0.6em; }
h3 { font-size: 1.14em; margin: 1.1em 0 0.5em; }
h4 { font-size: 1.02em; margin: 1em 0 0.45em; font-style: italic; }

p { margin: 0 0 0.75em; }

/* Enlaces visibles tambien al imprimir */
a { color: #1a4d8f; text-decoration: underline; }

/* Tablas */
.tabla-envoltura { overflow-x: auto; margin: 1em 0; }

table {
  border-collapse: collapse;
  width: 100%;
  font-size: 0.86em;
  font-family: Helvetica, Arial, sans-serif;
  hyphens: none;
  -webkit-hyphens: none;
  page-break-inside: avoid;
  break-inside: avoid;
}

th, td {
  border: 1px solid #9a9a9a;
  padding: 0.32em 0.45em;
  text-align: left;
  vertical-align: top;
}

th { background-color: #ececec; font-weight: bold; }
tbody tr:nth-child(even) { background-color: #f7f7f7; }

/* Codigo */
pre {
  background-color: #f4f4f4;
  border: 1px solid #d0d0d0;
  border-left: 4px solid #666;
  padding: 0.6em 0.7em;
  overflow-x: auto;
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: "DejaVu Sans Mono", Consolas, monospace;
  font-size: 0.8em;
  line-height: 1.35;
  hyphens: none;
  -webkit-hyphens: none;
  text-align: left;
}

code {
  font-family: "DejaVu Sans Mono", Consolas, monospace;
  font-size: 0.88em;
  background-color: #f0f0f0;
  padding: 0.05em 0.25em;
  hyphens: none;
  -webkit-hyphens: none;
}

pre code { background: none; padding: 0; font-size: 1em; }

/* Citas y avisos */
blockquote {
  margin: 1em 0.6em;
  padding: 0.5em 0.9em;
  border-left: 4px solid #7a7a7a;
  background-color: #fafafa;
  font-style: italic;
}

blockquote p:last-child { margin-bottom: 0; }

/* Listas */
ul, ol { margin: 0 0 0.8em 1.4em; padding: 0; }
li { margin-bottom: 0.28em; text-align: left; }
li.tarea { list-style-type: none; margin-left: -1.1em; }
li.tarea input { margin-right: 0.4em; }

/* Matematicas */
math { font-size: 1em; }

.formula-bloque {
  margin: 1em 0;
  text-align: center;
  page-break-inside: avoid;
  break-inside: avoid;
}

.formula-alt {
  display: block;
  font-family: "DejaVu Sans Mono", Consolas, monospace;
  font-size: 0.82em;
  color: #444;
  text-align: center;
  margin-top: 0.25em;
}

/* Figuras y diagramas */
figure {
  margin: 1.2em 0;
  text-align: center;
  page-break-inside: avoid;
  break-inside: avoid;
}

figure img, figure svg {
  max-width: 100%;
  height: auto;
}

figcaption {
  font-family: Helvetica, Arial, sans-serif;
  font-size: 0.8em;
  color: #444;
  margin-top: 0.45em;
  text-align: center;
  font-style: italic;
}

/* Portada */
.portada { text-align: center; margin-top: 12%; }
.portada h1 { border: none; font-size: 2em; margin-bottom: 0.3em; }
.portada .subtitulo { font-size: 1.15em; color: #333; margin-bottom: 2em; }
.portada dl { text-align: left; display: inline-block; font-size: 0.92em; }
.portada dt { font-weight: bold; margin-top: 0.5em; font-family: Helvetica, Arial, sans-serif; }
.portada dd { margin: 0 0 0.2em 0; }

.aviso-legal {
  border: 1px solid #b00;
  background-color: #fff5f5;
  padding: 0.7em 0.9em;
  margin: 1.2em 0;
  font-size: 0.9em;
}

hr { border: none; border-top: 1px solid #bbb; margin: 1.6em 0; }
"""


CSS_IMPRESION_A4 = """@charset "utf-8";

@page {
  size: A4;
  margin: 25mm 20mm 25mm 20mm;
}

@media print {
  a { color: #000; }
  a[href^="http"]::after { content: " (" attr(href) ")"; font-size: 0.75em; word-break: break-all; }
  h1, h2 { page-break-after: avoid; }
  table, figure, pre, .formula-bloque { page-break-inside: avoid; }
  .salto-pagina { page-break-before: always; }
}
"""
