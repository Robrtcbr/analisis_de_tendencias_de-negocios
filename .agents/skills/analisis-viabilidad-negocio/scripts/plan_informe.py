#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Crea la configuracion y el andamiaje del informe de viabilidad.

El script NO escribe el analisis: reparte el presupuesto de palabras entre
las secciones que corresponden al nivel de profundidad elegido y deja en cada
una las instrucciones, las exigencias de evidencia y los huecos que el agente
debe rellenar con investigacion real.

Ejemplos
--------
  python3 plan_informe.py --tema "Reparacion de electrodomesticos por suscripcion" \
      --publico inversor --tono ejecutivo-directo --profundidad profundo --paginas 30

  python3 plan_informe.py --tema "Micrologistica de ultima milla en frio" \
      --palabras 9000 --publico banco --tono critico-esceptico --formatos md,epub,html
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ag_lib import config as cfgmod  # noqa: E402
from ag_lib.config import (  # noqa: E402
    ConfigError,
    PROFUNDIDADES,
    PUBLICOS,
    TONOS,
    construir_config,
    palabras_a_paginas,
)

PLANTILLA_CABECERA = u"""# {titulo}

> **Informe de analisis de tendencia, validacion y viabilidad de negocio**

| Parametro | Valor |
|---|---|
| Tema analizado | {tema} |
| Publico objetivo | {publico} |
| Tono | {tono} |
| Nivel de profundidad | {profundidad} |
| Extension objetivo | {palabras} palabras (~{paginas} paginas A4) |
| Ambito geografico | {geografia} |
| Fecha de corte | {fecha} |
| Autoria | {autor} |
| Version | 1.0 |

> **Aviso esencial.** Este documento es un analisis metodologico y **no constituye
> asesoramiento legal, fiscal, laboral, financiero, contable ni de inversion**. Ninguna
> lista generica sustituye el analisis de la actividad concreta, el municipio, la
> comunidad autonoma, el Estado miembro ni los mercados de destino. Toda norma, ayuda,
> tipo, umbral o tramite debe verificarse en fuentes oficiales vigentes y, cuando
> proceda, con profesionales habilitados antes de actuar.

> **Nota de licencias y citas.** El contenido procedente de fuentes enlazadas ha sido
> resumido y parafraseado para cumplir las restricciones de licencia. No se reproducen
> citas textuales extensas. Deben respetarse las condiciones de reutilizacion y
> atribucion de cada conjunto de datos.

> **Trazabilidad de la evidencia.** Cada cifra material se etiqueta como **DATO**
> (observacion con fuente), **SUPUESTO** (valor adoptado), **ESTIMACION** (calculo) o
> **INFERENCIA** (interpretacion). Los ejemplos numericos marcados como *ficticios*
> ilustran formulas y no son previsiones.

---

## Indice

<!-- INDICE: genera aqui la tabla de contenidos con enlaces a cada seccion -->

---
"""

PLANTILLA_SECCION = u"""
## {numero}. {titulo}

<!-- SECCION: {clave}
     PRESUPUESTO: {palabras} palabras (~{paginas} pag. A4)
     GUIA: {guia}
     EXIGE: {exige}
     ESTADO: PENDIENTE  -> cambia a REDACTADA cuando termines esta seccion
-->

{andamiaje}
"""

ANDAMIAJE_GENERICO = u"""_Pendiente de redaccion._"""

ANDAMIAJES = {
    "resumen-ejecutivo": u"""**Veredicto:** _GO condicionado / PIVOT / STOP / ESPERAR_ — _(completar)_
**Puntuacion:** _/100 — **Vetos:** _ninguno o listar_

_Sintesis en un parrafo: que cambia, quien paga, cuanto, con que riesgo y que decision se propone._

| Dimension | Hallazgo | Evidencia | Implicacion |
|---|---|---|---|
| Tendencia |  |  |  |
| Demanda y pago |  |  |  |
| Economia unitaria |  |  |  |
| Competencia |  |  |  |
| Riesgo o veto principal |  |  |  |
""",
    "protocolo-fuentes": u"""| ID | Pregunta | Fuente y enlace | Tipo | Geografia/periodo | Unidad/universo | Fecha consulta | Limitacion |
|---|---|---|---|---|---|---|---|
| F-001 |  |  | oficial |  |  | AAAA-MM-DD |  |
""",
    "pestel": u"""| Factor | Cambio observado | Evidencia | Probabilidad | Horizonte | Impacto en el modelo | Indicador temprano |
|---|---|---|---|---|---|---|
| Politico |  |  |  |  |  |  |
| Economico |  |  |  |  |  |  |
| Social |  |  |  |  |  |  |
| Tecnologico |  |  |  |  |  |  |
| Ecologico |  |  |  |  |  |  |
| Legal |  |  |  |  |  |  |
""",
    "mercado-tam-sam-som": u"""**Metodo descendente (top-down)**

$$\\text{TAM} = U \\times p \\times q \\times \\bar{P}$$

**Metodo ascendente (bottom-up)**

$$\\text{SOM} = N_{alcanzables} \\times t_{contacto} \\times t_{cierre} \\times \\bar{T}_{anual}$$

| Magnitud | Valor | Metodo | Fuente o supuesto | Etiqueta |
|---|---:|---|---|---|
| TAM |  | top-down |  | ESTIMACION |
| SAM |  | filtros |  | ESTIMACION |
| SOM (ano 1) |  | bottom-up + capacidad |  | ESTIMACION |
""",
    "unit-economics": u"""$$\\text{Punto de equilibrio} = \\frac{CF}{p - cv}
\\qquad
\\text{LTV} \\approx \\frac{ARPU \\times m_c}{\\text{churn}_m}
\\qquad
\\text{Payback} = \\frac{CAC}{ARPU \\times m_c}$$

| Metrica | Valor | Formula usada | Supuesto critico | Etiqueta |
|---|---:|---|---|---|
| Margen de contribucion |  |  |  |  |
| Punto de equilibrio |  |  |  |  |
| CAC |  |  |  |  |
| LTV |  |  |  |  |
| Payback (meses) |  |  |  |  |
| Runway (meses) |  |  |  |  |
""",
    "competencia": u"""| Competidor / alternativa | Tipo | Propuesta | Precio estimado | Fortaleza | Debilidad | Evidencia | Reaccion probable |
|---|---|---|---|---|---|---|---|
| No hacer nada | no consumo | mantiene el proceso actual | coste oculto | inercia | no resuelve | entrevistas |  |
|  | directa |  |  |  |  |  |  |
""",
    "rubrica-decision": u"""| Criterio | Peso | Nota 0-5 | Puntos | Evidencia aportada |
|---|---:|---:|---:|---|
| Tendencia y momento | 8 |  |  |  |
| Problema y JTBD | 10 |  |  |  |
| Demanda y pago | 12 |  |  |  |
| Mercado TAM/SAM/SOM | 8 |  |  |  |
| Propuesta y producto | 8 |  |  |  |
| Unit economics | 12 |  |  |  |
| Go-to-market | 8 |  |  |  |
| Competencia y defensa | 6 |  |  |  |
| Operacion y equipo | 8 |  |  |  |
| Legal, etica y seguridad | 8 |  |  |  |
| Finanzas y liquidez | 8 |  |  |  |
| Riesgos y opcionalidad | 4 |  |  |  |
| **Total** | **100** |  |  |  |

**Vetos aplicables:** _ninguno o listar (ilegalidad, dano inaceptable, imposibilidad
tecnica, contribucion estructuralmente negativa, caja insuficiente, riesgo no mitigable)._

**Decision:** _GO condicionado (75-100) / PIVOT (55-74) / STOP (0-54) / ESPERAR_
""",
    "legal": u"""> **Recordatorio:** esta seccion es una checklist de trabajo, no asesoramiento juridico.
> Confirma cada punto con la autoridad competente y con profesionales habilitados.

| ID | Ambito | Capa | Obligacion aplicable | Autoridad | Aplicabilidad | Coste/plazo | Estado |
|---|---|---|---|---|---|---|---|
| L-001 | Forma juridica | Estado |  |  | por confirmar |  | por analizar |
| L-002 | Fiscal | Estado |  |  | por confirmar |  | por analizar |
| L-003 | Seguridad Social | Estado |  |  | por confirmar |  | por analizar |
| L-004 | Licencia de actividad | CCAA/local |  |  | por confirmar |  | por analizar |
| L-005 | Consumo y contratacion | UE/Estado |  |  | por confirmar |  | por analizar |
| L-006 | Proteccion de datos | UE/Estado |  |  | por confirmar |  | por analizar |
| L-007 | Producto o servicio | UE |  |  | por confirmar |  | por analizar |
| L-008 | Propiedad industrial | UE/Estado |  |  | por confirmar |  | por analizar |
| L-009 | Laboral y PRL | Estado |  |  | por confirmar |  | por analizar |
| L-010 | Medioambiente | CCAA/local |  |  | por confirmar |  | por analizar |
""",
    "riesgos": u"""| ID | Causa - evento - consecuencia | Categoria | Prob. 1-5 | Impacto 1-5 | Exposicion | Indicador temprano | Mitigacion | Contingencia |
|---|---|---|---:|---:|---:|---|---|---|
| R-001 |  |  |  |  |  |  |  |  |
""",
    "cuadro-mando": u"""| KPI | Definicion y formula | Fuente | Frecuencia | Responsable | Segmentacion | Umbral (a calibrar) |
|---|---|---|---|---|---|---|
|  |  |  |  |  |  |  |
""",
    "costes-requerimientos": u"""| Partida | Tipo | Minimo | Maximo | Momento de pago | Fuente u oferta | Obligatoria | Etiqueta |
|---|---|---:|---:|---|---|---|---|
| Constitucion y asesoria | OPEX |  |  |  |  | si |  |
| Licencias y homologacion | OPEX/CAPEX |  |  |  |  |  |  |
| Equipos e instalacion | CAPEX |  |  |  |  |  |  |
| Existencias y depositos | Circulante |  |  |  |  |  |  |
| Personal y ramp-up | OPEX |  |  |  |  |  |  |
| Marketing de lanzamiento | OPEX |  |  |  |  |  |  |
| Contingencia razonada | Reserva |  |  |  |  |  |  |
| **Total y caja maxima** |  |  |  |  |  |  |  |
""",
    "ingresos": u"""| Palanca | Adverso | Base | Favorable | Fuente del supuesto |
|---|---:|---:|---:|---|
| Volumen |  |  |  |  |
| Precio neto |  |  |  |  |
| Conversion |  |  |  |  |
| Repeticion |  |  |  |  |
| **Ingresos ano 1** |  |  |  |  |
""",
    "plan-accion": u"""```mermaid
gantt
    title Hoja de ruta de validacion
    dateFormat  YYYY-MM-DD
    axisFormat  %m/%y
    section Validacion
    Entrevistas y fuentes      :a1, 2026-01-01, 30d
    Prueba de pago             :a2, after a1, 30d
    section Escala limitada
    Segunda cohorte            :b1, after a2, 30d
```

| Tramo | Objetivo | Entregables verificables | Puerta de decision |
|---|---|---|---|
| Dias 0-30 |  |  |  |
| Dias 31-60 |  |  |  |
| Dias 61-90 |  |  |  |
| Meses 4-12 |  |  |  |
""",
    "fuentes": u"""_Agrupa por tema, con enlace visible, fecha de consulta y limitacion de uso._

### Estadistica oficial y demanda

- [INE](https://www.ine.es/) — consultado AAAA-MM-DD — _que aporta y su limitacion._

### Normativa

- [BOE](https://www.boe.es/) / [EUR-Lex](https://eur-lex.europa.eu/) — version consolidada y fecha.

**Nota:** el contenido de las fuentes ha sido parafraseado para cumplir las
restricciones de licencia.
""",
    "anexos": u"""### A. Glosario

| Sigla o termino | Definicion operativa |
|---|---|
|  |  |

### B. Control de versiones

| Version | Fecha | Cambio | Responsable | Proxima revision |
|---|---|---|---|---|
| 1.0 |  | Edicion inicial |  |  |
""",
}


def _andamiaje(clave):
    return ANDAMIAJES.get(clave, ANDAMIAJE_GENERICO)


def construir_scaffold(cfg):
    secciones = cfg.secciones()
    partes = [
        PLANTILLA_CABECERA.format(
            titulo=u"Analisis de tendencia y viabilidad: %s" % cfg.tema,
            tema=cfg.tema,
            publico=cfg.get("publico_etiqueta"),
            tono=cfg.get("tono_etiqueta"),
            profundidad=cfg.get("profundidad_etiqueta"),
            palabras=cfg.palabras_objetivo,
            paginas=cfg.paginas_objetivo,
            geografia=cfg.get("geografia"),
            fecha=cfg.get("fecha_corte"),
            autor=cfg.get("autor"),
        )
    ]
    for idx, sec in enumerate(secciones, 1):
        partes.append(
            PLANTILLA_SECCION.format(
                numero=idx,
                titulo=sec["titulo"],
                clave=sec["clave"],
                palabras=sec["palabras"],
                paginas=sec["paginas"],
                guia=sec["guia"],
                exige=", ".join(sec["exige"]),
                andamiaje=_andamiaje(sec["clave"]),
            )
        )
    return "\n".join(partes).rstrip() + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="plan_informe.py",
        description="Planifica un informe de tendencia, validacion y viabilidad de negocio.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--tema", required=True, help="Tendencia o modelo de negocio a analizar.")
    p.add_argument(
        "--publico",
        default="emprendedor",
        choices=sorted(PUBLICOS),
        help="Publico objetivo del informe.",
    )
    p.add_argument(
        "--tono", default="neutral-tecnico", choices=sorted(TONOS), help="Tono de redaccion."
    )
    p.add_argument(
        "--profundidad",
        default="estandar",
        choices=sorted(PROFUNDIDADES, key=lambda k: PROFUNDIDADES[k]["nivel"]),
        help="Nivel de profundidad del analisis.",
    )
    grupo = p.add_mutually_exclusive_group()
    grupo.add_argument("--palabras", type=int, help="Extension objetivo en palabras.")
    grupo.add_argument("--paginas", type=float, help="Extension objetivo en paginas A4 de PDF.")
    p.add_argument(
        "--palabras-por-pagina",
        type=int,
        default=cfgmod.PALABRAS_POR_PAGINA_A4,
        help="Palabras por pagina A4 para la conversion (defecto %d)." % cfgmod.PALABRAS_POR_PAGINA_A4,
    )
    p.add_argument("--geografia", default="Espana / Union Europea", help="Ambito geografico.")
    p.add_argument("--formatos", default="md,epub", help="Formatos de salida: md,epub,html,pdf.")
    p.add_argument(
        "--matematicas", default="mathml", choices=list(cfgmod.MODOS_MATEMATICAS),
        help="Modo de render de las formulas LaTeX en EPUB.",
    )
    p.add_argument(
        "--mermaid", default="auto", choices=list(cfgmod.MODOS_MERMAID),
        help="Modo de render de los diagramas Mermaid.",
    )
    p.add_argument(
        "--figuras", default="auto", choices=list(cfgmod.MODOS_FIGURA),
        help="Formato de las figuras incrustadas: auto, svg o png.",
    )
    p.add_argument("--autor", default=None, help="Autoria declarada del informe.")
    p.add_argument("--fecha-corte", default=None, help="Fecha de corte editorial (AAAA-MM-DD).")
    p.add_argument("--idea", default=None, help="ID de idea del banco (para iteraciones).")
    p.add_argument("--notas", default=None, help="Notas o restricciones adicionales.")
    p.add_argument("--salida", default=None, help="Carpeta de salida del informe.")
    p.add_argument("--forzar", action="store_true", help="Sobrescribe el andamiaje existente.")

    args = p.parse_args(argv)

    try:
        cfg = construir_config(
            tema=args.tema,
            publico=args.publico,
            tono=args.tono,
            profundidad=args.profundidad,
            palabras=args.palabras,
            paginas=args.paginas,
            palabras_por_pagina=args.palabras_por_pagina,
            geografia=args.geografia,
            formatos=[f.strip() for f in args.formatos.split(",") if f.strip()],
            matematicas=args.matematicas,
            mermaid=args.mermaid,
            figuras=args.figuras,
            autor=args.autor
            or "Analisis generado con asistencia de IA; requiere revision humana",
            fecha_corte=args.fecha_corte,
            idea_id=args.idea,
            notas=args.notas,
        )
    except ConfigError as exc:
        p.error(str(exc))
        return 2

    carpeta = args.salida or os.path.join("informes", cfg.get("slug"))
    if not os.path.isdir(carpeta):
        os.makedirs(carpeta)

    ruta_cfg = os.path.join(carpeta, "informe.config.json")
    cfg.guardar(ruta_cfg)

    ruta_md = os.path.join(carpeta, "informe.md")
    if os.path.exists(ruta_md) and not args.forzar:
        print("AVISO: %s ya existe; no se sobrescribe (usa --forzar)." % ruta_md)
    else:
        with open(ruta_md, "w", encoding="utf-8") as fh:
            fh.write(construir_scaffold(cfg))

    secciones = cfg.secciones()
    exig = cfg.exigencias()
    perfil = PROFUNDIDADES[cfg.profundidad]

    print("=" * 74)
    print("PLAN DEL INFORME")
    print("=" * 74)
    print("Tema             : %s" % cfg.tema)
    print("Publico          : %s" % cfg.get("publico_etiqueta"))
    print("   prioriza      : %s" % PUBLICOS[cfg.get("publico")]["prioriza"])
    print("   evita         : %s" % PUBLICOS[cfg.get("publico")]["evita"])
    print("Tono             : %s" % cfg.get("tono_etiqueta"))
    print("   guia          : %s" % TONOS[cfg.get("tono")]["guia"])
    print("Profundidad      : %s (nivel %d)" % (cfg.get("profundidad_etiqueta"), cfg.nivel))
    print("   investigacion : %s" % perfil["investigacion"])
    print(
        "Extension        : %d palabras objetivo (~%s paginas A4 a %d palabras/pagina)"
        % (cfg.palabras_objetivo, cfg.paginas_objetivo, cfg.get("palabras_por_pagina"))
    )
    print("   tolerancia    : %d - %d palabras" % (exig["palabras_min"], exig["palabras_max"]))
    print("Minimos          : %d fuentes, %d diagramas, %d formulas"
          % (exig["min_fuentes"], exig["min_diagramas"], exig["min_formulas"]))
    print("Formatos         : %s" % ", ".join(cfg.get("formatos")))
    print("Geografia        : %s" % cfg.get("geografia"))
    print("Carpeta          : %s" % carpeta)
    print("-" * 74)
    print("%-3s %-52s %8s %7s" % ("#", "SECCION", "PALABRAS", "PAG.A4"))
    print("-" * 74)
    for idx, sec in enumerate(secciones, 1):
        print("%-3d %-52s %8d %7s" % (idx, sec["titulo"][:52], sec["palabras"], sec["paginas"]))
    print("-" * 74)
    print("%-56s %8d %7s" % ("TOTAL", sum(s["palabras"] for s in secciones),
                             palabras_a_paginas(sum(s["palabras"] for s in secciones),
                                                cfg.get("palabras_por_pagina"))))
    print("=" * 74)
    print("Ficheros: %s | %s" % (ruta_md, ruta_cfg))
    print()
    print("SIGUIENTES PASOS PARA EL AGENTE")
    print("  1. Investiga con las fuentes de referencias/fuentes.md y, si hay MCP de")
    print("     navegador, con referencias/investigacion-web.md. Registra cada consulta.")
    print("  2. Rellena cada seccion respetando su presupuesto de palabras y su EXIGE,")
    print("     cambiando ESTADO: PENDIENTE por ESTADO: REDACTADA.")
    print("  3. Anade diagramas Mermaid y formulas LaTeX segun referencias/.")
    print("  4. Verifica: python3 scripts/verificar.py --informe %s" % ruta_md)
    print("  5. Publica:  python3 scripts/publicar.py --informe %s" % ruta_md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
