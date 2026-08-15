# Rúbrica 0-100, vetos y decisión

La puntuación **no sustituye el juicio**: ordena la evidencia y hace explícito el
desacuerdo. Un veto prevalece sobre cualquier puntuación alta.

## 1. Criterios y pesos

| Criterio | Peso | Nota 0-1 | Nota 3 | Nota 5 | Evidencia mínima para ≥3 |
|---|---:|---|---|---|---|
| Tendencia y momento | 8 | ruido o caída | señales consistentes | cambio persistente con causa | 3 tipos de señal y serie comparable |
| Problema y JTBD | 10 | hipotético | repetido | urgente y costoso | entrevistas conductuales + alternativa observada |
| Demanda y pago | 12 | interés verbal | piloto o señal de pago | repetición y contratos | acción con coste; preferible pago real |
| Mercado TAM/SAM/SOM | 8 | titular de prensa | doble método parcial | reconciliado y limitado por capacidad | top-down y bottom-up documentados |
| Propuesta y producto | 8 | vaga | resultado inicial | superior y repetible | experimento con criterio previo |
| Unit economics | 12 | contribución negativa | plausible y sensibilizada | positiva por cohortes | costes completos, CAC y retención |
| Go-to-market | 8 | canal supuesto | embudo inicial | canal repetible | conversión por etapa y ciclo |
| Competencia y defensa | 6 | ignorada | diferenciación | ventaja defendible | matriz y reacción analizadas |
| Operación y equipo | 8 | brecha crítica | plan viable | entrega probada | capacidad, proveedores, roles, calidad |
| Legal, ética y seguridad | 8 | bloqueo | ruta y presupuesto | cumplimiento integrado | registro revisado por competente si es material |
| Finanzas y liquidez | 8 | caja inviable | financiación plausible | runway y hitos robustos | modelo integrado y escenario adverso |
| Riesgos y opcionalidad | 4 | exposición ruinosa | mitigación | aprendizaje con límites | registro, sensibilidad y premortem |
| **Total** | **100** | | | | |

Conversión: `puntos = peso × nota / 5`. Redondea a un decimal y muestra la tabla
completa en el informe, no solo el total.

## 2. Escala de evidencia

| Nota | Significado |
|---|---|
| 0 | la evidencia contradice el criterio o no existe en un aspecto crítico |
| 1 | opinión o anécdota |
| 2 | investigación secundaria, o intención declarada sin conducta |
| 3 | prueba primaria limitada y modelo trazable |
| 4 | varios experimentos o cohortes con resultados consistentes |
| 5 | evidencia repetida a escala relevante que ha superado un estrés |

Aplica **penalización de incertidumbre** si los datos están obsoletos o no son
comparables. Registra quién evalúa y cualquier desacuerdo.

## 3. Vetos

Cualquier veto produce **STOP** hasta que se resuelva, aunque el total sea alto:

- actividad ilegal, o licencia esencial sin ruta viable;
- daño grave o inaceptable a personas, derechos o medio ambiente;
- imposibilidad técnica de un requisito crítico;
- propiedad intelectual o dato esencial sin derecho de uso;
- contribución estructuralmente negativa sin palanca demostrable;
- la caja se agota antes del siguiente hito y no hay financiación plausible;
- riesgo existencial no asegurable ni mitigable;
- fraude, tergiversación o conflicto de interés no corregido;
- dependencia única cuyo fallo destruye el negocio sin contingencia.

Declara explícitamente **«no hay vetos abiertos»** cuando sea el caso.

## 4. Umbrales de decisión

| Puntuación | Decisión | Significado |
|---|---|---|
| 75-100 | **GO condicionado** | aprobar solo los recursos hasta la siguiente puerta, con condiciones escritas |
| 55-74 | **PIVOT / VALIDAR** | cambiar segmento, oferta, precio, canal o alcance y fijar experimento y fecha |
| 0-54 | **STOP / ARCHIVAR** | cerrar compromisos, cumplir obligaciones y conservar el aprendizaje |
| cualquiera | **ESPERAR / VIGILAR** | depende de una señal externa; define indicador, responsable y fecha |

Calibra los umbrales por sector, madurez y tolerancia al riesgo, y dilo. Si la
evidencia crítica es insuficiente, decide **PIVOT** aunque el total supere 75.

## 5. Puertas de decisión (stage-gate)

| Puerta | Pregunta | Evidencia de salida |
|---|---|---|
| G0 encaje estratégico | ¿merece investigarse? | tesis, límites éticos |
| G1 problema | ¿es real y accesible? | entrevistas y conducta |
| G2 solución y pago | ¿hay resultado y pago? | prototipo, preventa o piloto |
| G3 economía y canal | ¿unidad y adquisición viables? | cohortes, CAC, margen |
| G4 operación y cumplimiento | ¿entrega segura y lícita? | controles, licencias, capacidad |
| G5 escala | ¿crece sin degradar? | retención, calidad, caja |
| G6 cartera | ¿seguir invirtiendo? | VAN, opciones, estrategia |

Cada puerta produce un **memo de decisión** con presupuesto máximo hasta la
siguiente, hipótesis crítica y fecha. No muevas los umbrales después de ver el
resultado sin dejar constancia.

## 6. Plantilla del memo de decisión

```text
DECISIÓN / ID / FECHA / PUERTA:
Recomendación: GO | PIVOT | STOP | ESPERAR
Decisor / autores / revisor independiente:

1. Decisión exacta y recursos solicitados
2. Tesis: segmento + problema + oferta + canal + geografía + modelo
3. Hechos (DATO) y fuentes
4. Supuestos y estimaciones
5. Inferencias y explicaciones rivales
6. Evidencia a favor y en contra
7. Puntuación 0-100, notas y vetos
8. Economía: contribución, CAC, LTV, payback, caja, punto de equilibrio
9. Legal, ética y seguridad; condiciones previas
10. Escenario adverso y daño máximo
11. Opciones consideradas, incluida no actuar
12. Presupuesto hasta la próxima puerta y criterios de salida
13. Hipótesis que más cambiaría la decisión
14. Fecha de revisión y criterios de abandono
15. Decisión final, condiciones y disensos
```
