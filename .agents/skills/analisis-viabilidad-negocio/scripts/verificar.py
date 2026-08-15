#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Puerta de calidad del informe antes de publicarlo.

Comprueba de forma determinista lo que un agente tiende a dejar a medias:
codificacion, extension real frente a la pedida, secciones obligatorias,
huecos de plantilla sin rellenar, tablas mal formadas, formulas LaTeX
invalidas, diagramas Mermaid rotos, numero de fuentes y presencia de los
avisos obligatorios y de la decision final.

Devuelve codigo de salida 1 si hay errores, 0 si solo hay avisos.

  python3 verificar.py --informe informes/mi-caso/informe.md
  python3 verificar.py --informe informe.md --enlaces --json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ag_lib import diagramas, markdown_min as mm  # noqa: E402
from ag_lib.config import (  # noqa: E402
    PLANO_SECCIONES,
    ConfigError,
    cargar_config,
    construir_config,
    contar_palabras,
    palabras_a_paginas,
)
from ag_lib.mates import latex_a_mathml  # noqa: E402

MOJIBAKE = ("Ã¡", "Ã©", "Ã-", "Ã³", "Ãº", "Ã±", "Â¿", "Â¡", "ï¿½", "â€", "Ã\u0081")

# Frases de plantilla; se buscan sin distinguir mayusculas.
FRASES_PENDIENTES = (
    "pendiente de redaccion",
    "pendiente de redacción",
    "_pendiente_",
    "(completar)",
    "por completar",
    "lorem ipsum",
    "aaaa-mm-dd",
    "_/100",
)

# Marcadores tecnicos. Se buscan en MAYUSCULAS y como palabra completa porque
# "TODO" en minusculas es una palabra corriente del espanol ("todo el mercado")
# y no debe interpretarse como un hueco sin rellenar.
MARCAS_TECNICAS = ("TODO", "TBD", "XXX", "FIXME", "PENDIENTE_", "PLACEHOLDER")

AVISOS_OBLIGATORIOS = (
    ("no asesoramiento", r"no\s+constituye\s+asesoramiento"),
    ("nota de licencias", r"parafrase|licencia"),
)

ETIQUETAS_EVIDENCIA = ("DATO", "SUPUESTO", "ESTIMACION", "ESTIMACIÓN", "INFERENCIA")

DECISIONES = ("GO", "PIVOT", "STOP", "ESPERAR")


class Informe(object):
    def __init__(self):
        self.errores = []
        self.avisos = []
        self.oks = []
        self.metricas = {}

    def error(self, msg):
        self.errores.append(msg)

    def aviso(self, msg):
        self.avisos.append(msg)

    def ok(self, msg):
        self.oks.append(msg)

    @property
    def correcto(self):
        return not self.errores


# --------------------------------------------------------------------------
# Comprobaciones
# --------------------------------------------------------------------------


def check_codificacion(ruta, res):
    with open(ruta, "rb") as fh:
        crudo = fh.read()
    try:
        texto = crudo.decode("utf-8")
    except UnicodeDecodeError as exc:
        res.error("El fichero no es UTF-8 valido: %s" % exc)
        return None

    if crudo.startswith(b"\xef\xbb\xbf"):
        res.aviso("El fichero empieza con BOM UTF-8; conviene guardarlo sin BOM.")

    encontrados = [m for m in MOJIBAKE if m in texto]
    if encontrados:
        res.error(
            "Se detecta mojibake (doble codificacion): %s. Reescribe el fichero en UTF-8."
            % ", ".join(encontrados[:6])
        )
    else:
        res.ok("Codificacion UTF-8 correcta y sin mojibake.")

    if not re.search(r"[áéíóúüñÁÉÍÓÚÑ¿¡]", texto):
        res.aviso(
            "No se han encontrado caracteres propios del espanol; revisa que el texto "
            "este acentuado correctamente."
        )
    else:
        res.ok("El texto contiene acentuacion y signos del espanol.")

    if "\r\n" in texto:
        res.aviso("Hay saltos de linea CRLF; se recomienda LF para portabilidad.")
    return texto


def check_extension(md, cfg, res):
    palabras = contar_palabras(md)
    ppp = cfg.get("palabras_por_pagina", 550)
    paginas = palabras_a_paginas(palabras, ppp)
    exig = cfg.exigencias()

    res.metricas["palabras"] = palabras
    res.metricas["paginas_a4"] = paginas
    res.metricas["palabras_objetivo"] = cfg.palabras_objetivo
    res.metricas["paginas_objetivo"] = cfg.paginas_objetivo

    if palabras < exig["palabras_min"]:
        res.error(
            "Extension insuficiente: %d palabras (~%s pag.) frente al objetivo de %d "
            "(minimo aceptable %d). Faltan unas %d palabras."
            % (palabras, paginas, cfg.palabras_objetivo, exig["palabras_min"],
               exig["palabras_min"] - palabras)
        )
    elif palabras > exig["palabras_max"]:
        res.aviso(
            "Extension por encima del objetivo: %d palabras frente a %d (maximo %d). "
            "Recorta redundancias." % (palabras, cfg.palabras_objetivo, exig["palabras_max"])
        )
    else:
        res.ok(
            "Extension dentro del objetivo: %d palabras (~%s paginas A4)."
            % (palabras, paginas)
        )


def check_secciones(md, cfg, res):
    esperadas = [s for s in PLANO_SECCIONES if s["nivel"] <= cfg.nivel]
    claves_presentes = set(re.findall(r"<!--\s*SECCION:\s*([a-z0-9-]+)", md))
    titulos = [mm.texto_plano(t) for t in re.findall(r"^##\s+(.+?)\s*$", md, re.M)]
    titulos_norm = [t.lower() for t in titulos]

    faltan = []
    for sec in esperadas:
        if sec["clave"] in claves_presentes:
            continue
        palabras_clave = sec["titulo"].lower().split()[:3]
        if any(all(p in t for p in palabras_clave) for t in titulos_norm):
            continue
        faltan.append(sec["titulo"])

    res.metricas["secciones_esperadas"] = len(esperadas)
    res.metricas["secciones_h2"] = len(titulos)

    if faltan:
        res.error(
            "Faltan %d secciones obligatorias para el nivel '%s': %s"
            % (len(faltan), cfg.profundidad, "; ".join(faltan[:8]))
        )
    else:
        res.ok("Estan las %d secciones exigidas por el nivel de profundidad." % len(esperadas))

    pendientes = re.findall(r"ESTADO:\s*PENDIENTE", md)
    if pendientes:
        res.error(
            "Hay %d secciones marcadas como ESTADO: PENDIENTE. Redactalas o cambia el estado."
            % len(pendientes)
        )
    else:
        res.ok("Ninguna seccion queda marcada como PENDIENTE.")

    # Presupuesto por seccion
    bloques = re.split(r"(?=^##\s+)", md, flags=re.M)
    desviadas = []
    for bloque in bloques:
        m = re.search(r"<!--\s*SECCION:\s*([a-z0-9-]+).*?PRESUPUESTO:\s*(\d+)", bloque, re.S)
        if not m:
            continue
        clave, presupuesto = m.group(1), int(m.group(2))
        reales = contar_palabras(re.sub(r"<!--.*?-->", "", bloque, flags=re.S))
        if presupuesto >= 150 and reales < presupuesto * 0.45:
            desviadas.append("%s (%d/%d)" % (clave, reales, presupuesto))
    if desviadas:
        res.aviso(
            "Secciones muy por debajo de su presupuesto: %s" % "; ".join(desviadas[:8])
        )


def check_plantilla_sin_rellenar(md, res):
    limpio = re.sub(r"<!--.*?-->", "", md, flags=re.S)

    hallados = [f for f in FRASES_PENDIENTES if f in limpio.lower()]
    for marca in MARCAS_TECNICAS:
        if re.search(r"(?<![A-Za-z])%s(?![a-z])" % re.escape(marca), limpio):
            hallados.append(marca)

    if hallados:
        res.error(
            "Quedan marcas de plantilla sin rellenar: %s" % ", ".join(sorted(set(hallados))[:8])
        )
    else:
        res.ok("No quedan marcas de plantilla sin rellenar.")

    vacias = 0
    for linea in limpio.split("\n"):
        if not linea.strip().startswith("|"):
            continue
        if re.match(r"^\s*\|[\s:|-]+\|\s*$", linea):
            continue
        celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
        if celdas and len([c for c in celdas if not c]) >= max(2, len(celdas) - 1):
            vacias += 1
    res.metricas["filas_tabla_vacias"] = vacias
    if vacias:
        res.error("Hay %d filas de tabla practicamente vacias; rellenalas o eliminalas." % vacias)
    else:
        res.ok("Las tablas no tienen filas vacias de plantilla.")


def check_tablas(md, res):
    md_sin, _ = mm.extraer_bloques_cercados(md)
    lineas = md_sin.split("\n")
    problemas = []
    tablas = 0
    i = 0
    while i < len(lineas) - 1:
        if "|" in lineas[i] and re.match(r"^\s*\|?[\s:|-]*-[\s:|-]*\|?\s*$", lineas[i + 1]):
            tablas += 1
            esperado = len(mm._celdas(lineas[i]))
            j = i + 2
            while j < len(lineas) and "|" in lineas[j] and lineas[j].strip():
                real = len(mm._celdas(lineas[j]))
                if real != esperado:
                    problemas.append(
                        "linea %d: %d columnas frente a %d de la cabecera" % (j + 1, real, esperado)
                    )
                j += 1
            i = j
            continue
        i += 1

    res.metricas["tablas"] = tablas
    if problemas:
        res.error(
            "Tablas con numero de columnas inconsistente (%d casos): %s"
            % (len(problemas), "; ".join(problemas[:6]))
        )
    else:
        res.ok("Las %d tablas tienen columnas consistentes." % tablas)


def check_formulas(md, cfg, res):
    md_sin, bloques = mm.extraer_bloques_cercados(md)

    bloque_dolar = re.findall(r"(?<!\\)\$\$(.+?)(?<!\\)\$\$", md_sin, re.S)
    corchete = re.findall(r"(?<!\\)\\\[(.+?)(?<!\\)\\\]", md_sin, re.S)
    inline = re.findall(r"(?<!\\)(?<!\$)\$(?!\s)([^$\n]{1,300}?)(?<!\s)\$(?!\$)", md_sin)
    paren = re.findall(r"(?<!\\)\\\((.+?)(?<!\\)\\\)", md_sin, re.S)
    fenced = [b["contenido"] for b in bloques if b["lang"] in ("math", "latex")]

    todas = list(bloque_dolar) + list(corchete) + list(inline) + list(paren) + fenced
    res.metricas["formulas"] = len(todas)

    if md_sin.count("$$") % 2 != 0:
        res.error("Hay un numero impar de delimitadores '$$'; alguna formula queda abierta.")

    problemas = []
    for tex in todas:
        _xml, avisos = latex_a_mathml(tex)
        for a in avisos:
            problemas.append("%s -> %s" % (tex.strip()[:40], a))

    minimo = cfg.exigencias()["min_formulas"]
    if len(todas) < minimo:
        res.error(
            "Solo hay %d formulas LaTeX y el nivel '%s' exige al menos %d."
            % (len(todas), cfg.profundidad, minimo)
        )
    else:
        res.ok("Hay %d formulas LaTeX (minimo %d)." % (len(todas), minimo))

    if problemas:
        res.aviso(
            "Formulas con macros no soportadas por el conversor propio (%d): %s"
            % (len(problemas), "; ".join(problemas[:5]))
        )


def check_mermaid(md, cfg, res):
    _md, bloques = mm.extraer_bloques_cercados(md)
    mermaids = [b["contenido"] for b in bloques if b["lang"] == "mermaid"]
    res.metricas["diagramas"] = len(mermaids)

    minimo = cfg.exigencias()["min_diagramas"]
    if len(mermaids) < minimo:
        res.error(
            "Solo hay %d diagramas Mermaid y el nivel '%s' exige al menos %d."
            % (len(mermaids), cfg.profundidad, minimo)
        )
    else:
        res.ok("Hay %d diagramas Mermaid (minimo %d)." % (len(mermaids), minimo))

    problemas = []
    for idx, codigo in enumerate(mermaids, 1):
        for a in diagramas.validar_sintaxis(codigo):
            problemas.append("diagrama %d: %s" % (idx, a))
    if problemas:
        res.error("Diagramas Mermaid con problemas: %s" % "; ".join(problemas[:6]))
    elif mermaids:
        res.ok("La sintaxis basica de los diagramas Mermaid es correcta.")

    tipos = set()
    for codigo in mermaids:
        for linea in codigo.split("\n"):
            l = linea.strip()
            if l and not l.startswith("%%"):
                tipos.add(l.split()[0].split("-")[0])
                break
    if len(mermaids) >= 3 and len(tipos) < 2:
        res.aviso(
            "Todos los diagramas son del mismo tipo (%s); varia el tipo segun lo que "
            "quieras mostrar." % ", ".join(sorted(tipos))
        )


def check_fuentes(md, cfg, res, comprobar_http=False):
    enlaces = re.findall(r"\[[^\]]+\]\((https?://[^)\s]+)\)", md)
    unicos = sorted(set(enlaces))
    res.metricas["enlaces"] = len(enlaces)
    res.metricas["enlaces_unicos"] = len(unicos)

    minimo = cfg.exigencias()["min_fuentes"]
    if len(unicos) < minimo:
        res.error(
            "Solo hay %d fuentes enlazadas distintas y el nivel '%s' exige al menos %d."
            % (len(unicos), cfg.profundidad, minimo)
        )
    else:
        res.ok("Hay %d fuentes enlazadas distintas (minimo %d)." % (len(unicos), minimo))

    desnudos = re.findall(r"(?<!\()(?<!\[)\bhttps?://[^\s)\]]+", md)
    desnudos = [u for u in desnudos if u not in enlaces]
    if desnudos:
        res.aviso(
            "Hay %d URL sin formato Markdown [texto](url): %s"
            % (len(desnudos), ", ".join(desnudos[:3]))
        )

    oficiales = (
        "ine.es", "europa.eu", "bde.es", "boe.es", "oecd.org", "worldbank.org",
        "ecb.europa.eu", "datos.gob.es", "aepd.es", "oepm.es", "wipo.int",
        "agenciatributaria.es", "seg-social.es", "cdti.es", "enisa.es",
        "comercio.gob.es", "incibe.es", "un.org", "infosubvenciones.es",
        "paeelectronico.es", "ipyme.org", "cnmc.es", "mites.gob.es", "insst.es",
    )
    n_oficiales = sum(1 for u in unicos if any(d in u for d in oficiales))
    res.metricas["fuentes_oficiales"] = n_oficiales
    if unicos and n_oficiales == 0:
        res.error(
            "Ninguna fuente pertenece a organismos oficiales. Apoya el analisis en "
            "estadistica y normativa oficial (INE, Eurostat, BOE, EUR-Lex...)."
        )
    elif n_oficiales < max(3, minimo // 3):
        res.aviso(
            "Solo %d de %d fuentes son de organismos oficiales; refuerza la base oficial."
            % (n_oficiales, len(unicos))
        )
    else:
        res.ok("%d de %d fuentes son de organismos oficiales." % (n_oficiales, len(unicos)))

    if comprobar_http and unicos:
        try:
            from concurrent.futures import ThreadPoolExecutor
            from urllib.error import HTTPError
            from urllib.request import Request, urlopen

            def _chk(u):
                try:
                    req = Request(u, headers={"User-Agent": "analisis-viabilidad-negocio/1.0"})
                    with urlopen(req, timeout=20) as r:
                        return u, r.status
                except HTTPError as e:
                    return u, e.code
                except Exception:
                    return u, "ERR"

            with ThreadPoolExecutor(max_workers=8) as ex:
                resultados = list(ex.map(_chk, unicos))
            rotos = [
                (u, c) for u, c in resultados
                if isinstance(c, int) and c in (404, 410, 400)
            ]
            if rotos:
                res.error(
                    "Enlaces rotos o inexistentes (%d): %s"
                    % (len(rotos), "; ".join("%s (%s)" % (u, c) for u, c in rotos[:5]))
                )
            else:
                res.ok("Ningun enlace devuelve 404/410 en la comprobacion HTTP.")
        except Exception as exc:
            res.aviso("No se pudo comprobar los enlaces por HTTP: %s" % exc)


def _texto_continuo(md):
    """Aplana el texto para buscar frases que cruzan lineas o citas.

    Elimina los prefijos de blockquote y el marcado de enfasis, de modo que
    "**no constituye\n> asesoramiento**" siga siendo detectable.
    """
    plano = re.sub(r"^\s*>\s?", " ", md, flags=re.M)
    plano = plano.replace("*", "").replace("_", " ")
    return re.sub(r"\s+", " ", plano)


def check_contenido_obligatorio(md, res):
    continuo = _texto_continuo(md)
    for nombre, patron in AVISOS_OBLIGATORIOS:
        if not re.search(patron, continuo, re.I):
            res.error("Falta el aviso obligatorio: %s." % nombre)
        else:
            res.ok("Incluye el aviso de %s." % nombre)

    etiquetas = [e for e in ETIQUETAS_EVIDENCIA if e in md]
    res.metricas["etiquetas_evidencia"] = len(etiquetas)
    if len(etiquetas) < 2:
        res.aviso(
            "Apenas se usan las etiquetas DATO/SUPUESTO/ESTIMACION/INFERENCIA; "
            "marcar la naturaleza de cada cifra evita falsa precision."
        )
    else:
        res.ok("Usa etiquetas de trazabilidad de la evidencia (%s)." % ", ".join(etiquetas))

    m = re.search(r"\b(\d{1,3})\s*/\s*100\b", md)
    if m:
        valor = int(m.group(1))
        res.metricas["puntuacion"] = valor
        if valor > 100:
            res.error("La puntuacion declarada supera 100.")
        else:
            res.ok("Declara una puntuacion de viabilidad: %d/100." % valor)
    else:
        res.error("No se encuentra la puntuacion de la rubrica en formato NN/100.")

    encontrada = [d for d in DECISIONES if re.search(r"\b%s\b" % d, md)]
    if not encontrada:
        res.error("No se declara la decision final (GO, PIVOT, STOP o ESPERAR).")
    else:
        res.ok("Declara decision: %s." % ", ".join(encontrada))

    if not re.search(r"\bveto", md, re.I):
        res.aviso("No se mencionan los vetos; indica explicitamente si no hay ninguno.")

    if re.search(r"ficticio|ilustrativo", md, re.I):
        res.ok("Los ejemplos numericos se identifican como ficticios o ilustrativos.")
    else:
        res.aviso(
            "No se marca ningun ejemplo como ficticio; si incluyes cifras inventadas "
            "para ilustrar formulas, etiquetalas de forma explicita."
        )


def check_cifras_sin_fuente(md, res):
    """Heuristica suave: secciones con muchas cifras y ninguna fuente ni etiqueta."""
    sospechosas = []
    for bloque in re.split(r"(?=^##\s+)", md, flags=re.M):
        titulo = re.match(r"^##\s+(.+?)\s*$", bloque, re.M)
        if not titulo:
            continue
        limpio = re.sub(r"<!--.*?-->", "", bloque, flags=re.S)
        cifras = re.findall(r"\b\d[\d.,]{2,}\b|\b\d+\s?%|\b\d+\s?(?:€|EUR)", limpio)
        if len(cifras) < 6:
            continue
        tiene_fuente = "http" in limpio
        tiene_etiqueta = any(e in limpio for e in ETIQUETAS_EVIDENCIA)
        tiene_ficticio = re.search(r"ficticio|ilustrativo|supuesto", limpio, re.I)
        if not (tiene_fuente or tiene_etiqueta or tiene_ficticio):
            sospechosas.append(mm.texto_plano(titulo.group(1))[:48])
    if sospechosas:
        res.aviso(
            "Secciones con muchas cifras y sin fuente, etiqueta ni marca de ejemplo: %s"
            % "; ".join(sospechosas[:6])
        )
    else:
        res.ok("Las secciones con cifras aportan fuente, etiqueta o marca de ejemplo.")


# --------------------------------------------------------------------------
# Principal
# --------------------------------------------------------------------------


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="verificar.py",
        description="Verifica la calidad del informe antes de publicarlo.",
    )
    p.add_argument("--informe", required=True, help="Ruta del informe Markdown.")
    p.add_argument("--config", default=None, help="Ruta de informe.config.json.")
    p.add_argument("--enlaces", action="store_true", help="Comprueba los enlaces por HTTP.")
    p.add_argument("--json", action="store_true", help="Salida en JSON.")
    p.add_argument(
        "--permisivo",
        action="store_true",
        help="Devuelve 0 aunque haya errores (solo para inspeccion).",
    )
    args = p.parse_args(argv)

    if not os.path.isfile(args.informe):
        print("ERROR: no existe el informe %s" % args.informe, file=sys.stderr)
        return 2

    res = Informe()
    md = check_codificacion(args.informe, res)
    if md is None:
        print("Codificacion invalida; no se puede continuar.", file=sys.stderr)
        return 1

    ruta_cfg = args.config or os.path.join(os.path.dirname(args.informe), "informe.config.json")
    try:
        cfg = cargar_config(ruta_cfg)
    except ConfigError:
        titulo = re.search(r"^#\s+(.+)$", md, re.M)
        cfg = construir_config(tema=titulo.group(1) if titulo else "Informe")
        res.aviso(
            "No se encontro %s; se verifica con los valores por defecto del nivel "
            "'estandar'." % ruta_cfg
        )

    check_extension(md, cfg, res)
    check_secciones(md, cfg, res)
    check_plantilla_sin_rellenar(md, res)
    check_tablas(md, res)
    check_formulas(md, cfg, res)
    check_mermaid(md, cfg, res)
    check_fuentes(md, cfg, res, comprobar_http=args.enlaces)
    check_contenido_obligatorio(md, res)
    check_cifras_sin_fuente(md, res)

    if args.json:
        print(
            json.dumps(
                {
                    "correcto": res.correcto,
                    "errores": res.errores,
                    "avisos": res.avisos,
                    "superadas": res.oks,
                    "metricas": res.metricas,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0 if (res.correcto or args.permisivo) else 1

    print("=" * 74)
    print("VERIFICACION DEL INFORME")
    print("=" * 74)
    print("Fichero: %s" % args.informe)
    print("Nivel  : %s | objetivo %d palabras (~%s pag. A4)"
          % (cfg.profundidad, cfg.palabras_objetivo, cfg.paginas_objetivo))
    print("-" * 74)
    print("METRICAS")
    for clave in (
        "palabras", "paginas_a4", "secciones_h2", "secciones_esperadas", "tablas",
        "formulas", "diagramas", "enlaces_unicos", "fuentes_oficiales", "puntuacion",
    ):
        if clave in res.metricas:
            print("  %-22s %s" % (clave, res.metricas[clave]))
    print("-" * 74)

    if res.errores:
        print("ERRORES (%d) - hay que corregirlos:" % len(res.errores))
        for e in res.errores:
            print("  [X] %s" % e)
        print()
    if res.avisos:
        print("AVISOS (%d) - conviene revisarlos:" % len(res.avisos))
        for a in res.avisos:
            print("  [!] %s" % a)
        print()
    if res.oks:
        print("COMPROBACIONES SUPERADAS (%d):" % len(res.oks))
        for o in res.oks:
            print("  [v] %s" % o)
        print()

    print("=" * 74)
    if res.correcto:
        print("RESULTADO: APTO para publicar (%d avisos)." % len(res.avisos))
    else:
        print("RESULTADO: NO APTO. Corrige los %d errores y vuelve a verificar."
              % len(res.errores))
    print("=" * 74)
    return 0 if (res.correcto or args.permisivo) else 1


if __name__ == "__main__":
    sys.exit(main())
