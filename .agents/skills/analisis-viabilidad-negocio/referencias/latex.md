# Catálogo de fórmulas LaTeX

Todas las expresiones de este catálogo están probadas con el conversor de la
skill y producen MathML válido. Escríbelas en bloque con `$$...$$` y en línea con
`$...$`.

**Regla para el dinero:** escribe `1.200 EUR` o `1.200 €`. Nunca `$1.200`, porque
el dólar delimita matemáticas. El conversor ignora los `$...$` que solo contienen
cifras y separadores, pero no fuerces la heurística.

Acompaña cada fórmula de: definición de variables, unidad, y una frase de
interpretación. Una fórmula sin interpretación no aporta nada al lector.

## 1. Tendencia

Crecimiento interanual:

$$\mathrm{YoY}_t = \left(\frac{X_t}{X_{t-12}} - 1\right) \times 100$$

Tasa compuesta anual:

$$\mathrm{CAGR} = \left(\frac{X_{final}}{X_{inicial}}\right)^{1/n} - 1$$

Aceleración (en puntos porcentuales) y volatilidad:

$$A_t = g_t - g_{t-1} \qquad \sigma_g = \sqrt{\frac{1}{N-1}\sum_{t=1}^{N}(g_t - \bar{g})^2}$$

Deflactar a precios constantes:

$$X^{real}_t = X^{nominal}_t \times \frac{I_{base}}{I_t}$$

Índice compuesto de tendencia con pesos normalizados:

$$\mathrm{ICT}_t = \sum_{j=1}^{k} w_j z_{jt}, \qquad \sum_{j=1}^{k} w_j = 1$$

Share of search, relativo al conjunto elegido:

$$\mathrm{SoS}_t = \frac{T_t}{\sum_{i=1}^{m} T_{it}}$$

## 2. Mercado

$$\mathrm{TAM} = U \times p \times q \times \bar{P}$$

$$\mathrm{SAM} = \mathrm{TAM} \times p_{geo} \times p_{elegible} \times p_{compatible}$$

$$\mathrm{SOM} = N_{alcanzables} \times t_{contacto} \times t_{oportunidad} \times t_{cierre} \times \bar{T}_{anual}$$

Concentración (Herfindahl-Hirschman), con cuotas en proporción:

$$\mathrm{HHI} = 10\,000 \times \sum_{i=1}^{N} s_i^{2}$$

Comercio electrónico:

$$\mathrm{Ingresos} = \text{sesiones} \times c_{conversion} \times \bar{T}_{pedido}$$

## 3. Clientela y muestreo

Tamaño muestral para una proporción y ajuste por población finita:

$$n_0 = \frac{z^2\, p(1-p)}{e^2} \qquad n = \frac{n_0}{1 + \dfrac{n_0 - 1}{N}}$$

Ajuste por diseño y no respuesta:

$$n_{contactar} = \frac{n \times \mathrm{DEFF}}{t_{respuesta}}$$

Retención de una cohorte:

$$R_c(m) = \frac{\text{activos de la cohorte en } m}{\text{altas iniciales de la cohorte}}$$

## 4. Precio

Elasticidad precio de la demanda:

$$E_p = \frac{\%\Delta Q}{\%\Delta P}$$

Precio neto realmente cobrado:

$$P_{neto} = P_{lista} - D_{descuentos} - D_{devoluciones} - C_{comisiones} - I_{impagos}$$

## 5. Economía unitaria

Margen de contribución unitario y punto de equilibrio:

$$m_u = P_{neto} - c_v \qquad Q^* = \frac{CF}{m_u} \qquad V^* = \frac{CF}{m_u / P_{neto}}$$

Coste de adquisición y valor del cliente:

$$\mathrm{CAC} = \frac{G_{ventas} + G_{marketing}}{N_{nuevos}} \qquad \mathrm{LTV} \approx \frac{\mathrm{ARPU} \times m_c}{\mathrm{churn}_m}$$

Versión por cohortes, más honesta cuando el churn no es constante:

$$\mathrm{LTV} = \sum_{t=1}^{T} \frac{I_t \, m_t \, S_t - c_{servicio,t}}{(1+r)^t}$$

Recuperación de la inversión comercial:

$$\mathrm{Payback} = \frac{\mathrm{CAC}}{\mathrm{ARPU} \times m_c}$$

Churn anual a partir del mensual (no se multiplica por doce):

$$\mathrm{churn}_a = 1 - (1 - \mathrm{churn}_m)^{12}$$

Retención neta de ingresos:

$$\mathrm{NRR} = \frac{\mathrm{MRR}_{inicial} - B - C + E}{\mathrm{MRR}_{inicial}}$$

## 6. Caja y financiación

Ciclo de conversión de caja:

$$\mathrm{CCC} = \mathrm{DIO} + \mathrm{DSO} - \mathrm{DPO}$$

$$\mathrm{DSO} = \frac{\text{clientes medios}}{\text{ventas a credito}} \times 365$$

Consumo de caja y autonomía:

$$\text{burn}_{neto} = S_{operativas} - E_{operativas} \qquad \mathrm{Runway} = \frac{\text{caja libre}}{\text{burn}_{neto}}$$

Necesidad de financiación:

$$F = \max_t \left(-\mathrm{Caja}_t\right) + R_{colchon} + C_{transaccion} - \mathrm{Caja}_0$$

Cobertura del servicio de la deuda:

$$\mathrm{DSCR} = \frac{\text{flujo disponible}}{\text{servicio de deuda}}$$

Valor actual neto y dilución:

$$\mathrm{VAN} = \sum_{t=0}^{n} \frac{CF_t}{(1+r)^t} \qquad \text{participacion} = \frac{\text{inversion}}{V_{post}}$$

La **TIR** es la tasa que cumple:

$$\sum_{t=0}^{n} \frac{CF_t}{(1+\mathrm{TIR})^t} = 0$$

Avisos: puede haber varias soluciones si el flujo cambia de signo, presupone
reinversión implícita y ordena mal proyectos de tamaño distinto. Preséntala junto
al VAN, al plazo de recuperación y a la sensibilidad, nunca sola.

## 7. Comercialización

$$\text{Velocidad de pipeline} = \frac{N_{oportunidades} \times w_{cierre} \times \bar{T}}{\text{ciclo de venta}}$$

$$\text{Forecast ponderado} = \sum_{i=1}^{n} V_i \, p_i$$

$$\mathrm{ROAS} = \frac{\text{ingreso atribuido}}{\text{gasto publicitario}}$$

El ROAS no es beneficio: incorpora margen, devoluciones y efecto incremental.

## 8. Riesgo

Exposición y sensibilidad:

$$\text{Exposicion} = P_{probabilidad} \times I_{impacto} \qquad S = \frac{\%\Delta \text{salida}}{\%\Delta \text{entrada}}$$

Caso definido por tramos:

$$\text{Decision} = \begin{cases} \mathrm{GO} & p \ge 75 \\ \mathrm{PIVOT} & 55 \le p < 75 \\ \mathrm{STOP} & p < 55 \end{cases}$$

## 9. Sintaxis soportada

| Construcción | Ejemplo |
|---|---|
| Fracciones | `\frac{a}{b}`, `\dfrac{a}{b}` |
| Potencias y subíndices | `x^{2}`, `X_{final}`, `s_i^2` |
| Raíces | `\sqrt{x}`, `\sqrt[3]{x}` |
| Sumatorios e integrales con límites | `\sum_{t=0}^{n}`, `\prod`, `\int` |
| Delimitadores escalables | `\left( \right)`, `\left[ \right]` |
| Texto y estilos | `\text{churn}`, `\mathrm{CAGR}`, `\mathbf{v}` |
| Griegas | `\alpha`, `\sigma`, `\Delta` |
| Relaciones y operadores | `\le`, `\ge`, `\ne`, `\approx`, `\times`, `\cdot`, `\pm` |
| Acentos | `\bar{g}`, `\hat{y}`, `\overline{x}` |
| Espaciado | `\,`, `\;`, `\quad`, `\qquad` |
| Entornos | `cases`, `matrix`, `pmatrix`, `bmatrix`, `aligned` |
| Símbolos | `\infty`, `\partial`, `\%`, `\in`, `\to`, `\Rightarrow` |

Cualquier macro no reconocida se emite como texto y `verificar.py` lo avisa: el
EPUB nunca queda roto, pero conviene reescribir la fórmula con el repertorio
anterior.
