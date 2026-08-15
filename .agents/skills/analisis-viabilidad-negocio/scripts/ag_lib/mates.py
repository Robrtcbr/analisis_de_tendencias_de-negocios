"""Conversion de LaTeX matematico a MathML sin dependencias externas.

Estrategia en capas usada por publicar.py:

1. Si hay ``pandoc`` en el sistema se usa (mejor cobertura de LaTeX).
2. Si no, se usa este conversor propio, que cubre el repertorio habitual de
   un informe de negocio (fracciones, potencias, sumatorios, raices, griegas,
   operadores, funciones, matrices y ``cases``).
3. Cualquier macro no reconocida se emite como ``<mtext>`` con el LaTeX
   original y se registra un aviso, de modo que el EPUB siempre es valido.

MathML es el formato nativo de EPUB 3, por lo que las formulas se ven sin
JavaScript ni imagenes.
"""

from __future__ import annotations

import re

# --------------------------------------------------------------------------
# Tablas de simbolos
# --------------------------------------------------------------------------

GRIEGAS = {
    "alpha": "\u03b1", "beta": "\u03b2", "gamma": "\u03b3", "delta": "\u03b4",
    "epsilon": "\u03b5", "varepsilon": "\u03b5", "zeta": "\u03b6", "eta": "\u03b7",
    "theta": "\u03b8", "vartheta": "\u03d1", "iota": "\u03b9", "kappa": "\u03ba",
    "lambda": "\u03bb", "mu": "\u03bc", "nu": "\u03bd", "xi": "\u03be",
    "pi": "\u03c0", "varpi": "\u03d6", "rho": "\u03c1", "varrho": "\u03f1",
    "sigma": "\u03c3", "varsigma": "\u03c2", "tau": "\u03c4", "upsilon": "\u03c5",
    "phi": "\u03c6", "varphi": "\u03d5", "chi": "\u03c7", "psi": "\u03c8",
    "omega": "\u03c9",
    "Gamma": "\u0393", "Delta": "\u0394", "Theta": "\u0398", "Lambda": "\u039b",
    "Xi": "\u039e", "Pi": "\u03a0", "Sigma": "\u03a3", "Upsilon": "\u03a5",
    "Phi": "\u03a6", "Psi": "\u03a8", "Omega": "\u03a9",
}

OPERADORES = {
    "times": "\u00d7", "cdot": "\u22c5", "div": "\u00f7", "pm": "\u00b1",
    "mp": "\u2213", "ast": "\u2217", "star": "\u22c6", "circ": "\u2218",
    "bullet": "\u2219", "oplus": "\u2295", "otimes": "\u2297",
    "le": "\u2264", "leq": "\u2264", "ge": "\u2265", "geq": "\u2265",
    "ne": "\u2260", "neq": "\u2260", "equiv": "\u2261", "approx": "\u2248",
    "sim": "\u223c", "simeq": "\u2243", "propto": "\u221d", "ll": "\u226a",
    "gg": "\u226b", "subset": "\u2282", "subseteq": "\u2286",
    "supset": "\u2283", "supseteq": "\u2287", "in": "\u2208", "notin": "\u2209",
    "cup": "\u222a", "cap": "\u2229", "setminus": "\u2216",
    "to": "\u2192", "rightarrow": "\u2192", "longrightarrow": "\u27f6",
    "leftarrow": "\u2190", "leftrightarrow": "\u2194",
    "Rightarrow": "\u21d2", "Leftarrow": "\u21d0", "Leftrightarrow": "\u21d4",
    "uparrow": "\u2191", "downarrow": "\u2193",
    "infty": "\u221e", "partial": "\u2202", "nabla": "\u2207",
    "forall": "\u2200", "exists": "\u2203", "neg": "\u00ac",
    "wedge": "\u2227", "vee": "\u2228", "angle": "\u2220",
    "ldots": "\u2026", "cdots": "\u22ef", "dots": "\u2026", "vdots": "\u22ee",
    "prime": "\u2032", "degree": "\u00b0", "perp": "\u22a5", "parallel": "\u2225",
    "surd": "\u221a", "euro": "\u20ac", "pounds": "\u00a3",
}

GRANDES = {
    "sum": "\u2211", "prod": "\u220f", "coprod": "\u2210",
    "int": "\u222b", "iint": "\u222c", "iiint": "\u222d", "oint": "\u222e",
    "bigcup": "\u22c3", "bigcap": "\u22c2", "bigoplus": "\u2a01",
    "bigotimes": "\u2a02", "lim": "lim", "max": "max", "min": "min",
    "argmax": "arg max", "argmin": "arg min",
}

FUNCIONES = (
    "log", "ln", "lg", "exp", "sin", "cos", "tan", "cot", "sec", "csc",
    "arcsin", "arccos", "arctan", "sinh", "cosh", "tanh", "det", "dim",
    "gcd", "deg", "ker", "Pr", "sup", "inf",
)

ESPACIOS = {
    ",": "0.167em", ":": "0.222em", ";": "0.278em", " ": "0.25em",
    "quad": "1em", "qquad": "2em", "enspace": "0.5em", "thinspace": "0.167em",
}

ESCAPES_DIRECTOS = {
    "%": "%", "$": "$", "&": "&", "#": "#", "_": "_",
    "{": "{", "}": "}", "|": "|", "backslash": "\\",
}

ACENTOS = {
    "hat": "\u0302", "widehat": "\u0302", "bar": "\u00af", "overline": "\u00af",
    "vec": "\u2192", "tilde": "\u0303", "dot": "\u02d9", "ddot": "\u00a8",
}

ENTORNOS_MATRIZ = {
    "matrix": ("", ""),
    "pmatrix": ("(", ")"),
    "bmatrix": ("[", "]"),
    "Bmatrix": ("{", "}"),
    "vmatrix": ("|", "|"),
    "Vmatrix": ("\u2016", "\u2016"),
    "cases": ("{", ""),
    "aligned": ("", ""),
    "array": ("", ""),
}

ABIERTOS = {"(": "(", "[": "[", "\\{": "{", "\\langle": "\u27e8", "|": "|", "\\|": "\u2016"}
CERRADOS = {")": ")", "]": "]", "\\}": "}", "\\rangle": "\u27e9", "|": "|", "\\|": "\u2016"}


def _esc(txt):
    return (
        str(txt)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


# --------------------------------------------------------------------------
# Tokenizador
# --------------------------------------------------------------------------

_TOKEN_RE = re.compile(
    r"""
    (?P<cmd>\\[A-Za-z]+\*?)
  | (?P<esc>\\[^A-Za-z])
  | (?P<num>[0-9]+(?:[.,][0-9]+)?)
  | (?P<open>\{)
  | (?P<close>\})
  | (?P<sup>\^)
  | (?P<sub>_)
  | (?P<amp>&)
  | (?P<ws>\s+)
  | (?P<char>.)
    """,
    re.X | re.S,
)


def _tokenizar(tex):
    tokens = []
    for m in _TOKEN_RE.finditer(tex):
        tipo = m.lastgroup
        val = m.group()
        if tipo == "ws":
            continue
        if tipo == "cmd":
            tokens.append(("cmd", val[1:].rstrip("*")))
        elif tipo == "esc":
            tokens.append(("esc", val[1:]))
        else:
            tokens.append((tipo, val))
    return tokens


# --------------------------------------------------------------------------
# Parser
# --------------------------------------------------------------------------


class _Parser(object):
    def __init__(self, tokens):
        self.t = tokens
        self.i = 0
        self.avisos = []

    # -- utilidades -----------------------------------------------------
    def _fin(self):
        return self.i >= len(self.t)

    def _mirar(self):
        return self.t[self.i] if not self._fin() else (None, None)

    def _siguiente(self):
        tok = self.t[self.i]
        self.i += 1
        return tok

    def _grupo(self):
        """Lee un grupo {..} o un unico atomo y devuelve su MathML."""
        if self._fin():
            return "<mrow/>"
        tipo, val = self._mirar()
        if tipo == "open":
            self._siguiente()
            nodos = self._hasta_cierre()
            return self._envolver(nodos)
        nodo = self._atomo()
        return nodo if nodo else "<mrow/>"

    def _hasta_cierre(self):
        nodos = []
        while not self._fin():
            tipo, _val = self._mirar()
            if tipo == "close":
                self._siguiente()
                break
            nodo = self._atomo_con_scripts()
            if nodo:
                nodos.append(nodo)
        return nodos

    @staticmethod
    def _envolver(nodos):
        if not nodos:
            return "<mrow/>"
        if len(nodos) == 1:
            return nodos[0]
        return "<mrow>" + "".join(nodos) + "</mrow>"

    # -- entrada principal ---------------------------------------------
    def parse(self):
        nodos = []
        while not self._fin():
            tipo, _val = self._mirar()
            if tipo == "close":
                self._siguiente()  # cierre huerfano: ignorar
                continue
            nodo = self._atomo_con_scripts()
            if nodo:
                nodos.append(nodo)
        return "".join(nodos)

    def _atomo_con_scripts(self):
        base = self._atomo()
        if base is None:
            return None
        return self._aplicar_scripts(base)

    def _aplicar_scripts(self, base, es_grande=False):
        sub = None
        sup = None
        while not self._fin():
            tipo, _val = self._mirar()
            if tipo == "sub" and sub is None:
                self._siguiente()
                sub = self._grupo()
            elif tipo == "sup" and sup is None:
                self._siguiente()
                sup = self._grupo()
            else:
                break
        if sub is None and sup is None:
            return base
        if es_grande:
            if sub is not None and sup is not None:
                return "<munderover>%s%s%s</munderover>" % (base, sub, sup)
            if sub is not None:
                return "<munder>%s%s</munder>" % (base, sub)
            return "<mover>%s%s</mover>" % (base, sup)
        if sub is not None and sup is not None:
            return "<msubsup>%s%s%s</msubsup>" % (base, sub, sup)
        if sub is not None:
            return "<msub>%s%s</msub>" % (base, sub)
        return "<msup>%s%s</msup>" % (base, sup)

    # -- atomos ---------------------------------------------------------
    def _atomo(self):
        if self._fin():
            return None
        tipo, val = self._siguiente()

        if tipo == "num":
            return "<mn>%s</mn>" % _esc(val)

        if tipo == "open":
            nodos = self._hasta_cierre()
            return self._envolver(nodos)

        if tipo == "amp":
            return None  # gestionado por entornos

        if tipo == "esc":
            if val in ESCAPES_DIRECTOS:
                simbolo = ESCAPES_DIRECTOS[val]
                if simbolo in "{}|\\":
                    return '<mo stretchy="false">%s</mo>' % _esc(simbolo)
                return "<mtext>%s</mtext>" % _esc(simbolo)
            if val in ESPACIOS:
                return '<mspace width="%s"/>' % ESPACIOS[val]
            if val == "\\":
                return None  # salto de linea de entorno
            self.avisos.append("Escape LaTeX no soportado: \\%s" % val)
            return "<mtext>%s</mtext>" % _esc(val)

        if tipo == "char":
            return self._char(val)

        if tipo == "cmd":
            return self._comando(val)

        if tipo in ("sup", "sub"):
            # Script sin base: base vacia.
            self.i -= 1
            return "<mrow/>"

        return None

    def _char(self, ch):
        if ch in "+-*/=<>!":
            simbolo = {"-": "\u2212", "*": "\u2217", "!": "!"}.get(ch, ch)
            return "<mo>%s</mo>" % _esc(simbolo)
        if ch in ABIERTOS and ch != "|":
            return "<mo>%s</mo>" % _esc(ABIERTOS[ch])
        if ch in CERRADOS and ch != "|":
            return "<mo>%s</mo>" % _esc(CERRADOS[ch])
        if ch == "|":
            return '<mo stretchy="false">|</mo>'
        if ch in ",;:.":
            return "<mo>%s</mo>" % _esc(ch)
        if ch in "%€$£":
            return "<mtext>%s</mtext>" % _esc(ch)
        if ch.isalpha():
            return "<mi>%s</mi>" % _esc(ch)
        if ch == "'":
            return "<mo>\u2032</mo>"
        return "<mo>%s</mo>" % _esc(ch)

    def _comando(self, nombre):
        # --- fracciones ---
        if nombre in ("frac", "dfrac", "tfrac", "cfrac"):
            num = self._grupo()
            den = self._grupo()
            return "<mfrac>%s%s</mfrac>" % (num, den)

        if nombre == "binom":
            a = self._grupo()
            b = self._grupo()
            return (
                "<mrow><mo>(</mo><mfrac linethickness=\"0\">%s%s</mfrac><mo>)</mo></mrow>"
                % (a, b)
            )

        # --- raices ---
        if nombre == "sqrt":
            if not self._fin() and self._mirar()[1] == "[":
                self._siguiente()
                indice = []
                while not self._fin() and self._mirar()[1] != "]":
                    nodo = self._atomo_con_scripts()
                    if nodo:
                        indice.append(nodo)
                if not self._fin():
                    self._siguiente()
                radicando = self._grupo()
                return "<mroot>%s%s</mroot>" % (radicando, self._envolver(indice))
            return "<msqrt>%s</msqrt>" % self._grupo()

        # --- texto y estilos ---
        if nombre in ("text", "textrm", "textnormal", "mbox"):
            return "<mtext>%s</mtext>" % _esc(self._texto_literal())
        if nombre in ("mathrm", "operatorname"):
            return '<mi mathvariant="normal">%s</mi>' % _esc(self._texto_literal())
        if nombre in ("mathbf", "textbf", "bm", "boldsymbol"):
            return '<mi mathvariant="bold">%s</mi>' % _esc(self._texto_literal())
        if nombre in ("mathit", "textit", "emph"):
            return '<mi mathvariant="italic">%s</mi>' % _esc(self._texto_literal())
        if nombre in ("mathsf", "textsf"):
            return '<mi mathvariant="sans-serif">%s</mi>' % _esc(self._texto_literal())
        if nombre in ("mathtt", "texttt"):
            return '<mi mathvariant="monospace">%s</mi>' % _esc(self._texto_literal())
        if nombre in ("mathcal", "mathscr"):
            return '<mi mathvariant="script">%s</mi>' % _esc(self._texto_literal())
        if nombre in ("mathbb",):
            return '<mi mathvariant="double-struck">%s</mi>' % _esc(self._texto_literal())

        # --- acentos ---
        if nombre in ACENTOS:
            base = self._grupo()
            return "<mover accent=\"true\">%s<mo>%s</mo></mover>" % (
                base,
                _esc(ACENTOS[nombre]),
            )
        if nombre == "underline":
            return "<munder accent=\"true\">%s<mo>\u005f</mo></munder>" % self._grupo()

        # --- delimitadores ---
        if nombre in ("left", "right", "bigl", "bigr", "Bigl", "Bigr", "biggl", "biggr"):
            if not self._fin():
                _t, d = self._siguiente()
                if d == ".":
                    return None
                simbolo = ABIERTOS.get(d) or CERRADOS.get(d) or d
                if _t == "cmd":
                    simbolo = ABIERTOS.get("\\" + d) or CERRADOS.get("\\" + d) or simbolo
                elif _t == "esc":
                    simbolo = ABIERTOS.get("\\" + d) or CERRADOS.get("\\" + d) or d
                return "<mo>%s</mo>" % _esc(simbolo)
            return None

        # --- entornos ---
        if nombre == "begin":
            return self._entorno()
        if nombre == "end":
            self._texto_literal()
            return None

        # --- grandes operadores ---
        if nombre in GRANDES:
            simbolo = GRANDES[nombre]
            if simbolo.isalpha() or " " in simbolo:
                base = '<mo movablelimits="true">%s</mo>' % _esc(simbolo)
            else:
                base = '<mo largeop="true" movablelimits="true">%s</mo>' % _esc(simbolo)
            return self._aplicar_scripts(base, es_grande=True)

        if nombre == "limits" or nombre == "nolimits" or nombre == "displaystyle":
            return None

        # --- funciones ---
        if nombre in FUNCIONES:
            return '<mi mathvariant="normal">%s</mi>' % _esc(nombre)

        # --- simbolos ---
        if nombre in GRIEGAS:
            return "<mi>%s</mi>" % _esc(GRIEGAS[nombre])
        if nombre in OPERADORES:
            return "<mo>%s</mo>" % _esc(OPERADORES[nombre])
        if nombre in ESPACIOS:
            return '<mspace width="%s"/>' % ESPACIOS[nombre]
        if nombre in ("cent", "percent"):
            return "<mtext>%</mtext>"
        if nombre in ("lbrace",):
            return '<mo stretchy="false">{</mo>'
        if nombre in ("rbrace",):
            return '<mo stretchy="false">}</mo>'

        self.avisos.append("Macro LaTeX no soportada: \\%s" % nombre)
        return "<mtext>\\%s</mtext>" % _esc(nombre)

    def _texto_literal(self):
        """Extrae el contenido textual de un grupo {..} sin interpretarlo."""
        if self._fin():
            return ""
        tipo, _val = self._mirar()
        if tipo != "open":
            _t, v = self._siguiente()
            return v
        self._siguiente()
        piezas = []
        nivel = 1
        while not self._fin():
            tipo, val = self._siguiente()
            if tipo == "open":
                nivel += 1
                piezas.append("{")
                continue
            if tipo == "close":
                nivel -= 1
                if nivel == 0:
                    break
                piezas.append("}")
                continue
            if tipo == "cmd":
                if val in ESPACIOS:
                    piezas.append(" ")
                else:
                    piezas.append("\\" + val)
            elif tipo == "esc":
                piezas.append(ESCAPES_DIRECTOS.get(val, val))
            elif tipo == "sup":
                piezas.append("^")
            elif tipo == "sub":
                piezas.append("_")
            elif tipo == "amp":
                piezas.append("&")
            else:
                piezas.append(val)
        return "".join(piezas)

    def _entorno(self):
        nombre = self._texto_literal().strip()
        if nombre == "array":
            # Descarta la especificacion de columnas {ll}
            if not self._fin() and self._mirar()[0] == "open":
                self._texto_literal()
        izq, der = ENTORNOS_MATRIZ.get(nombre, ("", ""))
        filas = [[]]
        celda = []
        profundidad = 0
        while not self._fin():
            tipo, val = self._mirar()
            if tipo == "cmd" and val == "end":
                self._siguiente()
                self._texto_literal()
                break
            if tipo == "amp" and profundidad == 0:
                self._siguiente()
                filas[-1].append(self._envolver(celda))
                celda = []
                continue
            if tipo == "esc" and val == "\\" and profundidad == 0:
                self._siguiente()
                filas[-1].append(self._envolver(celda))
                celda = []
                filas.append([])
                continue
            if tipo == "open":
                profundidad += 1
            elif tipo == "close":
                profundidad = max(0, profundidad - 1)
            nodo = self._atomo_con_scripts()
            if nodo:
                celda.append(nodo)
        if celda:
            filas[-1].append(self._envolver(celda))
        filas = [f for f in filas if f]

        xml = ['<mtable columnalign="left">']
        for fila in filas:
            xml.append("<mtr>")
            for cel in fila:
                xml.append("<mtd>%s</mtd>" % cel)
            xml.append("</mtr>")
        xml.append("</mtable>")
        tabla = "".join(xml)

        partes = []
        if izq:
            partes.append('<mo stretchy="true">%s</mo>' % _esc(izq))
        partes.append(tabla)
        if der:
            partes.append('<mo stretchy="true">%s</mo>' % _esc(der))
        return "<mrow>%s</mrow>" % "".join(partes)


# --------------------------------------------------------------------------
# API publica
# --------------------------------------------------------------------------


def latex_a_mathml(tex, display=False, alttext=True):
    """Convierte una expresion LaTeX en un elemento ``<math>`` MathML.

    Devuelve la tupla ``(mathml, avisos)``.
    """
    original = tex
    tex = (tex or "").strip()
    if not tex:
        return "", []

    # Normaliza construcciones que el parser trata aparte.
    tex = tex.replace("\\ ", "\\thinspace ")

    parser = _Parser(_tokenizar(tex))
    try:
        cuerpo = parser.parse()
    except Exception as exc:  # pragma: no cover - salvaguarda
        return (
            '<math xmlns="http://www.w3.org/1998/Math/MathML"><mtext>%s</mtext></math>'
            % _esc(original),
            ["Fallo al convertir la formula: %s" % exc],
        )

    if not cuerpo:
        cuerpo = "<mrow/>"

    atributos = ['xmlns="http://www.w3.org/1998/Math/MathML"']
    if display:
        atributos.append('display="block"')
    if alttext:
        atributos.append('alttext="%s"' % _esc(original.strip()).replace('"', "&quot;"))

    return "<math %s>%s</math>" % (" ".join(atributos), cuerpo), parser.avisos


def _grupo_balanceado(s, i):
    """Devuelve (contenido, indice_siguiente) del grupo {..} que empieza en i.

    Si en ``i`` no hay ``{``, toma un unico caracter como grupo implicito.
    """
    while i < len(s) and s[i] in " \t":
        i += 1
    if i >= len(s):
        return "", i
    if s[i] != "{":
        return s[i], i + 1
    nivel = 0
    for j in range(i, len(s)):
        if s[j] == "{":
            nivel += 1
        elif s[j] == "}":
            nivel -= 1
            if nivel == 0:
                return s[i + 1 : j], j + 1
    return s[i + 1 :], len(s)


def _expandir_macros_texto(txt):
    """Sustituye \\frac, \\sqrt y estilos respetando llaves anidadas."""
    estilos = (
        "mathrm", "mathbf", "mathit", "mathsf", "mathtt", "mathbb", "mathcal",
        "text", "textbf", "textit", "textrm", "operatorname", "mbox",
    )
    for _ in range(6):  # varias pasadas para anidamientos
        cambiado = False
        for macro in ("dfrac", "tfrac", "cfrac", "frac"):
            pos = txt.find("\\" + macro)
            while pos != -1:
                num, sig = _grupo_balanceado(txt, pos + len(macro) + 1)
                den, fin = _grupo_balanceado(txt, sig)
                txt = txt[:pos] + "(%s)/(%s)" % (num, den) + txt[fin:]
                cambiado = True
                pos = txt.find("\\" + macro)
        pos = txt.find("\\sqrt")
        while pos != -1:
            resto = txt[pos + 5 :]
            indice = ""
            desplaz = pos + 5
            if resto.startswith("["):
                cierre = resto.find("]")
                if cierre != -1:
                    indice = resto[1:cierre]
                    desplaz = pos + 5 + cierre + 1
            cuerpo, fin = _grupo_balanceado(txt, desplaz)
            txt = txt[:pos] + "raiz%s(%s)" % (indice, cuerpo) + txt[fin:]
            cambiado = True
            pos = txt.find("\\sqrt")
        for estilo in estilos:
            marca = "\\" + estilo
            pos = txt.find(marca)
            while pos != -1:
                if pos + len(marca) < len(txt) and txt[pos + len(marca)].isalpha():
                    break  # es otra macro con prefijo comun
                cuerpo, fin = _grupo_balanceado(txt, pos + len(marca))
                txt = txt[:pos] + cuerpo + txt[fin:]
                cambiado = True
                pos = txt.find(marca)
        if not cambiado:
            break
    return txt


def latex_a_texto(tex):
    """Version degradada legible para lectores sin soporte de MathML."""
    txt = _expandir_macros_texto(tex or "")
    txt = re.sub(r"\\(?:left|right|bigl|bigr|Bigl|Bigr)(?![A-Za-z])", "", txt)
    txt = re.sub(r"\\begin\{[^}]*\}|\\end\{[^}]*\}", " ", txt)

    # Reemplaza macros mas largas primero y solo en frontera de palabra para
    # que \left no se confunda con \le, ni \infty con \in.
    tabla = dict(GRIEGAS)
    tabla.update(OPERADORES)
    tabla.update(GRANDES)
    tabla["times"] = "x"
    tabla["cdot"] = "*"
    for nombre in sorted(tabla, key=len, reverse=True):
        txt = re.sub(r"\\" + re.escape(nombre) + r"(?![A-Za-z])", tabla[nombre], txt)

    for nombre in FUNCIONES:
        txt = re.sub(r"\\" + nombre + r"(?![A-Za-z])", nombre, txt)

    txt = re.sub(r"\\[,;:!]|\\quad|\\qquad|\\thinspace", " ", txt)
    txt = re.sub(r"\\([%$&#_{}])", r"\1", txt)
    txt = re.sub(r"\\\\", " ; ", txt)
    txt = re.sub(r"\\[A-Za-z]+", " ", txt)
    txt = txt.replace("{", "").replace("}", "").replace("&", " ")
    return re.sub(r"\s+", " ", txt).strip()
