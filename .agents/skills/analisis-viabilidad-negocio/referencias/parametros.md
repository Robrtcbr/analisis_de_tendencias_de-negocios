# Parámetros y datos que hay que medir

Destilado operativo del informe base del repositorio. Úsalo para saber **qué
medir**, **con qué fórmula** y **qué evidencia mínima** exige cada afirmación.

## 1. Las doce dimensiones y su pregunta decisiva

| Dimensión | Pregunta decisiva | Evidencia prioritaria | Métricas |
|---|---|---|---|
| Tendencia | ¿Crece, se acelera y persiste por una causa plausible? | series comparables, cambio normativo, adopción | YoY, CAGR, aceleración, volatilidad, share of search |
| Problema | ¿Es frecuente, costoso, urgente y mal resuelto? | entrevistas conductuales, datos operativos | frecuencia, coste del problema, severidad |
| Demanda | ¿Quién paga, cuánto y cuándo? | preventas, pilotos pagados, contratos | conversión, ARPU, disposición a pagar, repetición |
| Mercado | ¿Hay espacio alcanzable, no solo un TAM grande? | registros, gasto, población objetivo | TAM, SAM, SOM, cuota, HHI |
| Economía | ¿Cada venta crea contribución positiva y caja suficiente? | facturas, campañas, cohortes | margen, CAC, LTV, payback, churn, burn, runway |
| Ejecución | ¿Puede entregarse con calidad y continuidad? | pruebas operativas, SLA, capacidad | lead time, defectos, OTIF, utilización |
| Regulación | ¿Es lícito y cumplible en plazo y presupuesto? | textos consolidados, autoridad competente | permisos, coste y plazo de cumplimiento |
| Equipo | ¿Existen competencias, gobernanza y dedicación? | historial, matriz de capacidades | cobertura de roles, rotación |
| Riesgo | ¿Qué hipótesis puede destruir el caso? | sensibilidad, escenarios, premortem | exposición, probabilidad, impacto |
| Competencia | ¿Por qué nosotros y por qué ahora? | benchmarking, reseñas, patentes | cuota, switching cost, concentración |
| Financiación | ¿Llega la caja hasta el siguiente hito? | modelo integrado, ofertas reales | necesidad, DSCR, dilución |
| Ética | ¿El valor depende de dañar o engañar? | análisis de impacto | vetos aplicados |

## 2. Naturaleza de cada cifra

Etiqueta **siempre**. Una cifra sin etiqueta ni procedencia es falsa precisión.

| Etiqueta | Significado | Tratamiento |
|---|---|---|
| `DATO` | observación con fuente identificable | conservar fuente, fecha, unidad y límites |
| `SUPUESTO` | valor adoptado sin observación suficiente | justificar, dar rango y validar pronto |
| `ESTIMACIÓN` | resultado calculado de datos y supuestos | mostrar fórmula, rango y sensibilidad |
| `INFERENCIA` | interpretación razonada | explicar mecanismo y alternativa |

## 3. Moda, tendencia, ciclo o cambio estructural

| Fenómeno | Duración | Motor | Respuesta |
|---|---|---|---|
| Moda | breve | atención e imitación | opciones reversibles, inventario mínimo |
| Tendencia | varios periodos | preferencia persistente | validar segmento, capacidad gradual |
| Ciclo | recurrente | economía o estación | gestionar capacidad y caja |
| Cambio estructural | prolongado | regulación, demografía, coste tecnológico | rediseño de modelo |
| Ruido | puntual | error o evento aislado | verificar antes de reaccionar |

Señales **adelantadas**: búsquedas, consultas comerciales, proyectos normativos,
inversión, patentes, ofertas de empleo, coste de componentes.
**Coincidentes**: ventas, transacciones, uso, nuevos entrantes, precios.
**Rezagadas**: estadística anual, cuentas depositadas, supervivencia empresarial.

## 4. Fórmulas de tendencia y estructura

| Concepto | Fórmula | Aviso |
|---|---|---|
| Crecimiento interanual | `YoY_t = (X_t / X_(t-12) - 1) × 100` | usar el mismo periodo del año |
| CAGR | `(X_final / X_inicial)^(1/n) - 1` | oculta la volatilidad intermedia |
| Aceleración | `A_t = g_t - g_(t-1)` | en puntos porcentuales, no en % |
| Volatilidad | desviación estándar de `g_t` | declarar ventana y frecuencia |
| Cuota | `Ventas_i / Ventas_mercado` | misma base y mercado relevante |
| HHI | `10.000 × Σ s_i²` con `s_i` en proporción | describe, no dictamina competencia |
| Share of search | `T_t / Σ términos comparables_t` | relativo al conjunto elegido |
| Índice compuesto | `ICT_t = Σ (w_j × z_jt)`, `Σw_j = 1` | publicar pesos y hacer sensibilidad |

Tratamientos obligatorios: **normalizar** por habitante/hogar/empresa cuando el
universo cambia; comparar **el mismo periodo** del año o usar series
desestacionalizadas; **deflactar** con `Valor real = nominal × (Índice_base / Índice_t)`;
avisar de **rupturas metodológicas** (CNAE/NACE, COICOP, HS/CN, años base); y no
confundir correlación con causalidad.

## 5. Mercado

```
TAM = Universo × penetración aplicable × consumo anual × precio medio
SAM = TAM × % geografía servida × % segmento elegible × % compatibilidad
SOM = cuentas alcanzables × tasa de contacto × tasa de cierre × ticket anual
```

Reconcilia top-down y bottom-up. Si difieren más de 2-3 veces, revisa definición,
canal, precio mayorista o minorista, impuestos, empresas frente a establecimientos,
stock frente a flujo, doble conteo y geografía. Presenta **rango**, no promedio.

Demanda **observada** (ya hay gasto), **latente** (barrera de precio o
conocimiento) y **creada** (requiere educación). La latente no cuenta como
ingreso hasta demostrar activación y pago.

## 6. Clientela

- B2C: frecuencia del problema, solución actual, disparador, presupuesto, canal,
  riesgo percibido, recurrencia, coste de servir.
- B2B: sector y tamaño, proceso, urgencia y **buying center** (usuario, champion,
  decisor económico, compras, legal/seguridad/IT, bloqueador, beneficiario).
- JTBD: «Cuando [situación], quiero [progreso], para [resultado], pese a [barreras]».
- El número de empresas **no** es el número de cuentas comprables: depura grupos,
  sedes, autonomía presupuestaria y contratos vigentes.

Tamaño muestral para una proporción: `n0 = z² p(1-p) / e²`, con población finita
`n = n0 / (1 + (n0-1)/N)` y ajuste `n_contactar = n × DEFF / tasa_respuesta`.
En muestras de conveniencia **no** afirmes representatividad.

Sesgos a vigilar: cobertura, selección, no respuesta, supervivencia, recuerdo,
deseabilidad social, orden, redacción, incentivo, canal e idioma.

## 7. Economía unitaria

| Métrica | Fórmula | Aviso |
|---|---|---|
| Margen bruto | `(Ingresos netos - coste de ventas) / ingresos netos` | declarar qué incluye el coste |
| Contribución | `Ingresos netos - costes variables atribuibles` | soporte y cloud suelen ser semivariables |
| Punto de equilibrio | `Costes fijos / contribución unitaria` | comprobar contra capacidad |
| CAC | `gasto atribuible de ventas y marketing / nuevos clientes` | versión *fully loaded* con salarios |
| ARPU | `ingreso recurrente / clientes activos medios` | definir política de pausados |
| Churn anual | `1 - (1 - churn_mensual)^12` | no multiplicar por 12 |
| NRR | `(inicio - bajas - contracción + expansión) / inicio` | separar logos de ingresos |
| LTV | `ARPU × margen % / churn mensual` | supone churn y margen constantes |
| Payback | `CAC / contribución mensual` | ajustar por ramp-up |
| Runway | `caja libre / net burn` | con burn variable, calcular en el modelo |
| CCC | `DIO + DSO - DPO` | crecer puede consumir caja |
| DSCR | `flujo disponible / servicio de deuda` | la definición contractual manda |
| VAN | `Σ CF_t / (1+r)^t` | coherencia nominal-nominal o real-real |
| TIR | tasa que hace `VAN = 0` | múltiples soluciones y sesgo de escala |

Ingresos netos = precio anunciado − descuentos − devoluciones − comisiones −
impagos. El IVA no es ingreso, pero **sí** afecta a la caja.

## 8. Comercialización y marketing

- Embudo con criterio de entrada y salida por etapa, propietario y fecha.
- `Velocidad de pipeline = oportunidades × win rate × ticket / ciclo de venta`.
- `Forecast ponderado = Σ (valor × probabilidad calibrada)`; calibrar con histórico.
- Distinguir **ROAS** (`ingreso atribuido / gasto`) de beneficio incremental.
- La atribución reparte crédito, **no** demuestra causalidad: usa holdouts o geo-tests.

## 9. Competencia

Universo: directa, indirecta, sustitutos, **no consumo** y construcción interna.
Cinco fuerzas con evidencia y efecto sobre el margen. Grupos estratégicos en ejes
que expliquen decisiones. Distingue lo observado de lo inferido y **no presentes
estimaciones de ventas ajenas como hechos**.

## 10. Operaciones y riesgo

Capacidad, lead time, OTIF, defectos, soporte, inventario y cobro. Proveedores
críticos con plan de salida. Ciberseguridad y continuidad con **RTO** y **RPO**
probados. Registro de riesgos con indicador temprano, mitigación y contingencia.
Sensibilidad `%Δ salida / %Δ entrada` y premortem antes de comprometer capital.

## 11. Errores que invalidan un informe

Confundir Google Trends con volumen o ingresos; elegir el periodo que favorece la
narrativa; mezclar nominal y real; TAM enorme con SOM sin capacidad; contar
usuarios, empresas y establecimientos como equivalentes; preguntar intención sin
compromiso; LTV infinito desde un churn inestable; CAC sin salarios; ayudas como
caja segura; beneficio sin capital circulante; escenario adverso cosmético; y
mover el umbral después de ver el resultado.
