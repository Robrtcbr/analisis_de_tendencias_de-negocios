#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banco de ideas y tendencias de negocio con estado de iteracion.

Flujo previsto
--------------
1. ``plantilla``  : imprime el brief de investigacion y el esquema JSON que el
                    agente debe rellenar tras buscar ideas en fuentes abiertas.
2. ``registrar``  : valida el JSON, deduplica y escribe ``banco-ideas.md`` mas
                    ``estado.json``.
3. ``siguiente``  : devuelve la siguiente idea pendiente y el comando listo para
                    lanzar ``plan_informe.py``.
4. ``completar``  : marca una idea como analizada con su puntuacion y decision.
5. ``resumen``    : muestra el avance de la iteracion.

El Markdown se regenera siempre desde el estado, de modo que es la vista
legible y el JSON es la fuente de verdad para automatizar el bucle.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ag_lib.config import slug  # noqa: E402

CATEGORIAS_SUGERIDAS = [
    "Servicios a empresas (B2B)",
    "Servicios a personas (B2C)",
    "Comercio y distribucion",
    "Industria, fabricacion y artesania",
    "Alimentacion y hosteleria",
    "Salud, cuidados y bienestar",
    "Educacion y formacion",
    "Energia, agua y eficiencia",
    "Economia circular, reparacion y residuos",
    "Logistica, movilidad y transporte",
    "Construccion, vivienda y rehabilitacion",
    "Turismo y experiencias",
    "Agroalimentario y medio rural",
    "Software, datos e inteligencia artificial",
    "Ciberseguridad y cumplimiento",
    "Finanzas, seguros y pagos",
    "Cultura, ocio y deporte",
    "Silver economy y accesibilidad",
    "Empleo, talento y trabajo remoto",
    "Sector publico y licitaciones",
]

ESTADOS = ("pendiente", "en-curso", "analizada", "descartada")

DECISIONES = ("go", "pivot", "stop", "esperar", "")

CAMPOS_OBLIGATORIOS = ("titulo", "categoria", "descripcion", "senal")

ESQUEMA_EJEMPLO = {
    "ideas": [
        {
            "titulo": "Titulo corto y concreto de la idea o tendencia",
            "categoria": "Economia circular, reparacion y residuos",
            "descripcion": "Que se vende, a quien y como se cobra, en 1-2 frases.",
            "senal": "Que cambio observable la hace relevante ahora y donde se ve.",
            "publico_sugerido": "emprendedor",
            "modelo_ingresos": "suscripcion | transaccion | servicio | licencia | mixto",
            "cliente_objetivo": "Segmento pagador concreto.",
            "riesgo_principal": "La hipotesis que puede tumbar el caso.",
            "esfuerzo": "bajo | medio | alto",
            "horizonte": "corto | medio | largo",
            "fuentes": [
                "https://www.ine.es/ - que dato aporta",
                "https://ec.europa.eu/eurostat/ - que dato aporta",
            ],
        }
    ]
}

BRIEF = u"""
================================================================================
BRIEF DE INVESTIGACION: BANCO DE {n} IDEAS O TENDENCIAS DE NEGOCIO
================================================================================

OBJETIVO
  Construir una lista de {n} ideas o tendencias con potencial de negocio,
  suficientemente diversa para no repetir el mismo patron, y con una senal
  verificable detras de cada una.

REGLAS DE CALIDAD
  1. Cada idea necesita una SENAL observable y su fuente: cambio normativo,
     demografico, de costes, de tecnologia, de comportamiento o de oferta.
     Un titular no es una senal; indica que dato lo respalda.
  2. Prohibido inventar cifras de mercado. Si citas una magnitud, enlaza la
     fuente y su fecha. Si no la tienes, describe la senal cualitativamente.
  3. Diversifica: cubre al menos 10 de las categorias listadas abajo y mezcla
     negocios intensivos en capital con otros de servicio ligero, digitales
     con presenciales, y B2B con B2C.
  4. Concreta el pagador. "Todo el mundo" no es un cliente objetivo.
  5. Descarta de entrada lo que sea ilegal, dependa de engano o cause dano.
  6. Evita duplicados semanticos: dos variantes del mismo negocio cuentan una.

CATEGORIAS SUGERIDAS
{categorias}

FUENTES RECOMENDADAS PARA LA BUSQUEDA
  Oficiales: INE, Eurostat, Banco de Espana, BCE, OCDE, Banco Mundial, BOE,
  EUR-Lex, datos.gob.es, data.europa.eu, DataComex, UN Comtrade, OEPM, EUIPO,
  WIPO, BDNS, CDTI, ENISA.
  Senal digital: Google Trends (indice relativo, no volumen absoluto).
  Senal de oferta: ofertas de empleo, licitaciones publicas, marketplaces,
  patentes recientes, ferias sectoriales, notas de prensa de reguladores.

SALIDA ESPERADA
  Un JSON con esta forma, guardado por ejemplo en ideas/ideas.json:

{esquema}

  Despues ejecuta:
    python3 scripts/banco_ideas.py registrar --json ideas/ideas.json
================================================================================
"""


# --------------------------------------------------------------------------
# Estado
# --------------------------------------------------------------------------


def _ruta_estado(carpeta):
    return os.path.join(carpeta, "estado.json")


def _ruta_md(carpeta):
    return os.path.join(carpeta, "banco-ideas.md")


def cargar_estado(carpeta):
    ruta = _ruta_estado(carpeta)
    if not os.path.isfile(ruta):
        return {"creado": date.today().isoformat(), "ideas": []}
    with open(ruta, "r", encoding="utf-8") as fh:
        return json.load(fh)


def guardar_estado(carpeta, estado):
    if not os.path.isdir(carpeta):
        os.makedirs(carpeta)
    estado["actualizado"] = date.today().isoformat()
    with open(_ruta_estado(carpeta), "w", encoding="utf-8") as fh:
        json.dump(estado, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    escribir_md(carpeta, estado)
    return estado


def _normalizar_titulo(t):
    t = re.sub(r"\s+", " ", (t or "").strip().lower())
    t = re.sub(r"[^\wáéíóúüñ ]", "", t)
    palabras = [p for p in t.split() if p not in ("de", "la", "el", "para", "con", "y", "en", "por")]
    return " ".join(sorted(palabras))


def escribir_md(carpeta, estado):
    ideas = estado.get("ideas", [])
    total = len(ideas)
    por_estado = {}
    for it in ideas:
        por_estado[it.get("estado", "pendiente")] = por_estado.get(it.get("estado", "pendiente"), 0) + 1

    lineas = [
        u"# Banco de ideas y tendencias de negocio",
        u"",
        u"| Metrica | Valor |",
        u"|---|---|",
        u"| Ideas registradas | %d |" % total,
        u"| Pendientes | %d |" % por_estado.get("pendiente", 0),
        u"| En curso | %d |" % por_estado.get("en-curso", 0),
        u"| Analizadas | %d |" % por_estado.get("analizada", 0),
        u"| Descartadas | %d |" % por_estado.get("descartada", 0),
        u"| Creado | %s |" % estado.get("creado", ""),
        u"| Actualizado | %s |" % estado.get("actualizado", date.today().isoformat()),
        u"",
        u"> Cada idea incluye una **senal** observable con su fuente. Las magnitudes de",
        u"> mercado solo aparecen si estan citadas y fechadas. Este banco es material de",
        u"> trabajo: la viabilidad se decide en el informe individual de cada idea.",
        u"",
        u"## Cola de iteracion",
        u"",
        u"| # | ID | Idea | Categoria | Estado | Puntuacion | Decision | Informe |",
        u"|---|---|---|---|---|---:|---|---|",
    ]
    for idx, it in enumerate(ideas, 1):
        informe = it.get("informe") or ""
        enlace = "[ver](%s)" % informe if informe else ""
        lineas.append(
            u"| %d | `%s` | %s | %s | %s | %s | %s | %s |"
            % (
                idx,
                it.get("id", ""),
                it.get("titulo", ""),
                it.get("categoria", ""),
                it.get("estado", "pendiente"),
                it.get("puntuacion") if it.get("puntuacion") is not None else "",
                (it.get("decision") or "").upper(),
                enlace,
            )
        )

    lineas.extend([u"", u"---", u"", u"## Fichas de las ideas", u""])
    for idx, it in enumerate(ideas, 1):
        lineas.extend(
            [
                u"### %d. %s" % (idx, it.get("titulo", "")),
                u"",
                u"- **ID:** `%s`" % it.get("id", ""),
                u"- **Categoria:** %s" % it.get("categoria", ""),
                u"- **Descripcion:** %s" % it.get("descripcion", ""),
                u"- **Senal observable:** %s" % it.get("senal", ""),
                u"- **Cliente objetivo:** %s" % (it.get("cliente_objetivo") or "por definir"),
                u"- **Modelo de ingresos:** %s" % (it.get("modelo_ingresos") or "por definir"),
                u"- **Riesgo principal:** %s" % (it.get("riesgo_principal") or "por evaluar"),
                u"- **Esfuerzo estimado:** %s | **Horizonte:** %s"
                % (it.get("esfuerzo") or "n/d", it.get("horizonte") or "n/d"),
                u"- **Publico sugerido del informe:** %s" % (it.get("publico_sugerido") or "emprendedor"),
                u"- **Estado:** %s" % it.get("estado", "pendiente"),
            ]
        )
        fuentes = it.get("fuentes") or []
        if fuentes:
            lineas.append(u"- **Fuentes de la senal:**")
            for f in fuentes:
                lineas.append(u"  - %s" % f)
        if it.get("puntuacion") is not None:
            lineas.append(
                u"- **Resultado del analisis:** %s/100 -> %s"
                % (it.get("puntuacion"), (it.get("decision") or "").upper())
            )
        if it.get("notas"):
            lineas.append(u"- **Notas:** %s" % it["notas"])
        lineas.append(u"")

    with open(_ruta_md(carpeta), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lineas).rstrip() + "\n")


# --------------------------------------------------------------------------
# Subcomandos
# --------------------------------------------------------------------------


def cmd_plantilla(args):
    cats = "\n".join("    - %s" % c for c in CATEGORIAS_SUGERIDAS)
    esquema = json.dumps(ESQUEMA_EJEMPLO, ensure_ascii=False, indent=2)
    esquema = "\n".join("  " + l for l in esquema.split("\n"))
    print(BRIEF.format(n=args.n, categorias=cats, esquema=esquema))
    if args.guardar:
        carpeta = os.path.dirname(os.path.abspath(args.guardar))
        if carpeta and not os.path.isdir(carpeta):
            os.makedirs(carpeta)
        with open(args.guardar, "w", encoding="utf-8") as fh:
            json.dump(ESQUEMA_EJEMPLO, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        print("Esquema de ejemplo guardado en %s" % args.guardar)
    return 0


def cmd_registrar(args):
    if args.json == "-":
        datos = json.load(sys.stdin)
    else:
        if not os.path.isfile(args.json):
            print("ERROR: no existe %s" % args.json, file=sys.stderr)
            return 2
        with open(args.json, "r", encoding="utf-8") as fh:
            datos = json.load(fh)

    entrantes = datos.get("ideas") if isinstance(datos, dict) else datos
    if not isinstance(entrantes, list):
        print("ERROR: el JSON debe ser una lista o un objeto con clave 'ideas'.", file=sys.stderr)
        return 2

    estado = cargar_estado(args.carpeta) if not args.reiniciar else {
        "creado": date.today().isoformat(),
        "ideas": [],
    }
    existentes = {_normalizar_titulo(i.get("titulo")) for i in estado["ideas"]}
    ids_usados = {i.get("id") for i in estado["ideas"]}

    errores = []
    duplicadas = 0
    agregadas = 0

    for pos, cruda in enumerate(entrantes, 1):
        if not isinstance(cruda, dict):
            errores.append("Entrada %d no es un objeto." % pos)
            continue
        faltan = [c for c in CAMPOS_OBLIGATORIOS if not str(cruda.get(c) or "").strip()]
        if faltan:
            errores.append(
                "Idea %d (%r): faltan campos %s"
                % (pos, str(cruda.get("titulo"))[:40], ", ".join(faltan))
            )
            continue

        clave = _normalizar_titulo(cruda["titulo"])
        if clave in existentes:
            duplicadas += 1
            continue

        base = slug(cruda["titulo"], 40) or "idea"
        ident = base
        sufijo = 2
        while ident in ids_usados:
            ident = "%s-%d" % (base, sufijo)
            sufijo += 1
        ids_usados.add(ident)
        existentes.add(clave)

        estado["ideas"].append(
            {
                "id": ident,
                "titulo": str(cruda["titulo"]).strip(),
                "categoria": str(cruda["categoria"]).strip(),
                "descripcion": str(cruda["descripcion"]).strip(),
                "senal": str(cruda["senal"]).strip(),
                "cliente_objetivo": str(cruda.get("cliente_objetivo") or "").strip(),
                "modelo_ingresos": str(cruda.get("modelo_ingresos") or "").strip(),
                "riesgo_principal": str(cruda.get("riesgo_principal") or "").strip(),
                "esfuerzo": str(cruda.get("esfuerzo") or "").strip(),
                "horizonte": str(cruda.get("horizonte") or "").strip(),
                "publico_sugerido": str(cruda.get("publico_sugerido") or "emprendedor").strip(),
                "fuentes": [str(f) for f in (cruda.get("fuentes") or [])],
                "estado": "pendiente",
                "puntuacion": None,
                "decision": "",
                "informe": "",
                "notas": str(cruda.get("notas") or "").strip(),
                "registrada": date.today().isoformat(),
            }
        )
        agregadas += 1

    guardar_estado(args.carpeta, estado)

    print("Ideas agregadas   : %d" % agregadas)
    print("Duplicadas omitidas: %d" % duplicadas)
    print("Total en el banco : %d" % len(estado["ideas"]))
    print("Markdown          : %s" % _ruta_md(args.carpeta))
    print("Estado JSON       : %s" % _ruta_estado(args.carpeta))

    cats = len({i["categoria"] for i in estado["ideas"]})
    print("Categorias cubiertas: %d" % cats)
    if errores:
        print("\nAVISOS DE VALIDACION (%d):" % len(errores))
        for e in errores[:20]:
            print("  - %s" % e)
    sin_fuente = [i["id"] for i in estado["ideas"] if not i["fuentes"]]
    if sin_fuente:
        print(
            "\nAVISO: %d ideas sin fuente de la senal: %s"
            % (len(sin_fuente), ", ".join(sin_fuente[:10]))
        )
    if args.objetivo and len(estado["ideas"]) < args.objetivo:
        print(
            "\nFALTAN %d ideas para alcanzar el objetivo de %d."
            % (args.objetivo - len(estado["ideas"]), args.objetivo)
        )
    return 0 if not errores else 1


def cmd_listar(args):
    estado = cargar_estado(args.carpeta)
    ideas = estado.get("ideas", [])
    if args.estado:
        ideas = [i for i in ideas if i.get("estado") == args.estado]
    if args.categoria:
        ideas = [i for i in ideas if args.categoria.lower() in i.get("categoria", "").lower()]
    if args.json:
        print(json.dumps(ideas, ensure_ascii=False, indent=2))
        return 0
    if not ideas:
        print("Sin ideas que coincidan.")
        return 0
    print("%-3s %-34s %-30s %-11s %5s %-7s" % ("#", "ID", "IDEA", "ESTADO", "PTS", "DEC."))
    print("-" * 96)
    for idx, i in enumerate(ideas, 1):
        print(
            "%-3d %-34s %-30s %-11s %5s %-7s"
            % (
                idx,
                i.get("id", "")[:34],
                i.get("titulo", "")[:30],
                i.get("estado", ""),
                i.get("puntuacion") if i.get("puntuacion") is not None else "-",
                (i.get("decision") or "-").upper(),
            )
        )
    return 0


def cmd_siguiente(args):
    estado = cargar_estado(args.carpeta)
    pendientes = [i for i in estado.get("ideas", []) if i.get("estado") == "pendiente"]
    if not pendientes:
        print("NO_HAY_PENDIENTES")
        restantes = [i for i in estado.get("ideas", []) if i.get("estado") == "en-curso"]
        if restantes:
            print("Quedan %d en curso: %s" % (len(restantes), ", ".join(i["id"] for i in restantes)))
        return 0

    idea = pendientes[0]
    if args.marcar:
        for i in estado["ideas"]:
            if i["id"] == idea["id"]:
                i["estado"] = "en-curso"
        guardar_estado(args.carpeta, estado)
        pendientes = [i for i in estado["ideas"] if i.get("estado") == "pendiente"]

    if args.json:
        print(json.dumps(idea, ensure_ascii=False, indent=2))
        return 0

    print("ID          : %s" % idea["id"])
    print("Idea        : %s" % idea["titulo"])
    print("Categoria   : %s" % idea["categoria"])
    print("Descripcion : %s" % idea["descripcion"])
    print("Senal       : %s" % idea["senal"])
    print("Cliente     : %s" % (idea.get("cliente_objetivo") or "por definir"))
    print("Riesgo      : %s" % (idea.get("riesgo_principal") or "por evaluar"))
    if idea.get("fuentes"):
        print("Fuentes     :")
        for f in idea["fuentes"]:
            print("   - %s" % f)
    print("Pendientes restantes: %d" % len(pendientes))
    print()
    print("COMANDO SUGERIDO:")
    print(
        '  python3 scripts/plan_informe.py --tema "%s" \\\n'
        "      --publico %s --tono %s --profundidad %s --paginas %s --idea %s"
        % (
            idea["titulo"].replace('"', "'"),
            idea.get("publico_sugerido") or "emprendedor",
            args.tono,
            args.profundidad,
            args.paginas,
            idea["id"],
        )
    )
    return 0


def cmd_completar(args):
    estado = cargar_estado(args.carpeta)
    objetivo = None
    for i in estado.get("ideas", []):
        if i.get("id") == args.id:
            objetivo = i
            break
    if objetivo is None:
        print("ERROR: no existe la idea %r" % args.id, file=sys.stderr)
        return 2

    if args.puntuacion is not None:
        if not 0 <= args.puntuacion <= 100:
            print("ERROR: la puntuacion debe estar entre 0 y 100.", file=sys.stderr)
            return 2
        objetivo["puntuacion"] = args.puntuacion
    if args.decision:
        objetivo["decision"] = args.decision.lower()
    if args.informe:
        objetivo["informe"] = args.informe
    if args.notas:
        objetivo["notas"] = args.notas
    objetivo["estado"] = args.estado
    objetivo["completada"] = date.today().isoformat()

    guardar_estado(args.carpeta, estado)
    print(
        "Idea %s -> estado=%s puntuacion=%s decision=%s"
        % (args.id, objetivo["estado"], objetivo.get("puntuacion"), (objetivo.get("decision") or "").upper())
    )
    pendientes = sum(1 for i in estado["ideas"] if i.get("estado") == "pendiente")
    print("Pendientes restantes: %d" % pendientes)
    return 0


def cmd_resumen(args):
    estado = cargar_estado(args.carpeta)
    ideas = estado.get("ideas", [])
    if not ideas:
        print("El banco de ideas esta vacio. Empieza con: banco_ideas.py plantilla")
        return 0
    conteo = {}
    for e in ESTADOS:
        conteo[e] = sum(1 for i in ideas if i.get("estado") == e)
    analizadas = [i for i in ideas if i.get("puntuacion") is not None]
    print("Total ideas    : %d" % len(ideas))
    for e in ESTADOS:
        print("  %-12s : %d" % (e, conteo[e]))
    print("Categorias     : %d" % len({i.get("categoria") for i in ideas}))
    if analizadas:
        medias = sum(i["puntuacion"] for i in analizadas) / float(len(analizadas))
        print("Puntuacion media de las analizadas: %.1f/100" % medias)
        for dec in ("go", "pivot", "stop", "esperar"):
            n = sum(1 for i in analizadas if (i.get("decision") or "") == dec)
            if n:
                print("  %-8s : %d" % (dec.upper(), n))
        mejores = sorted(analizadas, key=lambda i: i["puntuacion"], reverse=True)[:5]
        print("\nMejor puntuadas:")
        for i in mejores:
            print("  %5s  %-40s %s" % (i["puntuacion"], i["titulo"][:40], (i.get("decision") or "").upper()))
    print("\nMarkdown: %s" % _ruta_md(args.carpeta))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="banco_ideas.py",
        description="Gestiona un banco de ideas/tendencias de negocio e itera sobre ellas.",
    )
    p.add_argument("--carpeta", default="ideas", help="Carpeta del banco (defecto: ideas).")
    sub = p.add_subparsers(dest="cmd")

    sp = sub.add_parser("plantilla", help="Imprime el brief de investigacion y el esquema JSON.")
    sp.add_argument("--n", type=int, default=50, help="Numero de ideas objetivo (defecto 50).")
    sp.add_argument("--guardar", default=None, help="Guarda un JSON de ejemplo en esta ruta.")
    sp.set_defaults(func=cmd_plantilla)

    sp = sub.add_parser("registrar", help="Registra ideas desde un JSON.")
    sp.add_argument("--json", required=True, help="Ruta del JSON o '-' para stdin.")
    sp.add_argument("--objetivo", type=int, default=50, help="Numero de ideas esperado.")
    sp.add_argument("--reiniciar", action="store_true", help="Descarta el banco anterior.")
    sp.set_defaults(func=cmd_registrar)

    sp = sub.add_parser("listar", help="Lista las ideas del banco.")
    sp.add_argument("--estado", choices=list(ESTADOS), default=None)
    sp.add_argument("--categoria", default=None)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_listar)

    sp = sub.add_parser("siguiente", help="Devuelve la siguiente idea pendiente.")
    sp.add_argument("--marcar", action="store_true", help="Marca la idea como en-curso.")
    sp.add_argument("--json", action="store_true")
    sp.add_argument("--tono", default="neutral-tecnico")
    sp.add_argument("--profundidad", default="estandar")
    sp.add_argument("--paginas", default="12")
    sp.set_defaults(func=cmd_siguiente)

    sp = sub.add_parser("completar", help="Marca una idea como analizada.")
    sp.add_argument("--id", required=True)
    sp.add_argument("--puntuacion", type=int, default=None)
    sp.add_argument("--decision", choices=[d for d in DECISIONES if d], default=None)
    sp.add_argument("--informe", default=None, help="Ruta del informe generado.")
    sp.add_argument("--notas", default=None)
    sp.add_argument("--estado", choices=list(ESTADOS), default="analizada")
    sp.set_defaults(func=cmd_completar)

    sp = sub.add_parser("resumen", help="Muestra el avance de la iteracion.")
    sp.set_defaults(func=cmd_resumen)

    args = p.parse_args(argv)
    if not getattr(args, "func", None):
        p.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
