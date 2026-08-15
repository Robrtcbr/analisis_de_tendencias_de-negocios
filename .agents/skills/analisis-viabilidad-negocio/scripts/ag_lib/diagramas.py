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

# Cache de motores ya descartados en esta ejecucion. Sin esto, un informe con
# ocho diagramas reintentaria ocho veces una instalacion de npx que falla,
# multiplicando el tiempo de espera.
_MOTORES_FALLIDOS = set()


class ResultadoRender(object):
    def __init__(self, ruta=None, motor=None, aviso=None):
        self.ruta = ruta
        self.motor = motor
        self.aviso = aviso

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


def _config_mermaid(tmpdir):
    """Fichero de configuracion con fuentes y tema legible en impresion."""
    cfg = {
        "theme": "neutral",
        "themeVariables": {
            "fontFamily": "Helvetica, Arial, sans-serif",
            "fontSize": "15px",
        },
        "flowchart": {"htmlLabels": True, "curve": "basis"},
        "sequence": {"useMaxWidth": True},
        "gantt": {"useMaxWidth": True},
    }
    ruta = os.path.join(tmpdir, "mermaid-config.json")
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh)
    return ruta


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


def _render_cli(codigo, destino, motor, timeout=180):
    tmpdir = tempfile.mkdtemp(prefix="agnb-mermaid-")
    entrada = os.path.join(tmpdir, "diagrama.mmd")
    with open(entrada, "w", encoding="utf-8") as fh:
        fh.write(codigo)
    cfg = _config_mermaid(tmpdir)
    pptr = _config_puppeteer(tmpdir)

    if motor == "mmdc":
        base = ["mmdc"]
    else:
        base = ["npx", "-y", "@mermaid-js/mermaid-cli"]

    cmd = base + [
        "-i", entrada,
        "-o", destino,
        "-c", cfg,
        "-b", "transparent",
        "-e", "svg",
    ]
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


def _render_remoto(codigo, destino, timeout=45):
    """Render mediante servicio publico. Requiere red y envia el diagrama."""
    try:
        import zlib
        from urllib.request import Request, urlopen

        comprimido = zlib.compress(codigo.encode("utf-8"), 9)
        clave = base64.urlsafe_b64encode(comprimido).decode("ascii")
        url = SERVICIO_REMOTO + clave
        req = Request(url, headers={"User-Agent": "analisis-viabilidad-negocio/1.0"})
        with urlopen(req, timeout=timeout) as resp:
            datos = resp.read()
        if not datos or b"<svg" not in datos[:4000]:
            return ResultadoRender(aviso="El servicio remoto no devolvio un SVG valido.")
        with open(destino, "wb") as fh:
            fh.write(datos)
        return ResultadoRender(ruta=destino, motor="remoto")
    except Exception as exc:
        return ResultadoRender(aviso="Fallo el render remoto: %s" % exc)


def renderizar(codigo, destino, modo="auto"):
    """Renderiza ``codigo`` Mermaid en ``destino`` (.svg).

    Devuelve un ``ResultadoRender``. Nunca lanza excepcion.
    """
    if modo == "off":
        return ResultadoRender(aviso="Render de Mermaid desactivado por configuracion.")

    carpeta = os.path.dirname(os.path.abspath(destino))
    if carpeta and not os.path.isdir(carpeta):
        os.makedirs(carpeta)

    motor = detectar_motor(modo)
    if motor is None:
        return ResultadoRender(
            aviso="No hay motor de Mermaid disponible (instala mermaid-cli con "
            "'npm i -g @mermaid-js/mermaid-cli' o usa --mermaid remoto)."
        )

    if motor in ("mmdc", "npx"):
        res = _render_cli(codigo, destino, motor)
        if res.ok:
            return res
        # No reintentar un motor que ya ha fallado: evita esperas multiplicadas.
        _MOTORES_FALLIDOS.add(motor)
        if modo == "auto" and "remoto" not in _MOTORES_FALLIDOS:
            alt = _render_remoto(codigo, destino)
            if alt.ok:
                alt.aviso = res.aviso
                return alt
            _MOTORES_FALLIDOS.add("remoto")
            return ResultadoRender(aviso="%s | %s" % (res.aviso, alt.aviso))
        return res

    res = _render_remoto(codigo, destino)
    if not res.ok:
        _MOTORES_FALLIDOS.add("remoto")
    return res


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
