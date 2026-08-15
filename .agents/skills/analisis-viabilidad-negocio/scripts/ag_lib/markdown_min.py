"""Conversor Markdown -> XHTML valido para EPUB 3, sin dependencias externas.

Cubre el subconjunto que usa el informe: encabezados, parrafos, listas
anidadas y de tareas, tablas con alineacion, citas, codigo en bloque y en
linea, reglas horizontales, enfasis, enlaces, imagenes y notas al pie
simples. Las matematicas y los diagramas Mermaid se extraen antes de la
conversion mediante marcadores para no interferir con la sintaxis.
"""

from __future__ import annotations

import re

MARCADOR = "\u0001AGNB%s\u0002"
_MARCADOR_RE = re.compile("\u0001AGNB(\\d+)\u0002")


def escapar(txt):
    return (
        str(txt)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


# --------------------------------------------------------------------------
# Extraccion previa de bloques especiales
# --------------------------------------------------------------------------


class Extractor(object):
    """Sustituye fragmentos por marcadores y permite reinsertarlos luego.

    ``publicar.py`` hereda de esta clase para renderizar los bloques
    ``mermaid`` como imagen y los bloques ``math``/``latex`` como MathML.
    """

    def __init__(self):
        self.piezas = []

    def reservar(self, html):
        self.piezas.append(html)
        return MARCADOR % (len(self.piezas) - 1)

    def reservar_bloque(self, bloque):
        """Gancho para bloques cercados especiales (mermaid, math, latex).

        La implementacion por defecto los deja como codigo preformateado.
        """
        clase = ' class="lenguaje-%s"' % escapar(bloque["lang"]) if bloque["lang"] else ""
        return self.reservar(
            "<pre%s><code>%s</code></pre>" % (clase, escapar(bloque["contenido"]))
        )

    def restaurar(self, texto):
        def _sub(m):
            idx = int(m.group(1))
            if 0 <= idx < len(self.piezas):
                return self.piezas[idx]
            return ""

        return _MARCADOR_RE.sub(_sub, texto)


def extraer_bloques_cercados(md):
    """Devuelve (md_sin_bloques, bloques).

    Cada bloque es un dict con lenguaje, contenido y marcador.
    """
    bloques = []
    salida = []
    lineas = (md or "").split("\n")
    i = 0
    while i < len(lineas):
        linea = lineas[i]
        m = re.match(r"^(\s*)(`{3,}|~{3,})\s*([A-Za-z0-9_+-]*)\s*$", linea)
        if m:
            sangria, cerca, lang = m.group(1), m.group(2), (m.group(3) or "").lower()
            cuerpo = []
            i += 1
            while i < len(lineas):
                fin = re.match(r"^\s*(`{3,}|~{3,})\s*$", lineas[i])
                if fin and fin.group(1)[0] == cerca[0] and len(fin.group(1)) >= len(cerca):
                    i += 1
                    break
                cuerpo.append(lineas[i])
                i += 1
            token = "\u0001BLOQUE%d\u0002" % len(bloques)
            bloques.append({"lang": lang, "contenido": "\n".join(cuerpo), "token": token})
            salida.append(sangria + token)
            continue
        salida.append(linea)
        i += 1
    return "\n".join(salida), bloques


# --------------------------------------------------------------------------
# Inline
# --------------------------------------------------------------------------


def _inline(texto, extractor=None):
    if texto is None:
        return ""

    guardados = []

    def _guardar(html):
        guardados.append(html)
        return "\u0003%d\u0004" % (len(guardados) - 1)

    # Codigo en linea (prioridad maxima).
    def _codigo(m):
        return _guardar("<code>%s</code>" % escapar(m.group(2)))

    texto = re.sub(r"(`+)(.+?)\1", _codigo, texto, flags=re.S)

    # Imagenes y enlaces antes del escapado general.
    def _imagen(m):
        alt, url = m.group(1), m.group(2).strip()
        titulo = ""
        mt = re.match(r'^(\S+)\s+"(.*)"$', url)
        if mt:
            url, titulo = mt.group(1), mt.group(2)
        extra = ' title="%s"' % escapar(titulo) if titulo else ""
        return _guardar(
            '<img src="%s" alt="%s"%s/>' % (escapar(url), escapar(alt), extra)
        )

    texto = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", _imagen, texto)

    def _enlace(m):
        etiqueta, url = m.group(1), m.group(2).strip()
        titulo = ""
        mt = re.match(r'^(\S+)\s+"(.*)"$', url)
        if mt:
            url, titulo = mt.group(1), mt.group(2)
        extra = ' title="%s"' % escapar(titulo) if titulo else ""
        return _guardar(
            '<a href="%s"%s>%s</a>' % (escapar(url), extra, _inline(etiqueta, extractor))
        )

    texto = re.sub(r"\[([^\]]*)\]\(([^)]+)\)", _enlace, texto)

    # URLs desnudas entre <>.
    texto = re.sub(
        r"<((?:https?|mailto):[^>\s]+)>",
        lambda m: _guardar('<a href="%s">%s</a>' % (escapar(m.group(1)), escapar(m.group(1)))),
        texto,
    )

    texto = escapar(texto)

    # Enfasis. Negrita antes que cursiva.
    texto = re.sub(r"\*\*\*(.+?)\*\*\*", r"<strong><em>\1</em></strong>", texto, flags=re.S)
    texto = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", texto, flags=re.S)
    texto = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", texto, flags=re.S)
    texto = re.sub(r"(?<![\w_])__(.+?)__(?![\w_])", r"<strong>\1</strong>", texto, flags=re.S)
    texto = re.sub(r"(?<![\w_])_(?!\s)(.+?)(?<!\s)_(?![\w_])", r"<em>\1</em>", texto, flags=re.S)
    texto = re.sub(r"~~(.+?)~~", r"<del>\1</del>", texto, flags=re.S)

    # Saltos de linea forzados.
    texto = re.sub(r"  +\n", "<br/>\n", texto)

    def _restaurar(m):
        return guardados[int(m.group(1))]

    return re.sub("\u0003(\\d+)\u0004", _restaurar, texto)


# --------------------------------------------------------------------------
# Bloques
# --------------------------------------------------------------------------


def _alineaciones(sep):
    aligns = []
    for celda in sep.strip().strip("|").split("|"):
        c = celda.strip()
        if c.startswith(":") and c.endswith(":"):
            aligns.append("center")
        elif c.endswith(":"):
            aligns.append("right")
        elif c.startswith(":"):
            aligns.append("left")
        else:
            aligns.append(None)
    return aligns


def _celdas(linea):
    linea = linea.strip()
    if linea.startswith("|"):
        linea = linea[1:]
    if linea.endswith("|") and not linea.endswith("\\|"):
        linea = linea[:-1]
    partes = re.split(r"(?<!\\)\|", linea)
    return [p.replace("\\|", "|").strip() for p in partes]


def _es_separador_tabla(linea):
    return bool(re.match(r"^\s*\|?[\s:|-]*-[\s:|-]*\|?\s*$", linea)) and "-" in linea


def convertir(md, extractor=None, nivel_base=1):
    """Convierte Markdown en XHTML. Devuelve la cadena XHTML."""
    md, bloques = extraer_bloques_cercados(md)
    lineas = md.split("\n")
    salida = []
    i = 0
    n = len(lineas)

    pila_listas = []  # [(tipo, sangria)]

    def cerrar_listas(hasta=0):
        while len(pila_listas) > hasta:
            tipo, _sang = pila_listas.pop()
            salida.append("</%s>" % tipo)

    while i < n:
        linea = lineas[i]
        desnuda = linea.strip()

        # Linea vacia
        if not desnuda:
            cerrar_listas()
            i += 1
            continue

        # Bloque cercado reservado
        mb = re.match(r"^\s*\u0001BLOQUE(\d+)\u0002\s*$", linea)
        if mb:
            cerrar_listas()
            blq = bloques[int(mb.group(1))]
            if extractor is not None and blq["lang"] in ("mermaid", "math", "latex"):
                salida.append(extractor.reservar_bloque(blq))
            else:
                clase = ' class="lenguaje-%s"' % escapar(blq["lang"]) if blq["lang"] else ""
                salida.append(
                    '<pre%s><code>%s</code></pre>' % (clase, escapar(blq["contenido"]))
                )
            i += 1
            continue

        # Regla horizontal
        if re.match(r"^\s*([-*_])\s*(\1\s*){2,}$", linea):
            cerrar_listas()
            salida.append("<hr/>")
            i += 1
            continue

        # Encabezado ATX
        mh = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", linea)
        if mh:
            cerrar_listas()
            nivel = min(6, len(mh.group(1)) + (nivel_base - 1))
            texto = _inline(mh.group(2), extractor)
            ident = _slug_ancla(mh.group(2))
            salida.append('<h%d id="%s">%s</h%d>' % (nivel, ident, texto, nivel))
            i += 1
            continue

        # Cita
        if desnuda.startswith(">"):
            cerrar_listas()
            cuerpo = []
            while i < n and lineas[i].strip().startswith(">"):
                cuerpo.append(re.sub(r"^\s*>\s?", "", lineas[i]))
                i += 1
            interno = convertir("\n".join(cuerpo), extractor, nivel_base)
            salida.append("<blockquote>%s</blockquote>" % interno)
            continue

        # Tabla
        if "|" in desnuda and i + 1 < n and _es_separador_tabla(lineas[i + 1]):
            cerrar_listas()
            encabezados = _celdas(lineas[i])
            aligns = _alineaciones(lineas[i + 1])
            i += 2
            filas = []
            while i < n and "|" in lineas[i] and lineas[i].strip():
                filas.append(_celdas(lineas[i]))
                i += 1
            salida.append(_tabla_html(encabezados, aligns, filas, extractor))
            continue

        # Listas
        ml = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", linea)
        if ml:
            sangria = len(ml.group(1).expandtabs(4))
            marca = ml.group(2)
            tipo = "ol" if re.match(r"^\d", marca) else "ul"

            while pila_listas and sangria < pila_listas[-1][1]:
                cerrar_listas(len(pila_listas) - 1)
            if not pila_listas or sangria > pila_listas[-1][1]:
                pila_listas.append((tipo, sangria))
                salida.append("<%s>" % tipo)
            elif pila_listas[-1][0] != tipo:
                cerrar_listas(len(pila_listas) - 1)
                pila_listas.append((tipo, sangria))
                salida.append("<%s>" % tipo)

            contenido = ml.group(3)
            # Continuaciones de la misma entrada.
            i += 1
            extra = []
            while i < n:
                sig = lineas[i]
                if not sig.strip():
                    break
                if re.match(r"^(\s*)([-*+]|\d+[.)])\s+", sig):
                    break
                if re.match(r"^\s*#{1,6}\s", sig) or _es_separador_tabla(sig):
                    break
                if len(sig) - len(sig.lstrip()) <= sangria and not sig.startswith(" "):
                    break
                extra.append(sig.strip())
                i += 1
            if extra:
                contenido = contenido + " " + " ".join(extra)

            tarea = re.match(r"^\[([ xX])\]\s*(.*)$", contenido)
            if tarea:
                marcado = ' checked="checked"' if tarea.group(1).lower() == "x" else ""
                salida.append(
                    '<li class="tarea"><input type="checkbox"'
                    ' disabled="disabled"%s/> %s</li>'
                    % (marcado, _inline(tarea.group(2), extractor))
                )
            else:
                salida.append("<li>%s</li>" % _inline(contenido, extractor))
            continue

        # Parrafo
        cerrar_listas()
        cuerpo = [desnuda]
        i += 1
        while i < n:
            sig = lineas[i]
            if not sig.strip():
                break
            if re.match(r"^\s*(#{1,6}\s|>|\u0001BLOQUE\d+\u0002)", sig):
                break
            if re.match(r"^(\s*)([-*+]|\d+[.)])\s+", sig):
                break
            if re.match(r"^\s*([-*_])\s*(\1\s*){2,}$", sig):
                break
            if "|" in sig and i + 1 < n and _es_separador_tabla(lineas[i + 1]):
                break
            cuerpo.append(sig.strip())
            i += 1
        texto = _inline("\n".join(cuerpo), extractor)
        salida.append("<p>%s</p>" % texto)

    cerrar_listas()
    return "\n".join(salida)


def _tabla_html(encabezados, aligns, filas, extractor):
    ancho = max([len(encabezados)] + [len(f) for f in filas] or [0])

    def _estilo(idx):
        if idx < len(aligns) and aligns[idx]:
            return ' style="text-align:%s"' % aligns[idx]
        return ""

    out = ['<div class="tabla-envoltura"><table>']
    out.append("<thead><tr>")
    for idx in range(ancho):
        celda = encabezados[idx] if idx < len(encabezados) else ""
        out.append('<th scope="col"%s>%s</th>' % (_estilo(idx), _inline(celda, extractor)))
    out.append("</tr></thead>")
    out.append("<tbody>")
    for fila in filas:
        out.append("<tr>")
        for idx in range(ancho):
            celda = fila[idx] if idx < len(fila) else ""
            out.append("<td%s>%s</td>" % (_estilo(idx), _inline(celda, extractor)))
        out.append("</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


_ACENTOS_ANCLA = {
    "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ü": "u", "ñ": "n",
    "Á": "a", "É": "e", "Í": "i", "Ó": "o", "Ú": "u", "Ü": "u", "Ñ": "n",
    "ç": "c", "à": "a", "è": "e",
}


def _slug_ancla(texto):
    t = _inline_plano(texto).lower()
    for k, v in _ACENTOS_ANCLA.items():
        t = t.replace(k, v)
    t = re.sub(r"[^a-z0-9\s-]", "", t)
    t = re.sub(r"\s+", "-", t.strip())
    t = re.sub(r"-{2,}", "-", t)
    return "sec-" + (t or "seccion")


def _inline_plano(texto):
    t = re.sub(r"`([^`]*)`", r"\1", texto or "")
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"[*_~]", "", t)
    return t.strip()


def texto_plano(md):
    """Texto sin marcas, util para titulos y metadatos."""
    return _inline_plano(md)


# --------------------------------------------------------------------------
# Division en capitulos
# --------------------------------------------------------------------------


def dividir_por_encabezados(md, nivel=2):
    """Divide el Markdown en capitulos por encabezados de un nivel dado.

    Devuelve una lista de dicts {titulo, nivel, contenido}. El contenido
    incluye el propio encabezado. El texto anterior al primer encabezado se
    devuelve como capitulo inicial sin titulo.
    """
    md_sin, bloques = extraer_bloques_cercados(md)
    lineas = md_sin.split("\n")
    capitulos = []
    actual = {"titulo": None, "nivel": 0, "lineas": []}

    for linea in lineas:
        mh = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", linea)
        if mh and len(mh.group(1)) <= nivel:
            if actual["lineas"] and any(l.strip() for l in actual["lineas"]):
                capitulos.append(actual)
            actual = {
                "titulo": _inline_plano(mh.group(2)),
                "nivel": len(mh.group(1)),
                "lineas": [linea],
            }
        else:
            actual["lineas"].append(linea)
    if actual["lineas"] and any(l.strip() for l in actual["lineas"]):
        capitulos.append(actual)

    # Reinserta los bloques cercados en cada capitulo.
    resultado = []
    for cap in capitulos:
        texto = "\n".join(cap["lineas"])
        for blq in bloques:
            if blq["token"] in texto:
                cerca = "```"
                reemplazo = "%s%s\n%s\n%s" % (
                    cerca,
                    blq["lang"],
                    blq["contenido"],
                    cerca,
                )
                texto = texto.replace(blq["token"], reemplazo)
        resultado.append(
            {"titulo": cap["titulo"], "nivel": cap["nivel"], "contenido": texto}
        )
    return resultado
