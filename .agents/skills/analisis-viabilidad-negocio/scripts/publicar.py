#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Publica el informe en Markdown, EPUB, HTML de impresion y PDF si es posible.

Caracteristicas
---------------
* Codificacion UTF-8 en todas las salidas y metadatos en espanol
  (``dc:language=es``, ``lang="es"``), lo que activa la particion de palabras.
* Formulas LaTeX convertidas a MathML nativo de EPUB 3 (con pandoc si existe,
  o con el conversor propio incluido en la skill).
* Diagramas Mermaid renderizados a SVG e incrustados como figuras numeradas;
  en el Markdown se conservan como bloques ``mermaid`` para que GitHub los
  dibuje de forma nativa.
* Indice generado automaticamente y comentarios de trabajo eliminados de las
  salidas publicables.

Uso
---
  python3 publicar.py --informe informes/mi-caso/informe.md
  python3 publicar.py --informe informe.md --formatos md,epub,html,pdf --mermaid remoto
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ag_lib import diagramas, epub as epubmod, markdown_min as mm  # noqa: E402
from ag_lib.config import (  # noqa: E402
    MODOS_FIGURA,
    MODOS_MATEMATICAS,
    MODOS_MERMAID,
    ConfigError,
    cargar_config,
    construir_config,
    contar_palabras,
    palabras_a_paginas,
)
from ag_lib.mates import latex_a_mathml, latex_a_texto  # noqa: E402

# --------------------------------------------------------------------------
# Extraccion de matematicas
# --------------------------------------------------------------------------

_RE_BLOQUE_DOLAR = re.compile(r"(?<!\\)\$\$(.+?)(?<!\\)\$\$", re.S)
_RE_BLOQUE_CORCHETE = re.compile(r"(?<!\\)\\\[(.+?)(?<!\\)\\\]", re.S)
_RE_INLINE_PAREN = re.compile(r"(?<!\\)\\\((.+?)(?<!\\)\\\)", re.S)
_RE_INLINE_DOLAR = re.compile(r"(?<!\\)(?<!\$)\$(?!\s)([^$\n]{1,300}?)(?<!\s)\$(?!\$)")

_SOLO_MONEDA = re.compile(r"^[\d\s.,%:+-]*$")


def _es_matematica(contenido):
    """Evita confundir cantidades monetarias con matematicas en linea."""
    c = (contenido or "").strip()
    if not c:
        return False
    if _SOLO_MONEDA.match(c):
        return False
    return True


class ExtractorPublicacion(mm.Extractor):
    """Extractor que renderiza Mermaid como figura y LaTeX como MathML."""

    def __init__(
        self,
        carpeta_figuras,
        prefijo_img,
        modo_mermaid="auto",
        modo_mates="mathml",
        formato_figuras="auto",
    ):
        mm.Extractor.__init__(self)
        self.carpeta_figuras = carpeta_figuras
        self.prefijo_img = prefijo_img
        self.modo_mermaid = modo_mermaid
        self.modo_mates = modo_mates
        self.formato_figuras = formato_figuras
        self.figuras = []
        self.avisos = []
        self.n_formulas = 0
        self.n_mathml = 0
        self.recursos = []

    # -- Mermaid --------------------------------------------------------
    def reservar_bloque(self, bloque):
        lang = (bloque.get("lang") or "").lower()
        if lang == "mermaid":
            return self.reservar(self._figura_mermaid(bloque["contenido"]))
        if lang in ("math", "latex"):
            return self.reservar(self._formula(bloque["contenido"], display=True))
        return mm.Extractor.reservar_bloque(self, bloque)

    def _figura_mermaid(self, codigo):
        numero = len(self.figuras) + 1
        for aviso in diagramas.validar_sintaxis(codigo):
            self.avisos.append("Figura %d: %s" % (numero, aviso))

        titulo = diagramas.extraer_titulo(codigo) or "Diagrama %d" % numero
        base = os.path.join(self.carpeta_figuras, "fig-%03d" % numero)

        res = diagramas.renderizar(
            codigo, base, self.modo_mermaid, formato=self.formato_figuras
        )
        self.figuras.append(
            {
                "numero": numero,
                "titulo": titulo,
                "ok": res.ok,
                "ruta": res.ruta,
                "formato": res.formato,
            }
        )

        if res.ok:
            nombre = os.path.basename(res.ruta)
            interno = "%s/%s" % (self.prefijo_img, nombre)
            self.recursos.append((res.ruta, interno))
            if res.aviso:
                self.avisos.append("Figura %d: %s" % (numero, res.aviso))
            return (
                '<figure class="diagrama" id="figura-%d">'
                '<img src="../%s" alt="%s"/>'
                "<figcaption>Figura %d. %s</figcaption>"
                "</figure>"
            ) % (numero, interno, mm.escapar(titulo), numero, mm.escapar(titulo))

        if res.aviso:
            self.avisos.append("Figura %d: %s" % (numero, res.aviso))
        return (
            '<figure class="diagrama diagrama-sin-render" id="figura-%d">'
            "<pre><code>%s</code></pre>"
            "<figcaption>Figura %d. %s (codigo Mermaid; no se pudo rasterizar)</figcaption>"
            "</figure>"
        ) % (numero, mm.escapar(codigo), numero, mm.escapar(titulo))

    # -- Matematicas ----------------------------------------------------
    def _formula(self, tex, display=False):
        self.n_formulas += 1
        tex = (tex or "").strip()

        if self.modo_mates == "verbatim":
            alt = latex_a_texto(tex)
            if display:
                return '<div class="formula-bloque"><code>%s</code></div>' % mm.escapar(alt)
            return "<code>%s</code>" % mm.escapar(alt)

        mathml, avisos = latex_a_mathml(tex, display=display)
        for a in avisos:
            self.avisos.append("Formula %d: %s" % (self.n_formulas, a))
        if not mathml:
            return ""
        self.n_mathml += 1

        if display:
            alt = latex_a_texto(tex)
            return (
                '<div class="formula-bloque">%s'
                '<span class="formula-alt">%s</span></div>'
            ) % (mathml, mm.escapar(alt))
        return mathml

    def preprocesar_matematicas(self, texto):
        """Sustituye las formulas por marcadores antes de convertir Markdown."""

        def _bloque(m):
            return "\n\n" + self.reservar(self._formula(m.group(1), display=True)) + "\n\n"

        def _inline(m):
            if not _es_matematica(m.group(1)):
                return m.group(0)
            return self.reservar(self._formula(m.group(1), display=False))

        texto = _RE_BLOQUE_DOLAR.sub(_bloque, texto)
        texto = _RE_BLOQUE_CORCHETE.sub(_bloque, texto)
        texto = _RE_INLINE_PAREN.sub(_inline, texto)
        texto = _RE_INLINE_DOLAR.sub(_inline, texto)
        return texto


# --------------------------------------------------------------------------
# Utilidades de Markdown
# --------------------------------------------------------------------------


def limpiar_comentarios(md):
    """Elimina los comentarios de trabajo del andamiaje."""
    return re.sub(r"<!--.*?-->", "", md, flags=re.S)


def _ancla_github(titulo):
    t = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode("ascii")
    t = t.lower()
    t = re.sub(r"[^\w\s-]", "", t)
    t = re.sub(r"\s+", "-", t.strip())
    return re.sub(r"-{2,}", "-", t)


def generar_indice(md, nivel_max=3):
    """Construye una tabla de contenidos en Markdown a partir de los H2/H3."""
    md_sin, _bloques = mm.extraer_bloques_cercados(md)
    lineas = []
    vistos = {}
    for linea in md_sin.split("\n"):
        m = re.match(r"^(#{2,%d})\s+(.*?)\s*#*\s*$" % nivel_max, linea)
        if not m:
            continue
        nivel = len(m.group(1))
        titulo = mm.texto_plano(m.group(2))
        if titulo.lower() in ("indice", "tabla de contenidos"):
            continue
        ancla = _ancla_github(titulo)
        if ancla in vistos:
            vistos[ancla] += 1
            ancla = "%s-%d" % (ancla, vistos[ancla])
        else:
            vistos[ancla] = 0
        lineas.append("%s- [%s](#%s)" % ("  " * (nivel - 2), titulo, ancla))
    return "\n".join(lineas)


def insertar_indice(md):
    indice = generar_indice(md)
    if not indice:
        return md
    if re.search(r"<!--\s*INDICE.*?-->", md, re.S):
        return re.sub(r"<!--\s*INDICE.*?-->", indice, md, count=1, flags=re.S)
    m = re.search(r"^##\s+Indice\s*$", md, re.M)
    if m:
        fin = md.find("\n", m.end())
        return md[: fin + 1] + "\n" + indice + "\n" + md[fin + 1 :]
    return md


# --------------------------------------------------------------------------
# Construccion de salidas
# --------------------------------------------------------------------------


def construir_markdown(md, destino):
    salida = insertar_indice(md)
    salida = limpiar_comentarios(salida)
    salida = re.sub(r"\n{4,}", "\n\n\n", salida)
    with open(destino, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(salida.strip() + "\n")
    return destino


def _portada_xhtml(cfg, titulo):
    filas = [
        ("Tema analizado", cfg.get("tema")),
        ("Publico objetivo", cfg.get("publico_etiqueta") or cfg.get("publico")),
        ("Tono", cfg.get("tono_etiqueta") or cfg.get("tono")),
        ("Profundidad", cfg.get("profundidad_etiqueta") or cfg.get("profundidad")),
        (
            "Extension objetivo",
            "%s palabras (~%s paginas A4)"
            % (cfg.get("palabras_objetivo"), cfg.get("paginas_objetivo")),
        ),
        ("Ambito geografico", cfg.get("geografia")),
        ("Fecha de corte", cfg.get("fecha_corte")),
        ("Autoria", cfg.get("autor")),
    ]
    dl = "".join(
        "<dt>%s</dt><dd>%s</dd>" % (mm.escapar(k), mm.escapar(v))
        for k, v in filas
        if v
    )
    return (
        '<div class="portada">'
        "<h1>%s</h1>"
        '<p class="subtitulo">Analisis de tendencia, validacion y viabilidad de negocio</p>'
        "<dl>%s</dl>"
        '<div class="aviso-legal"><strong>Aviso.</strong> Documento metodologico. '
        "No constituye asesoramiento legal, fiscal, laboral, financiero ni de inversion. "
        "Verifica toda norma, ayuda, tipo o tramite en fuentes oficiales vigentes antes de actuar. "
        "El contenido de las fuentes citadas ha sido parafraseado para cumplir sus licencias.</div>"
        "</div>"
    ) % (mm.escapar(titulo), dl)


def construir_epub(md, destino, cfg, carpeta_figuras):
    titulo = _titulo_documento(md) or ("Analisis de viabilidad: %s" % cfg.get("tema"))

    extractor = ExtractorPublicacion(
        carpeta_figuras=carpeta_figuras,
        prefijo_img="imagenes",
        modo_mermaid=cfg.get("mermaid", "auto"),
        modo_mates=cfg.get("matematicas", "mathml"),
        formato_figuras=cfg.get("figuras", "auto"),
    )

    cuerpo = limpiar_comentarios(md)
    cuerpo = _quitar_titulo_h1(cuerpo)
    cuerpo = _quitar_seccion_indice(cuerpo)

    libro = epubmod.LibroEpub(
        titulo=titulo,
        autor=cfg.get("autor") or "Autoria por definir",
        idioma=cfg.get("idioma", "es"),
        descripcion="Analisis de tendencia, validacion y viabilidad de negocio sobre %s."
        % cfg.get("tema"),
        editor="Skill analisis-viabilidad-negocio",
        materias=[
            "Analisis de mercado",
            "Viabilidad de negocio",
            "Emprendimiento",
            cfg.get("tema"),
        ],
        css=epubmod.CSS_POR_DEFECTO,
    )

    libro.agregar_capitulo(
        epubmod.Capitulo(
            titulo="Portada",
            cuerpo_xhtml=_portada_xhtml(cfg, titulo),
            nivel=1,
            tipo="titlepage",
            clase="portada-seccion",
        )
    )

    capitulos = mm.dividir_por_encabezados(cuerpo, nivel=2)
    for cap in capitulos:
        texto = cap["contenido"]
        if not texto.strip():
            continue
        texto = extractor.preprocesar_matematicas(texto)
        xhtml = mm.convertir(texto, extractor)
        xhtml = extractor.restaurar(xhtml)
        libro.agregar_capitulo(
            epubmod.Capitulo(
                titulo=cap["titulo"] or "Introduccion",
                cuerpo_xhtml=xhtml,
                nivel=1 if (cap["nivel"] or 2) <= 2 else 2,
            )
        )

    for ruta, interno in extractor.recursos:
        libro.agregar_recurso(ruta, interno)

    libro.escribir(destino)
    return destino, extractor


def construir_html(md, destino, cfg, carpeta_figuras, para_impresion=True):
    """HTML autocontenido con CSS de impresion A4 (base para generar PDF)."""
    titulo = _titulo_documento(md) or ("Analisis de viabilidad: %s" % cfg.get("tema"))

    extractor = ExtractorPublicacion(
        carpeta_figuras=carpeta_figuras,
        prefijo_img="figuras",
        modo_mermaid=cfg.get("mermaid", "auto"),
        modo_mates=cfg.get("matematicas", "mathml"),
        formato_figuras=cfg.get("figuras", "auto"),
    )

    cuerpo = limpiar_comentarios(md)
    cuerpo = insertar_indice(cuerpo)
    cuerpo = extractor.preprocesar_matematicas(cuerpo)
    xhtml = extractor.restaurar(mm.convertir(cuerpo, extractor))
    # En HTML las figuras viven junto al documento, no en OEBPS/texto.
    xhtml = xhtml.replace('src="../figuras/', 'src="figuras/')

    css = epubmod.CSS_POR_DEFECTO + "\n" + (epubmod.CSS_IMPRESION_A4 if para_impresion else "")
    html = """<!DOCTYPE html>
<html lang="%(idioma)s" xml:lang="%(idioma)s">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>%(titulo)s</title>
<style>
%(css)s
body { max-width: 210mm; margin: 0 auto; padding: 0 12mm; }
</style>
</head>
<body>
%(cuerpo)s
</body>
</html>
""" % {
        "idioma": cfg.get("idioma", "es"),
        "titulo": mm.escapar(titulo),
        "css": css,
        "cuerpo": xhtml,
    }

    with open(destino, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html)
    return destino, extractor


def construir_pdf(ruta_html, destino):
    """Intenta convertir el HTML a PDF con las herramientas disponibles."""
    intentos = []

    if shutil.which("weasyprint"):
        intentos.append(["weasyprint", "-e", "utf-8", ruta_html, destino])
    if shutil.which("wkhtmltopdf"):
        intentos.append(
            ["wkhtmltopdf", "--encoding", "utf-8", "--page-size", "A4",
             "--enable-local-file-access", ruta_html, destino]
        )
    if shutil.which("prince"):
        intentos.append(["prince", ruta_html, "-o", destino])
    for nav in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "microsoft-edge"):
        if shutil.which(nav):
            intentos.append(
                [nav, "--headless=new", "--disable-gpu", "--no-sandbox",
                 "--print-to-pdf=%s" % destino, "--no-pdf-header-footer",
                 "file://%s" % os.path.abspath(ruta_html)]
            )
            break
    if shutil.which("pandoc"):
        intentos.append(["pandoc", ruta_html, "-o", destino, "--pdf-engine=weasyprint"])

    for cmd in intentos:
        try:
            proc = subprocess.run(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300, check=False
            )
        except Exception:
            continue
        if proc.returncode == 0 and os.path.isfile(destino) and os.path.getsize(destino) > 1000:
            return destino, cmd[0]
    return None, None


# --------------------------------------------------------------------------
# Helpers de titulo
# --------------------------------------------------------------------------


def _titulo_documento(md):
    m = re.search(r"^#\s+(.+?)\s*$", md, re.M)
    return mm.texto_plano(m.group(1)) if m else None


def _quitar_titulo_h1(md):
    return re.sub(r"^#\s+.+?$\n?", "", md, count=1, flags=re.M)


def _quitar_seccion_indice(md):
    """El EPUB ya tiene navegacion propia; el indice manual es redundante."""
    return re.sub(
        r"^##\s+Indice\s*$.*?(?=^##\s+|\Z)", "", md, count=1, flags=re.M | re.S
    )


# --------------------------------------------------------------------------
# Principal
# --------------------------------------------------------------------------


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="publicar.py",
        description="Publica el informe en Markdown, EPUB, HTML y PDF.",
    )
    p.add_argument("--informe", required=True, help="Ruta del informe Markdown fuente.")
    p.add_argument("--config", default=None, help="Ruta de informe.config.json.")
    p.add_argument("--salida", default=None, help="Carpeta de publicacion (defecto: publicado/).")
    p.add_argument("--formatos", default=None, help="Sobrescribe los formatos: md,epub,html,pdf.")
    p.add_argument(
        "--mermaid",
        default=None,
        choices=list(MODOS_MERMAID),
        help="Modo de render de los diagramas Mermaid.",
    )
    p.add_argument(
        "--matematicas",
        default=None,
        choices=list(MODOS_MATEMATICAS),
        help="Modo de render de las formulas.",
    )
    p.add_argument(
        "--figuras",
        default=None,
        choices=list(MODOS_FIGURA),
        help="Formato de las figuras: auto (recomendado), svg o png.",
    )
    p.add_argument("--nombre", default=None, help="Nombre base de los ficheros de salida.")
    args = p.parse_args(argv)

    if not os.path.isfile(args.informe):
        print("ERROR: no existe el informe %s" % args.informe, file=sys.stderr)
        return 2

    with open(args.informe, "r", encoding="utf-8") as fh:
        md = fh.read()

    ruta_cfg = args.config or os.path.join(os.path.dirname(args.informe), "informe.config.json")
    try:
        cfg = cargar_config(ruta_cfg)
    except ConfigError:
        titulo = _titulo_documento(md) or "Informe de viabilidad"
        cfg = construir_config(tema=titulo)
        print("AVISO: sin informe.config.json; se usan valores por defecto.")

    if args.formatos:
        cfg.datos["formatos"] = [f.strip().lower() for f in args.formatos.split(",") if f.strip()]
    if args.mermaid:
        cfg.datos["mermaid"] = args.mermaid
    if args.matematicas:
        cfg.datos["matematicas"] = args.matematicas
    if args.figuras:
        cfg.datos["figuras"] = args.figuras

    base_dir = os.path.dirname(os.path.abspath(args.informe))
    salida = args.salida or os.path.join(base_dir, "publicado")
    figuras = os.path.join(salida, "figuras")
    for d in (salida, figuras):
        if not os.path.isdir(d):
            os.makedirs(d)

    nombre = args.nombre or (cfg.get("slug") or "informe")
    formatos = cfg.get("formatos") or ["md", "epub"]
    generados = []
    avisos = []
    figuras_info = []
    formulas = 0

    print("=" * 74)
    print("PUBLICACION DEL INFORME")
    print("=" * 74)
    print("Fuente     : %s" % args.informe)
    print("Salida     : %s" % salida)
    print("Formatos   : %s" % ", ".join(formatos))
    print("Mermaid    : %s (motor detectado: %s) | figuras: %s"
          % (cfg.get("mermaid"), diagramas.detectar_motor(cfg.get("mermaid")) or "ninguno",
             cfg.get("figuras", "auto")))
    print("Formulas   : %s%s" % (cfg.get("matematicas"),
                                 " (pandoc disponible)" if shutil.which("pandoc") else ""))
    print("-" * 74)

    if "md" in formatos:
        destino = os.path.join(salida, nombre + ".md")
        construir_markdown(md, destino)
        generados.append(destino)
        print("[OK ] Markdown  -> %s" % destino)

    if "epub" in formatos:
        destino = os.path.join(salida, nombre + ".epub")
        try:
            _r, extractor = construir_epub(md, destino, cfg, figuras)
            generados.append(destino)
            avisos.extend(extractor.avisos)
            figuras_info = extractor.figuras
            formulas = extractor.n_formulas
            print(
                "[OK ] EPUB      -> %s (%d figuras, %d formulas, %d en MathML)"
                % (destino, len(extractor.figuras), extractor.n_formulas, extractor.n_mathml)
            )
        except Exception as exc:
            print("[ERR] EPUB      -> %s" % exc)
            avisos.append("Fallo al generar el EPUB: %s" % exc)

    necesita_html = "html" in formatos or "pdf" in formatos
    ruta_html = None
    if necesita_html:
        ruta_html = os.path.join(salida, nombre + ".html")
        try:
            _r, extractor = construir_html(md, ruta_html, cfg, figuras)
            if "html" in formatos:
                generados.append(ruta_html)
            avisos.extend(extractor.avisos)
            if not figuras_info:
                figuras_info = extractor.figuras
            formulas = max(formulas, extractor.n_formulas)
            print("[OK ] HTML A4   -> %s" % ruta_html)
        except Exception as exc:
            print("[ERR] HTML      -> %s" % exc)
            avisos.append("Fallo al generar el HTML: %s" % exc)
            ruta_html = None

    if "pdf" in formatos:
        if ruta_html:
            destino = os.path.join(salida, nombre + ".pdf")
            pdf, motor = construir_pdf(ruta_html, destino)
            if pdf:
                generados.append(pdf)
                print("[OK ] PDF       -> %s (motor: %s)" % (pdf, motor))
            else:
                print("[--- ] PDF      -> no hay motor de PDF disponible.")
                print("       Abre el HTML e imprime a PDF (A4), o instala weasyprint:")
                print("         pip install weasyprint  /  npm i -g puppeteer")
                avisos.append(
                    "PDF no generado: instala weasyprint, wkhtmltopdf o un navegador headless."
                )
        if "html" not in formatos and ruta_html and os.path.isfile(ruta_html):
            pass  # se conserva como intermedio util

    palabras = contar_palabras(md)
    print("-" * 74)
    print("Palabras (cuerpo)   : %d" % palabras)
    print("Paginas A4 estimadas: %s" % palabras_a_paginas(palabras, cfg.get("palabras_por_pagina")))
    if figuras_info:
        ok = sum(1 for f in figuras_info if f["ok"])
        svg = sum(1 for f in figuras_info if f.get("formato") == "svg")
        png = sum(1 for f in figuras_info if f.get("formato") == "png")
        print("Diagramas Mermaid   : %d (%d renderizados: %d SVG, %d PNG)"
              % (len(figuras_info), ok, svg, png))
    print("Formulas detectadas : %d" % formulas)

    unicos = []
    for a in avisos:
        if a not in unicos:
            unicos.append(a)
    avisos = unicos
    if avisos:
        print("-" * 74)
        print("AVISOS (%d):" % len(avisos))
        for a in avisos[:25]:
            print("  - %s" % a)
        if len(avisos) > 25:
            print("  ... y %d mas" % (len(avisos) - 25))

    print("=" * 74)
    print("Ficheros generados:")
    for g in generados:
        try:
            tam = os.path.getsize(g)
        except OSError:
            tam = 0
        print("  %-58s %8.1f KB" % (g, tam / 1024.0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
