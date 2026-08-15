"""Render de diagramas Mermaid a SVG con estrategia en capas.

Orden de preferencia:

1. ``mmdc`` instalado en el PATH (mermaid-cli).
2. ``npx -y @mermaid-js/mermaid-cli`` (requiere Node y red la primera vez).
3. Servicio remoto opcional y explicito (``--mermaid remoto``).
4. Degradacion honesta: el diagrama se conserva como bloque de codigo y se
   anota un aviso, de modo que el EPUB nunca queda roto.

En el Markdown de salida los bloques ``mermaid`` se dejan intactos porque
GitHub, GitLab y muchos visores los renderizan de forma nativa.
"""

from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import tempfile

TIPOS_MERMAID = (
    "flowchart", "graph", "sequenceDiagram", "classDiagram", "stateDiagram",
    "stateDiagram-v2", "erDiagram", "journey", "gantt", "pie", "quadrantChart",
    "requirementDiagram", "gitGraph", "mindmap", "timeline", "sankey-beta",
    "xychart-beta", "block-beta", "packet-beta", "kanban", "architecture-beta",
    "radar-beta", "treemap-beta", "C4Context", "C4Container", "zenuml",
)

SERVICIO_REMOTO = "https://kroki.io/mermaid/svg/"
SERVICIO_REMOTO_PNG = "https://kroki.io/mermaid/png/"

# Escala de rasterizado para PNG. 3x da nitidez suficiente para A4 impreso.
ESCALA_PNG = 3

FORMATOS_FIGURA = ("auto", "svg", "png")

# Cache de motores ya descartados en esta ejecucion. Sin esto, un informe con
# ocho diagramas reintentaria ocho veces una instalacion de npx que falla,
# multiplicando el tiempo de espera.
_MOTORES_FALLIDOS = set()

# Cache de diagramas ya renderizados en esta ejecucion, indexado por el hash del
# codigo. Al publicar EPUB y HTML en la misma pasada, cada diagrama se pediria
# dos veces; con la cache se rasteriza una sola vez.
_CACHE_RENDER = {}


class ResultadoRender(object):
    def __init__(self, ruta=None, motor=None, aviso=None, formato=None):
        self.ruta = ruta
        self.motor = motor
        self.aviso = aviso
        self.formato = formato

    @property
    def ok(self):
        return bool(self.ruta)


def _comando_disponible(cmd):
    return shutil.which(cmd) is not None


def detectar_motor(modo="auto"):
    """Devuelve el identificador del motor de render disponible."""
    if modo == "off":
        return None
    if modo == "remoto":
        return None if "remoto" in _MOTORES_FALLIDOS else "remoto"
    if _comando_disponible("mmdc") and "mmdc" not in _MOTORES_FALLIDOS:
        return "mmdc"
    if modo in ("auto", "local") and _comando_disponible("npx") and "npx" not in _MOTORES_FALLIDOS:
        return "npx"
    if modo == "auto" and "remoto" not in _MOTORES_FALLIDOS:
        return "remoto"
    return None


def reiniciar_cache_motores():
    """Permite volver a intentar todos los motores (util en pruebas)."""
    _MOTORES_FALLIDOS.clear()
    _CACHE_RENDER.clear()


def _clave_cache(codigo, modo, formato):
    import hashlib

    h = hashlib.sha256((codigo or "").encode("utf-8")).hexdigest()[:16]
    return "%s|%s|%s" % (h, modo, formato)


def validar_sintaxis(codigo):
    """Comprobacion ligera del tipo de diagrama. Devuelve lista de avisos."""
    avisos = []
    lineas = [
        l.strip()
        for l in (codigo or "").split("\n")
        if l.strip() and not l.strip().startswith("%%")
    ]
    if not lineas:
        return ["Diagrama Mermaid vacio."]
    cabecera = lineas[0]
    if cabecera.startswith("---"):
        # Bloque de configuracion YAML inicial.
        for l in lineas[1:]:
            if not l.startswith("---"):
                continue
            break
        cabecera = next((l for l in lineas[1:] if not l.startswith(("---", "config", "title", "theme"))), "")
    if not any(cabecera.startswith(t) for t in TIPOS_MERMAID):
        avisos.append(
            "Tipo de diagrama Mermaid no reconocido en la primera linea: %r" % cabecera[:60]
        )
    abiertas = codigo.count("[") - codigo.count("]")
    if abiertas:
        avisos.append("Corchetes desbalanceados en el diagrama Mermaid.")
    if codigo.count("(") != codigo.count(")"):
        avisos.append("Parentesis desbalanceados en el diagrama Mermaid.")
    return avisos


def _config_mermaid(tmpdir, html_labels=False):
    """Configuracion de Mermaid con tema legible en impresion.

    ``html_labels`` es el parametro critico para que un diagrama se vea:

    * ``True``  -> Mermaid mete el texto en ``<foreignObject>`` con HTML dentro.
      Se ve en un navegador, pero **no** en muchos lectores EPUB ni en
      conversores a PDF (librsvg, WeasyPrint, wkhtmltopdf antiguos), que
      ignoran ``foreignObject``: el diagrama sale sin texto.
    * ``False`` -> Mermaid emite ``<text>``/``<tspan>`` nativos, que se ven en
      todas partes. En Mermaid 11 se pierden, en cambio, las etiquetas de las
      aristas (``-->|texto|``), por lo que ese caso se resuelve rasterizando.

    Importante: el interruptor efectivo es el ``htmlLabels`` de **nivel
    superior**. Ponerlo solo dentro de ``flowchart`` no surte efecto en
    Mermaid 11 (comprobado con la version 11.16).
    """
    cfg = {
        "theme": "neutral",
        "htmlLabels": bool(html_labels),
        "themeVariables": {
            "fontFamily": "Helvetica, Arial, sans-serif",
            "fontSize": "15px",
        },
        "flowchart": {"htmlLabels": bool(html_labels), "curve": "basis"},
        "sequence": {"useMaxWidth": True},
        "gantt": {"useMaxWidth": True},
    }
    ruta = os.path.join(tmpdir, "mermaid-config.json")
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh)
    return ruta


def tiene_etiquetas_de_arista(codigo):
    """Detecta etiquetas sobre las flechas, que exigen rasterizar a PNG.

    Formas reconocidas: ``A -->|texto| B``, ``A -- texto --> B`` y
    ``A ==>|texto| B``.
    """
    txt = codigo or ""
    if re.search(r"(?:--|==|-\.)+>?\s*\|[^|\n]+\|", txt):
        return True
    if re.search(r"(?:--|==)\s+[^->\n|]+\s+(?:--|==)+>", txt):
        return True
    return False


def svg_incompleto(ruta, codigo=""):
    """Comprueba si un SVG renderizado va a verse mal.

    Devuelve el motivo como cadena, o ``None`` si el SVG es apto.
    """
    try:
        with open(ruta, "r", encoding="utf-8", errors="replace") as fh:
            svg = fh.read()
    except OSError as exc:
        return "no se pudo leer el SVG (%s)" % exc

    if "foreignObject" in svg:
        return (
            "el SVG mete el texto en <foreignObject>, que muchos lectores EPUB y "
            "conversores a PDF no dibujan"
        )

    textos = re.findall(r"<text\b.*?</text>", svg, re.S)
    if textos:
        vacios = [t for t in textos if not re.search(r">[^<>\s][^<>]*<", t)]
        if vacios and tiene_etiquetas_de_arista(codigo):
            return (
                "las etiquetas de las flechas han quedado vacias en el SVG "
                "(limitacion conocida de Mermaid con htmlLabels desactivado)"
            )
    elif "<image" not in svg and codigo.strip():
        return "el SVG no contiene ningun elemento de texto"

    return None


def _config_puppeteer(tmpdir):
    """Configuracion de Puppeteer para contenedores y ejecucion como root.

    mermaid-cli lanza Chromium por debajo. En Docker, CI o cuando el proceso
    corre como root, Chromium aborta con
    "Running as root without --no-sandbox is not supported".
    Aqui solo se renderiza codigo Mermaid propio y local (no contenido web de
    terceros), por lo que desactivar el sandbox del navegador es la practica
    habitual en esos entornos. Se puede desactivar exportando
    ``AGNB_PUPPETEER_NO_SANDBOX=0``.
    """
    if os.environ.get("AGNB_PUPPETEER_NO_SANDBOX", "1") == "0":
        return None
    args = ["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"]
    ruta = os.path.join(tmpdir, "puppeteer-config.json")
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump({"args": args}, fh)
    return ruta


def _render_cli(codigo, destino, motor, formato="svg", timeout=180):
    tmpdir = tempfile.mkdtemp(prefix="agnb-mermaid-")
    entrada = os.path.join(tmpdir, "diagrama.mmd")
    with open(entrada, "w", encoding="utf-8") as fh:
        fh.write(codigo)

    # Para PNG conviene htmlLabels=True: el navegador rasteriza el
    # foreignObject y conserva todas las etiquetas, incluidas las de las
    # flechas. Para SVG hay que desactivarlo para obtener texto nativo.
    es_png = formato == "png"
    cfg = _config_mermaid(tmpdir, html_labels=es_png)
    pptr = _config_puppeteer(tmpdir)

    if motor == "mmdc":
        base = ["mmdc"]
    else:
        base = ["npx", "-y", "@mermaid-js/mermaid-cli"]

    cmd = base + [
        "-i", entrada,
        "-o", destino,
        "-c", cfg,
        "-b", "white" if es_png else "transparent",
        "-e", "png" if es_png else "svg",
    ]
    if es_png:
        cmd += ["-s", str(ESCALA_PNG)]
    if pptr:
        cmd += ["-p", pptr]
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError:
        return ResultadoRender(aviso="Motor %s no encontrado." % motor)
    except subprocess.TimeoutExpired:
        return ResultadoRender(aviso="Render Mermaid agotado por tiempo (%ss)." % timeout)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    if proc.returncode == 0 and os.path.isfile(destino) and os.path.getsize(destino) > 0:
        return ResultadoRender(ruta=destino, motor=motor)

    err = (proc.stderr or b"").decode("utf-8", "replace").strip()
    err = re.sub(r"\s+", " ", err)[:300]
    return ResultadoRender(aviso="Fallo el render con %s: %s" % (motor, err or "sin detalle"))


def _render_remoto(codigo, destino, formato="svg", timeout=60):
    """Render mediante servicio publico. Requiere red y envia el diagrama."""
    try:
        import zlib
        from urllib.request import Request, urlopen

        comprimido = zlib.compress(codigo.encode("utf-8"), 9)
        clave = base64.urlsafe_b64encode(comprimido).decode("ascii")
        base_url = SERVICIO_REMOTO_PNG if formato == "png" else SERVICIO_REMOTO
        req = Request(
            base_url + clave, headers={"User-Agent": "analisis-viabilidad-negocio/1.0"}
        )
        with urlopen(req, timeout=timeout) as resp:
            datos = resp.read()

        if formato == "png":
            valido = datos[:8] == b"\x89PNG\r\n\x1a\n"
        else:
            valido = bool(datos) and b"<svg" in datos[:4000]
        if not valido:
            return ResultadoRender(
                aviso="El servicio remoto no devolvio un %s valido." % formato.upper()
            )

        with open(destino, "wb") as fh:
            fh.write(datos)
        return ResultadoRender(ruta=destino, motor="remoto")
    except Exception as exc:
        return ResultadoRender(aviso="Fallo el render remoto: %s" % exc)


def _renderizar_una_vez(codigo, destino, modo, formato):
    """Un intento de render con el motor disponible, sin logica de respaldo."""
    motor = detectar_motor(modo)
    if motor is None:
        return ResultadoRender(
            aviso="No hay motor de Mermaid disponible (instala mermaid-cli con "
            "'npm i -g @mermaid-js/mermaid-cli' o usa --mermaid remoto)."
        )

    if motor in ("mmdc", "npx"):
        res = _render_cli(codigo, destino, motor, formato=formato)
        if res.ok:
            return res
        # No reintentar un motor que ya ha fallado: evita esperas multiplicadas.
        _MOTORES_FALLIDOS.add(motor)
        if modo == "auto" and "remoto" not in _MOTORES_FALLIDOS:
            alt = _render_remoto(codigo, destino, formato=formato)
            if alt.ok:
                alt.aviso = res.aviso
                return alt
            _MOTORES_FALLIDOS.add("remoto")
            return ResultadoRender(aviso="%s | %s" % (res.aviso, alt.aviso))
        return res

    res = _render_remoto(codigo, destino, formato=formato)
    if not res.ok:
        _MOTORES_FALLIDOS.add("remoto")
    return res


def renderizar(codigo, destino_sin_extension, modo="auto", formato="auto"):
    """Renderiza un diagrama Mermaid y devuelve un ``ResultadoRender``.

    ``destino_sin_extension`` es la ruta base; la extension (.svg o .png) la
    decide esta funcion segun el formato final elegido.

    Estrategia de ``formato``:

    * ``svg``  -> SVG con texto nativo. Escalable y ligero, pero Mermaid 11
      pierde las etiquetas de las flechas.
    * ``png``  -> rasterizado a %dx. Conserva todas las etiquetas y se ve igual
      en cualquier lector, a cambio de no ser escalable.
    * ``auto`` -> PNG si el diagrama lleva etiquetas en las flechas; en el resto
      SVG, y si el SVG sale incompleto se rasteriza a PNG automaticamente.

    Nunca lanza excepcion.
    """ % ESCALA_PNG
    if modo == "off":
        return ResultadoRender(aviso="Render de Mermaid desactivado por configuracion.")

    base = re.sub(r"\.(svg|png)$", "", destino_sin_extension, flags=re.I)
    carpeta = os.path.dirname(os.path.abspath(base))
    if carpeta and not os.path.isdir(carpeta):
        os.makedirs(carpeta)

    if formato not in FORMATOS_FIGURA:
        formato = "auto"

    # Reutiliza el render si este mismo diagrama ya se produjo en esta ejecucion.
    clave = _clave_cache(codigo, modo, formato)
    previo = _CACHE_RENDER.get(clave)
    if previo:
        destino_previo = base + os.path.splitext(previo["ruta"])[1]
        if os.path.isfile(previo["ruta"]):
            if os.path.abspath(previo["ruta"]) != os.path.abspath(destino_previo):
                try:
                    shutil.copyfile(previo["ruta"], destino_previo)
                except OSError:
                    destino_previo = previo["ruta"]
            return ResultadoRender(
                ruta=destino_previo,
                motor=previo["motor"],
                formato=previo["formato"],
                aviso=previo["aviso"],
            )

    # PNG directo, por peticion explicita o porque el diagrama lo necesita.
    if formato == "png" or (formato == "auto" and tiene_etiquetas_de_arista(codigo)):
        destino = base + ".png"
        res = _renderizar_una_vez(codigo, destino, modo, "png")
        if res.ok:
            res.formato = "png"
            if formato == "auto":
                res.aviso = _unir_avisos(
                    res.aviso,
                    "rasterizado a PNG porque el diagrama tiene etiquetas en las flechas",
                )
            return _guardar_cache(clave, res)
        if formato == "png":
            return res
        # Si el PNG falla en modo auto, se intenta SVG como ultimo recurso.

    destino_svg = base + ".svg"
    res = _renderizar_una_vez(codigo, destino_svg, modo, "svg")
    if not res.ok:
        return res

    limpiar_svg(res.ruta)
    problema = svg_incompleto(res.ruta, codigo)
    if problema is None:
        res.formato = "svg"
        return _guardar_cache(clave, res)

    if formato == "svg":
        res.formato = "svg"
        res.aviso = _unir_avisos(
            res.aviso, "%s; considera --figuras png" % problema
        )
        return _guardar_cache(clave, res)

    # Modo auto: el SVG no sirve, se rasteriza.
    destino_png = base + ".png"
    alt = _renderizar_una_vez(codigo, destino_png, modo, "png")
    if alt.ok:
        alt.formato = "png"
        alt.aviso = _unir_avisos(
            res.aviso, "rasterizado a PNG porque %s" % problema
        )
        try:
            os.remove(destino_svg)
        except OSError:
            pass
        return _guardar_cache(clave, alt)

    res.formato = "svg"
    res.aviso = _unir_avisos(res.aviso, problema, alt.aviso)
    return res


def _guardar_cache(clave, res):
    """Registra un render correcto para reutilizarlo en la misma ejecucion."""
    if res.ok:
        _CACHE_RENDER[clave] = {
            "ruta": res.ruta,
            "motor": res.motor,
            "formato": res.formato,
            "aviso": res.aviso,
        }
    return res


def _unir_avisos(*partes):
    vistos = []
    for p in partes:
        if p and p not in vistos:
            vistos.append(p)
    return " | ".join(vistos) if vistos else None


def limpiar_svg(ruta):
    """Ajusta el SVG para EPUB: elimina XML PI duplicado y fija dimensiones.

    Muchos lectores EPUB no aceptan ``width`` en porcentaje ni scripts.
    """
    try:
        with open(ruta, "r", encoding="utf-8", errors="replace") as fh:
            svg = fh.read()
    except OSError:
        return False

    svg = re.sub(r"<\?xml[^>]*\?>", "", svg, count=1).lstrip()
    svg = re.sub(r"<script\b.*?</script>", "", svg, flags=re.S | re.I)
    svg = re.sub(r'\swidth="100%"', "", svg, count=1)
    svg = re.sub(r'\sstyle="[^"]*max-width[^"]*"', "", svg, count=1)

    if "xmlns=" not in svg[:400]:
        svg = svg.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
    if "viewBox" not in svg[:600]:
        m = re.search(r'width="(\d+(?:\.\d+)?)".*?height="(\d+(?:\.\d+)?)"', svg[:600], re.S)
        if m:
            svg = svg.replace(
                "<svg", '<svg viewBox="0 0 %s %s"' % (m.group(1), m.group(2)), 1
            )

    cabecera = '<?xml version="1.0" encoding="UTF-8"?>\n'
    try:
        with open(ruta, "w", encoding="utf-8") as fh:
            fh.write(cabecera + svg)
        return True
    except OSError:
        return False


def extraer_titulo(codigo):
    """Obtiene el titulo declarado en el diagrama, si existe.

    Reconoce las tres formas habituales de Mermaid:
      * cabecera YAML ``---\\ntitle: X\\n---``
      * linea propia ``title: X`` o ``title X`` (gantt, journey...)
      * misma linea que el tipo, ``pie title X`` o ``xychart-beta title X``
    """
    txt = codigo or ""

    m = re.search(r"^---\s*$.*?^\s*title\s*:\s*(.+?)\s*$", txt, re.M | re.S)
    if m:
        return m.group(1).strip().strip('"').strip("'")

    m = re.search(r"^\s*title\s*:\s*(.+?)\s*$", txt, re.M)
    if m:
        return m.group(1).strip().strip('"').strip("'")

    m = re.search(r"^\s*title\s+(.+?)\s*$", txt, re.M)
    if m:
        return m.group(1).strip().strip('"').strip("'")

    # "pie title Reparto por segmento", "xychart-beta title Ventas"
    m = re.search(r"^\s*(?:%s)\b[^\n]*?\btitle\s+(.+?)\s*$" % "|".join(TIPOS_MERMAID), txt, re.M)
    if m:
        return m.group(1).strip().strip('"').strip("'")

    return None
