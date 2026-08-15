"""Configuracion, extension, publico, tono y plano de secciones del informe.

Este modulo centraliza TODA la parametrizacion de la skill:

* tema (tendencia o modelo de negocio)
* publico objetivo
* tono
* nivel de profundidad
* extension en palabras o en paginas A4 de PDF
* formatos de salida y opciones de render (Mermaid, LaTeX)

No depende de nada externo a la biblioteca estandar.
"""

from __future__ import annotations

import json
import os
import re
import unicodedata
from datetime import date

# --------------------------------------------------------------------------
# Constantes de conversion extension <-> paginas A4
# --------------------------------------------------------------------------

# Palabras por pagina A4 en PDF. Referencia editorial habitual para cuerpo de
# texto a 11 pt, interlineado 1,15 y margenes de 2,5 cm, contando que el
# informe mezcla parrafos con tablas, formulas y diagramas.
PALABRAS_POR_PAGINA_A4 = 550

# Margen de tolerancia aceptado al verificar la extension final.
TOLERANCIA_EXTENSION = 0.12

# --------------------------------------------------------------------------
# Catalogos de parametros
# --------------------------------------------------------------------------

PUBLICOS = {
    "inversor": {
        "etiqueta": "Inversor / comite de inversion",
        "prioriza": "tesis, tamano de mercado, unit economics, riesgo, retorno y salida",
        "evita": "detalle operativo menor y jerga interna",
        "densidad_cifras": "alta",
    },
    "emprendedor": {
        "etiqueta": "Persona emprendedora o equipo fundador",
        "prioriza": "validacion, siguientes experimentos, costes reales y caja",
        "evita": "abstraccion sin accion y teoria sin plantilla",
        "densidad_cifras": "media-alta",
    },
    "directivo": {
        "etiqueta": "Direccion general o comite de estrategia",
        "prioriza": "encaje estrategico, cartera, capacidades y decision de asignacion",
        "evita": "detalle de implementacion tecnica",
        "densidad_cifras": "media",
    },
    "banco": {
        "etiqueta": "Entidad financiera o analista de riesgo de credito",
        "prioriza": "capacidad de pago, garantias, escenarios adversos y cobertura",
        "evita": "optimismo sin soporte y proyecciones sin sensibilidad",
        "densidad_cifras": "alta",
    },
    "administracion": {
        "etiqueta": "Administracion publica o entidad que concede ayudas",
        "prioriza": "elegibilidad, impacto, efecto incentivador y cumplimiento",
        "evita": "afirmaciones comerciales no verificables",
        "densidad_cifras": "media",
    },
    "academico": {
        "etiqueta": "Ambito academico o investigador",
        "prioriza": "metodologia, fuentes, limitaciones y reproducibilidad",
        "evita": "conclusiones sin evidencia y datos sin trazabilidad",
        "densidad_cifras": "media-alta",
    },
    "general": {
        "etiqueta": "Publico general no especialista",
        "prioriza": "claridad, ejemplos y explicacion de conceptos",
        "evita": "jerga sin definir y formulas sin interpretacion",
        "densidad_cifras": "baja-media",
    },
}

TONOS = {
    "neutral-tecnico": {
        "etiqueta": "Neutral y tecnico",
        "guia": "Frases declarativas, precision terminologica, sin adjetivacion comercial.",
    },
    "ejecutivo-directo": {
        "etiqueta": "Ejecutivo y directo",
        "guia": "Conclusion primero, frases cortas, cada parrafo termina en implicacion o accion.",
    },
    "divulgativo": {
        "etiqueta": "Divulgativo",
        "guia": "Explica cada concepto al introducirlo, usa analogias sobrias, evita jerga.",
    },
    "academico": {
        "etiqueta": "Academico",
        "guia": "Estructura formal, cautela en las inferencias, limitaciones explicitas.",
    },
    "comercial-sobrio": {
        "etiqueta": "Comercial sobrio",
        "guia": "Orientado a oportunidad pero sin exageracion; toda ventaja va con evidencia.",
    },
    "critico-esceptico": {
        "etiqueta": "Critico y esceptico",
        "guia": "Prioriza refutar la tesis, expone hipotesis fragiles y coste de equivocarse.",
    },
}

PROFUNDIDADES = {
    "express": {
        "nivel": 1,
        "etiqueta": "Express (cribado rapido)",
        "palabras_sugeridas": 2500,
        "min_fuentes": 6,
        "min_diagramas": 2,
        "min_formulas": 4,
        "investigacion": "Solo fuentes oficiales de cabecera y una comprobacion de senal digital.",
    },
    "estandar": {
        "nivel": 2,
        "etiqueta": "Estandar (prefactibilidad)",
        "palabras_sugeridas": 7000,
        "min_fuentes": 12,
        "min_diagramas": 4,
        "min_formulas": 8,
        "investigacion": "Triangulacion minima de tres tipos de senal y revision de competencia.",
    },
    "profundo": {
        "nivel": 3,
        "etiqueta": "Profundo (business case)",
        "palabras_sugeridas": 14000,
        "min_fuentes": 20,
        "min_diagramas": 6,
        "min_formulas": 12,
        "investigacion": "Triangulacion completa, benchmarking, marco legal y escenarios.",
    },
    "exhaustivo": {
        "nivel": 4,
        "etiqueta": "Exhaustivo (due diligence)",
        "palabras_sugeridas": 22000,
        "min_fuentes": 30,
        "min_diagramas": 8,
        "min_formulas": 16,
        "investigacion": "Todo lo anterior mas anexos, plantillas, diccionario de KPIs y auditoria de fuentes.",
    },
}

FORMATOS_VALIDOS = ("md", "epub", "pdf", "html")

MODOS_MATEMATICAS = ("mathml", "svg", "verbatim")
MODOS_MERMAID = ("auto", "local", "remoto", "off")

# Formato de las figuras incrustadas. "auto" elige SVG cuando se ve bien y
# rasteriza a PNG cuando el SVG perderia texto (etiquetas de las flechas).
MODOS_FIGURA = ("auto", "svg", "png")

# --------------------------------------------------------------------------
# Plano de secciones
# --------------------------------------------------------------------------
# peso  -> reparto relativo de palabras
# nivel -> profundidad minima en la que aparece la seccion
# clave -> identificador estable usado por verificar.py

PLANO_SECCIONES = [
    {
        "clave": "resumen-ejecutivo",
        "titulo": "Resumen ejecutivo",
        "nivel": 1,
        "peso": 6,
        "exige": ["veredicto", "puntuacion", "riesgo-principal"],
        "guia": "Veredicto, tesis en una frase, 5 parametros decisivos, puntuacion y decision.",
    },
    {
        "clave": "alcance-metodo",
        "titulo": "Alcance, metodo y lenguaje de evidencia",
        "nivel": 2,
        "peso": 4,
        "exige": ["dato-supuesto-estimacion-inferencia"],
        "guia": "Que cubre y que no, etiquetado DATO/SUPUESTO/ESTIMACION/INFERENCIA y limitaciones.",
    },
    {
        "clave": "definicion-tendencia",
        "titulo": "Definicion de la tendencia o modelo de negocio",
        "nivel": 1,
        "peso": 5,
        "exige": ["definicion-operativa", "mecanismo-causal"],
        "guia": "Definicion operativa, geografia, unidad, horizonte, mecanismo causal y explicacion rival.",
    },
    {
        "clave": "protocolo-fuentes",
        "titulo": "Protocolo de investigacion y fuentes consultadas",
        "nivel": 2,
        "peso": 4,
        "exige": ["tabla-fuentes", "fecha-consulta"],
        "guia": "Tabla de fuentes con consulta, fecha, geografia, unidad, licencia y limitacion.",
    },
    {
        "clave": "pestel",
        "titulo": "Analisis PESTEL del entorno",
        "nivel": 2,
        "peso": 5,
        "exige": ["tabla", "diagrama"],
        "guia": "Seis factores con probabilidad, horizonte, exposicion, indicador temprano y respuesta.",
    },
    {
        "clave": "analisis-tendencia",
        "titulo": "Analisis cuantitativo de la tendencia",
        "nivel": 1,
        "peso": 7,
        "exige": ["formula", "senales-trianguladas"],
        "guia": "YoY, CAGR, aceleracion, volatilidad, share of search e indice compuesto; moda vs estructural.",
    },
    {
        "clave": "mercado-tam-sam-som",
        "titulo": "Demanda y tamano de mercado (TAM, SAM, SOM)",
        "nivel": 1,
        "peso": 7,
        "exige": ["formula", "top-down", "bottom-up"],
        "guia": "Doble metodo, reconciliacion, rango y limitacion por capacidad real.",
    },
    {
        "clave": "clientela",
        "titulo": "Clientela potencial, segmentacion y JTBD",
        "nivel": 1,
        "peso": 7,
        "exige": ["tabla-segmentos", "jtbd"],
        "guia": "Segmentos accionables, buying center, JTBD, evidencia primaria y sesgos.",
    },
    {
        "clave": "producto-propuesta",
        "titulo": "Producto, propuesta de valor, MVP y validacion",
        "nivel": 1,
        "peso": 6,
        "exige": ["propuesta-valor", "escalera-validacion"],
        "guia": "Propuesta verificable, escalera de validacion e hipotesis falsables con umbral.",
    },
    {
        "clave": "precio",
        "titulo": "Precio y disposicion a pagar",
        "nivel": 2,
        "peso": 4,
        "exige": ["metodo-pricing"],
        "guia": "Coste, competencia, valor y WTP; metrica de precio y precio neto real.",
    },
    {
        "clave": "ingresos",
        "titulo": "Estimacion de ingresos y escenarios",
        "nivel": 1,
        "peso": 6,
        "exige": ["tabla-escenarios", "formula"],
        "guia": "Motor de ingresos, escenario base/adverso/favorable coherentes y supuestos visibles.",
    },
    {
        "clave": "costes-requerimientos",
        "titulo": "Costes iniciales, CAPEX, OPEX y requerimientos",
        "nivel": 1,
        "peso": 6,
        "exige": ["tabla-presupuesto", "capital-circulante"],
        "guia": "Presupuesto por partida con rango, contingencia razonada y requisitos no monetarios.",
    },
    {
        "clave": "unit-economics",
        "titulo": "Unit economics y metricas financieras",
        "nivel": 1,
        "peso": 8,
        "exige": ["formula", "punto-equilibrio", "cac-ltv"],
        "guia": "Margen, contribucion, break-even, CAC, LTV, payback, burn, runway, VAN y TIR con avisos.",
    },
    {
        "clave": "comercializacion",
        "titulo": "Comercializacion, canales y embudo",
        "nivel": 1,
        "peso": 5,
        "exige": ["tabla-canales", "embudo"],
        "guia": "Eleccion de canal, embudo con criterios por etapa y forecast ponderado.",
    },
    {
        "clave": "marketing",
        "titulo": "Marketing, adquisicion y atribucion",
        "nivel": 2,
        "peso": 5,
        "exige": ["tabla-canales-marketing", "atribucion"],
        "guia": "SEO, SEM, social, email, partners y offline con metricas e incrementalidad.",
    },
    {
        "clave": "competencia",
        "titulo": "Analisis de la competencia, fortalezas y debilidades",
        "nivel": 1,
        "peso": 7,
        "exige": ["cinco-fuerzas", "matriz-fortalezas-debilidades", "diagrama"],
        "guia": "Directa, indirecta, sustitutos y no consumo; cinco fuerzas, grupos y respuesta etica.",
    },
    {
        "clave": "operaciones",
        "titulo": "Operaciones, equipo, tecnologia y resiliencia",
        "nivel": 2,
        "peso": 5,
        "exige": ["tabla-operaciones"],
        "guia": "Capacidad, proveedores, calidad, ciberseguridad, continuidad y RTO/RPO.",
    },
    {
        "clave": "riesgos",
        "titulo": "Riesgos, sensibilidad y premortem",
        "nivel": 1,
        "peso": 5,
        "exige": ["registro-riesgos", "sensibilidad"],
        "guia": "Registro con indicador y mitigacion, tornado de sensibilidad y premortem.",
    },
    {
        "clave": "legal",
        "titulo": "Requisitos legales, normativa y cumplimiento",
        "nivel": 1,
        "peso": 7,
        "exige": ["checklist-legal", "aviso-no-asesoramiento"],
        "guia": "Capas UE/Estado/CCAA/local/destino, forma juridica, fiscal, laboral, datos, producto y PI.",
    },
    {
        "clave": "financiacion",
        "titulo": "Financiacion y estructura de capital",
        "nivel": 2,
        "peso": 4,
        "exige": ["tabla-financiacion"],
        "guia": "Orden de financiacion, necesidad calculada, deuda, ayudas y dilucion.",
    },
    {
        "clave": "expansion",
        "titulo": "Opciones de expansion e internacionalizacion",
        "nivel": 2,
        "peso": 4,
        "exige": ["matriz-expansion"],
        "guia": "Geografia, producto, canal y segmento con metrica de puerta y riesgo.",
    },
    {
        "clave": "innovacion",
        "titulo": "Innovacion, investigacion y propiedad industrial",
        "nivel": 2,
        "peso": 4,
        "exige": ["oslo-frascati", "patentes"],
        "guia": "Oslo y Frascati, paisaje de patentes, TRL, cartera y contabilidad de innovacion.",
    },
    {
        "clave": "sostenibilidad",
        "titulo": "Sostenibilidad, impacto y etica",
        "nivel": 3,
        "peso": 3,
        "exige": ["doble-materialidad"],
        "guia": "Doble materialidad, ciclo de vida, alegaciones verificables y veto etico.",
    },
    {
        "clave": "errores-comunes",
        "titulo": "Errores comunes y senales de alerta",
        "nivel": 2,
        "peso": 3,
        "exige": ["lista-errores"],
        "guia": "Errores de investigacion, mercado, producto, finanzas y gobierno aplicados al caso.",
    },
    {
        "clave": "rubrica-decision",
        "titulo": "Rubrica 0-100, vetos y decision Go/Pivot/Stop",
        "nivel": 1,
        "peso": 6,
        "exige": ["tabla-rubrica", "puntuacion", "vetos", "decision"],
        "guia": "Puntuar los 12 criterios con evidencia, aplicar vetos y declarar decision con condiciones.",
    },
    {
        "clave": "cuadro-mando",
        "titulo": "Cuadro de mando, KPIs y cadencia",
        "nivel": 2,
        "peso": 4,
        "exige": ["tabla-kpis"],
        "guia": "KPI con definicion, formula, fuente, frecuencia, responsable y umbral a calibrar.",
    },
    {
        "clave": "plan-accion",
        "titulo": "Plan de 30, 60 y 90 dias y hoja de ruta a 12 meses",
        "nivel": 1,
        "peso": 5,
        "exige": ["hitos", "diagrama"],
        "guia": "Entregables verificables por tramo, presupuesto por puerta y criterios de salida.",
    },
    {
        "clave": "conclusiones",
        "titulo": "Conclusiones y proximos pasos",
        "nivel": 1,
        "peso": 4,
        "exige": ["decision", "siguiente-hito"],
        "guia": "Sintesis honesta, que falta por probar y compromiso minimo siguiente.",
    },
    {
        "clave": "fuentes",
        "titulo": "Fuentes, bibliografia y nota de licencias",
        "nivel": 1,
        "peso": 3,
        "exige": ["enlaces", "nota-licencias"],
        "guia": "Fuentes agrupadas por tema con enlace visible, fecha y limitacion de uso.",
    },
    {
        "clave": "anexos",
        "titulo": "Anexos: plantillas, glosario y control de versiones",
        "nivel": 4,
        "peso": 4,
        "exige": ["glosario", "control-versiones"],
        "guia": "Plantillas copiables, glosario de siglas y tabla de versiones con proxima revision.",
    },
]


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------


def slug(texto, maximo=60):
    """Convierte un texto en un slug ASCII seguro para nombres de fichero."""
    normal = unicodedata.normalize("NFKD", str(texto))
    ascii_txt = normal.encode("ascii", "ignore").decode("ascii").lower()
    ascii_txt = re.sub(r"[^a-z0-9]+", "-", ascii_txt).strip("-")
    ascii_txt = re.sub(r"-{2,}", "-", ascii_txt)
    if not ascii_txt:
        ascii_txt = "informe"
    return ascii_txt[:maximo].strip("-")


def palabras_a_paginas(palabras, ppp=PALABRAS_POR_PAGINA_A4):
    if ppp <= 0:
        ppp = PALABRAS_POR_PAGINA_A4
    return round(float(palabras) / float(ppp), 1)


def paginas_a_palabras(paginas, ppp=PALABRAS_POR_PAGINA_A4):
    if ppp <= 0:
        ppp = PALABRAS_POR_PAGINA_A4
    return int(round(float(paginas) * float(ppp)))


def contar_palabras(texto):
    """Cuenta palabras del cuerpo del informe.

    Excluye bloques de codigo/Mermaid, delimitadores de tabla y marcas de
    sintaxis para que la cifra se aproxime a lo que veria un lector.
    """
    if not texto:
        return 0
    limpio = re.sub(r"```.*?```", " ", texto, flags=re.S)
    limpio = re.sub(r"~~~.*?~~~", " ", limpio, flags=re.S)
    limpio = re.sub(r"<!--.*?-->", " ", limpio, flags=re.S)
    limpio = re.sub(r"^\s*\|[\s:|-]+\|\s*$", " ", limpio, flags=re.M)
    limpio = re.sub(r"\$\$?[^$]*\$\$?", " formula ", limpio)
    limpio = re.sub(r"[|>#*_`~\[\]()]+", " ", limpio)
    palabras = re.findall(r"[0-9A-Za-zÁÉÍÓÚÜÑáéíóúüñ%€$][0-9A-Za-zÁÉÍÓÚÜÑáéíóúüñ'’./%-]*", limpio)
    return len(palabras)


# --------------------------------------------------------------------------
# Configuracion
# --------------------------------------------------------------------------


class ConfigError(ValueError):
    """Error de configuracion legible para el agente."""


class Config(object):
    """Configuracion validada de un informe."""

    def __init__(self, datos):
        self.datos = datos

    # -- acceso comodo ---------------------------------------------------
    def __getitem__(self, clave):
        return self.datos[clave]

    def get(self, clave, defecto=None):
        return self.datos.get(clave, defecto)

    @property
    def tema(self):
        return self.datos["tema"]

    @property
    def profundidad(self):
        return self.datos["profundidad"]

    @property
    def nivel(self):
        return PROFUNDIDADES[self.profundidad]["nivel"]

    @property
    def palabras_objetivo(self):
        return int(self.datos["palabras_objetivo"])

    @property
    def paginas_objetivo(self):
        return float(self.datos["paginas_objetivo"])

    # -- secciones -------------------------------------------------------
    def secciones(self):
        """Secciones aplicables con su presupuesto de palabras."""
        activas = [s for s in PLANO_SECCIONES if s["nivel"] <= self.nivel]
        total_peso = sum(s["peso"] for s in activas) or 1
        objetivo = self.palabras_objetivo
        salida = []
        for sec in activas:
            copia = dict(sec)
            copia["palabras"] = int(round(objetivo * sec["peso"] / float(total_peso)))
            copia["paginas"] = palabras_a_paginas(
                copia["palabras"], self.datos["palabras_por_pagina"]
            )
            salida.append(copia)
        # Ajuste de redondeo sobre la seccion mas grande.
        desviacion = objetivo - sum(s["palabras"] for s in salida)
        if salida and desviacion:
            mayor = max(salida, key=lambda s: s["palabras"])
            mayor["palabras"] += desviacion
        return salida

    def exigencias(self):
        perfil = PROFUNDIDADES[self.profundidad]
        return {
            "min_fuentes": perfil["min_fuentes"],
            "min_diagramas": perfil["min_diagramas"],
            "min_formulas": perfil["min_formulas"],
            "palabras_min": int(self.palabras_objetivo * (1 - TOLERANCIA_EXTENSION)),
            "palabras_max": int(self.palabras_objetivo * (1 + TOLERANCIA_EXTENSION)),
        }

    def to_dict(self):
        return dict(self.datos)

    def guardar(self, ruta):
        carpeta = os.path.dirname(os.path.abspath(ruta))
        if carpeta and not os.path.isdir(carpeta):
            os.makedirs(carpeta)
        with open(ruta, "w", encoding="utf-8") as fh:
            json.dump(self.datos, fh, ensure_ascii=False, indent=2, sort_keys=True)
            fh.write("\n")
        return ruta


def _validar_opcion(valor, catalogo, nombre):
    if valor not in catalogo:
        raise ConfigError(
            "%s no valido: %r. Opciones: %s" % (nombre, valor, ", ".join(sorted(catalogo)))
        )
    return valor


def construir_config(
    tema,
    publico="emprendedor",
    tono="neutral-tecnico",
    profundidad="estandar",
    palabras=None,
    paginas=None,
    palabras_por_pagina=PALABRAS_POR_PAGINA_A4,
    geografia="Espana / Union Europea",
    formatos=("md", "epub"),
    matematicas="mathml",
    mermaid="auto",
    figuras="auto",
    idioma="es",
    autor="Analisis generado con asistencia de IA y revision humana pendiente",
    fecha_corte=None,
    idea_id=None,
    notas=None,
):
    """Valida los parametros y devuelve un objeto Config."""
    tema = (tema or "").strip()
    if not tema:
        raise ConfigError("Debes indicar --tema con la tendencia o el modelo de negocio.")

    _validar_opcion(publico, PUBLICOS, "publico")
    _validar_opcion(tono, TONOS, "tono")
    _validar_opcion(profundidad, PROFUNDIDADES, "profundidad")
    _validar_opcion(matematicas, dict.fromkeys(MODOS_MATEMATICAS), "matematicas")
    _validar_opcion(mermaid, dict.fromkeys(MODOS_MERMAID), "mermaid")
    _validar_opcion(figuras, dict.fromkeys(MODOS_FIGURA), "figuras")

    try:
        ppp = int(palabras_por_pagina)
    except (TypeError, ValueError):
        raise ConfigError("palabras-por-pagina debe ser un entero.")
    if ppp < 150 or ppp > 1200:
        raise ConfigError("palabras-por-pagina fuera de rango razonable (150-1200).")

    if palabras and paginas:
        raise ConfigError("Indica --palabras o --paginas, no ambos.")

    if paginas:
        try:
            paginas_f = float(paginas)
        except (TypeError, ValueError):
            raise ConfigError("--paginas debe ser numerico.")
        if paginas_f <= 0:
            raise ConfigError("--paginas debe ser mayor que cero.")
        palabras_obj = paginas_a_palabras(paginas_f, ppp)
        base_extension = "paginas"
    elif palabras:
        try:
            palabras_obj = int(palabras)
        except (TypeError, ValueError):
            raise ConfigError("--palabras debe ser un entero.")
        if palabras_obj <= 0:
            raise ConfigError("--palabras debe ser mayor que cero.")
        base_extension = "palabras"
    else:
        palabras_obj = PROFUNDIDADES[profundidad]["palabras_sugeridas"]
        base_extension = "profundidad"

    if palabras_obj < 600:
        raise ConfigError(
            "La extension minima util es 600 palabras (~%s paginas A4)."
            % palabras_a_paginas(600, ppp)
        )

    formatos_norm = []
    for fmt in formatos or ():
        fmt = str(fmt).strip().lower()
        if fmt and fmt not in formatos_norm:
            _validar_opcion(fmt, dict.fromkeys(FORMATOS_VALIDOS), "formato")
            formatos_norm.append(fmt)
    if not formatos_norm:
        formatos_norm = ["md", "epub"]
    if "md" not in formatos_norm:
        formatos_norm.insert(0, "md")

    datos = {
        "version_skill": "1.0.0",
        "tema": tema,
        "slug": slug(tema),
        "publico": publico,
        "publico_etiqueta": PUBLICOS[publico]["etiqueta"],
        "tono": tono,
        "tono_etiqueta": TONOS[tono]["etiqueta"],
        "profundidad": profundidad,
        "profundidad_etiqueta": PROFUNDIDADES[profundidad]["etiqueta"],
        "nivel": PROFUNDIDADES[profundidad]["nivel"],
        "palabras_objetivo": palabras_obj,
        "paginas_objetivo": palabras_a_paginas(palabras_obj, ppp),
        "palabras_por_pagina": ppp,
        "base_extension": base_extension,
        "geografia": geografia,
        "formatos": formatos_norm,
        "matematicas": matematicas,
        "mermaid": mermaid,
        "figuras": figuras,
        "idioma": idioma,
        "autor": autor,
        "fecha_corte": fecha_corte or date.today().isoformat(),
        "idea_id": idea_id,
        "notas": notas or "",
    }
    return Config(datos)


def cargar_config(ruta):
    if not os.path.isfile(ruta):
        raise ConfigError("No existe el fichero de configuracion: %s" % ruta)
    with open(ruta, "r", encoding="utf-8") as fh:
        datos = json.load(fh)
    if "tema" not in datos:
        raise ConfigError("Configuracion invalida: falta 'tema'.")
    datos.setdefault("palabras_por_pagina", PALABRAS_POR_PAGINA_A4)
    datos.setdefault("profundidad", "estandar")
    datos.setdefault("formatos", ["md", "epub"])
    datos.setdefault("matematicas", "mathml")
    datos.setdefault("mermaid", "auto")
    datos.setdefault("figuras", "auto")
    datos.setdefault("idioma", "es")
    datos.setdefault("palabras_objetivo", PROFUNDIDADES[datos["profundidad"]]["palabras_sugeridas"])
    datos.setdefault(
        "paginas_objetivo",
        palabras_a_paginas(datos["palabras_objetivo"], datos["palabras_por_pagina"]),
    )
    return Config(datos)
