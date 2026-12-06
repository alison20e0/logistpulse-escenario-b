# Análisis estratégico · Diseño de Sistemas (patrones) · Escenario B
Equipo: ______  ·  Integrantes: ______  ·  Máx. 4 páginas  ·  Estructura común: `docs/GUIA_EXPOSICION_Y_ANALISIS.md`

> **Escenario B · Cambio de proveedor de IA.** El proveedor sube el precio 3×. ¿Qué significa el costo de salida con el Adapter? ¿Qué NO queda aislado (prompts, evaluación)?
> Versión editable del informe: [Claude Doc](https://claude.ai/artifact/3KHXb6vkN7VmNMzAqQGFLq). Esta copia en Markdown es la que se versiona en el repositorio.

## 1. La decisión
**Decisión:** ante una subida de 3× del proveedor de IA no cambiamos de proveedor de forma reactiva. Dejamos el planificador por reglas (`LP_PLANNER=rule`) como modo de producción, mantenemos el LLM como opción detrás del Adapter y, antes de cualquier cambio de proveedor, construimos un conjunto de evaluación. Lo documentamos como [ADR-002](ADR-002-proveedor-ia.md).

**Por qué:** el precio de la IA no mueve los KPI de negocio. El laboratorio de decisión no modela el LLM: el ahorro del sistema (+1.032 USD/mes en el escenario normal, nivel 1, `make autonomia`) sale del solver, de la política de despacho y del validador determinista. Con nuestra medición, el LLM cuesta unos **6 USD/mes con el precio ya triplicado** (sección 3).

**Qué significa el costo de salida con el Adapter:** cambiar de proveedor es escribir un adaptador de unas 50 líneas (`ToolCallsLLMAdapter`) sin tocar `base/agent`. Pero el Adapter solo aísla el **formato** de la API. No aísla el prompt, el comportamiento del modelo ni su evaluación, y ese es el costo real de salida.

**KPI con que se mide:** despachos fallidos, SLA corporativo y tasa de aceptación de propuestas (`MetricsObserver.acceptance_rate`), comparando el origen `llm` con el origen `rule`/`fallback`.

## 2. Alternativas (mínimo 3, incluya «no hacer nada» y una opción de comprar/usar servicio externo)
Criterios: costo mensual, costo de salida (días-persona), efecto en fallidos/SLA y riesgo de seguridad o datos.

| Alternativa | Qué ganamos | Qué perdemos / riesgo | Criterio con el que se evalúa |
|---|---|---|---|
| **A1. No hacer nada:** pagar el 3× | Cero trabajo; el prompt y el comportamiento ya conocidos se mantienen | ~6 USD/mes (**SUPUESTO** de tokens); dependencia total del proveedor ante la próxima subida | Costo mensual: irrelevante frente a +1.032 USD/mes |
| **A2. Apagar el LLM:** `LP_PLANNER=rule` + Strategy (`PolicyPlanner`) | 0 USD; determinista y auditable; es la configuración por defecto del servidor | Se pierde la justificación en lenguaje natural y la flexibilidad ante pedidos raros | Fallidos/SLA: el lab no muestra pérdida, porque el LLM no está modelado |
| **A3. Cambiar de proveedor** con `ToolCallsLLMAdapter` | Precio más bajo; el agente y el validador no cambian | 1–2 días-persona de adaptador (**SUPUESTO**) + re-afinar el prompt + re-evaluar; enviar datos de clientes a un tercero nuevo (LOPDP) | Costo de salida: lo domina la evaluación, no el adaptador |
| **A4. Servicio externo:** pasarela multi-proveedor (router de LLM) | Cambiar de modelo por configuración; se negocia precio | Otro intermediario que ve los datos; latencia y otra factura; tampoco aísla el prompt | Riesgo de datos y dependencia doble |
| **A5. Modelo abierto en servidor propio** | Sin precio por token; los datos no salen | GPU, operación y soporte de herramientas variable; sobre-ingeniería para unas 15 propuestas/día | Costo fijo ≫ 6 USD/mes |

**Elegimos A2 como modo de producción, A1 como puente mientras se construye la evaluación y A3 solo cuando la evaluación muestre igual o mejor tasa de aceptación.**

## 3. Costos, beneficios y supuestos
**Costo de la IA con el precio triplicado: unos 6 USD/mes, menos del 1 % del ahorro del sistema.** Medimos el texto que el agente envía al modelo con un «proveedor B» simulado (`demo/demo_escenario_b.py`): 2 llamadas y unos 1.000 tokens de entrada y 108 de salida por propuesta.

| Precio | USD por propuesta | USD por mes (15 propuestas/día) |
|---|---|---|
| Actual (×1) | 0,0046 | 2,08 |
| Subida (×3) | 0,0139 | 6,23 |
| Peor caso (×10) | 0,0462 | 20,78 |

**SUPUESTOS:** precio base de 3 USD por millón de tokens de entrada y 15 de salida; 1 token ≈ 4 caracteres; 15 propuestas/día (13,6 aprobaciones/día en `make autonomia`, nivel 1, normal); contexto de 5 pedidos (fixture). Los tokens de entrada crecen con el número de pedidos listados: con 200 pedidos el costo sube unas 40 veces y llega a ~250 USD/mes con el 3×.
> **Dato que invertiría la conclusión:** pedidos por contexto y frecuencia de replanificación reales.

**Costo de cambio con y sin patrón**

| Pieza | Sin Adapter | Con Adapter |
|---|---|---|
| Formato de la API (mensajes, herramientas, respuestas) | Se toca `LLMPlanner` y sus pruebas | Un adaptador nuevo de ~50 líneas + 1 prueba; el agente no cambia |
| Prompt `SYSTEM` y descripciones de `TOOLS` | Se re-afina | **Se re-afina igual: no queda aislado** |
| Comportamiento (cuántas llamadas, si usa `check_trip`, si inventa códigos) | Se re-evalúa | **Se re-evalúa igual: no queda aislado** |
| Proveedor sin soporte de herramientas | Se reescribe el bucle | **El Adapter no lo resuelve:** el bucle depende de `tool_use`; hoy el fallback por reglas absorbe el fallo |
| Selección del cliente en `server.py` (`AnthropicClient` fijo) | Se edita | Se edita igual: la raíz de composición del servidor no es configurable para el LLM |

**Lo que NO queda aislado y cuánto cuesta (SUPUESTO):** re-afinar el prompt, 1 día-persona; armar 30 contextos de prueba con la respuesta esperada y comparar proveedores, 2–3 días-persona; revisar contrato y tratamiento de datos del proveedor nuevo (LOPDP), externo al equipo. Sin el conjunto de evaluación no hay forma de saber si el proveedor nuevo es igual de bueno; esa es la deuda técnica que hoy existe.

**Costo cognitivo:** el Adapter es el patrón más barato de entender (traducir un formato). La complejidad del cambio está en la evaluación, no en el código.

## 4. Riesgos, gobernanza y límites
El riesgo principal no es el precio: es cambiar a un modelo que se comporta distinto sin poder medirlo.

| Riesgo | Probabilidad / impacto | Dueño | Control existente en el sistema | Qué NO se verificó |
|---|---|---|---|---|
| El proveedor nuevo inventa códigos de pedido o robot | Media / bajo | Arquitecto (rol C) | `_validate_args` y el validador determinista rechazan; el agente usa el fallback por reglas (demostrado: «alucina» → origen `fallback`) | Con qué frecuencia ocurre con un modelo real |
| El proveedor nuevo no admite herramientas | Media / medio | Rol C | El planificador no propone y entra el fallback (demostrado: «sin_herramientas») | Un adaptador de modo JSON alternativo no existe |
| Propuestas peores pero válidas (pasan el validador) | Media / alto | Jefe de despacho (aprobador) | Nivel 1: una persona aprueba cada viaje; `MetricsObserver` mide la tasa de aceptación | No hay conjunto de evaluación ni comparación llm vs rule |
| Datos de clientes enviados a un tercero nuevo | Alta / alto | Gerencia + legal | Ninguno en el código | Contrato, residencia de datos y cumplimiento LOPDP del proveedor |
| Costo descontrolado por contextos grandes o bucles | Baja / medio | Rol E (métricas) | `max_steps=8` limita las llamadas por propuesta | No hay tope de gasto ni métrica de tokens |
| Observador defectuoso que afecta al agente | Baja / bajo | Rol B | `EventBus` aísla excepciones | Comportamiento con un broker real |
| `AnthropicClient` nunca probado contra la API real | — / medio | Rol C | Las pruebas usan un cliente falso | La integración real con cualquier proveedor |

**Qué es reversible:** cambiar de proveedor es reversible (es configuración más un adaptador). Una aprobación ya ejecutada no lo es: si un modelo nuevo produjo un mal viaje y fue aprobado, se corrige con una acción de compensación (Command), no se deshace. Por eso no subimos de nivel de autonomía durante el cambio de proveedor.

## 5. Recomendación y conexión con el Deber 3
- **Nivel de autonomía recomendado: 1.** El nivel 2 ahorra 0,29 horas-persona/día y 2 USD/día, pero sube los fallidos de 0,33 % a 0,50 % y, con flota reducida, baja el SLA corporativo de 91,5 % a 89,4 % (`make autonomia`). Con un modelo nuevo sin evaluar, la aprobación humana es el control que queda. **Condiciones para subir a nivel 2:** 30 días con el proveedor estable, tasa de aceptación ≥ 90 % y cero incidentes por propuestas inválidas.
- **Qué patrones valen su complejidad en este escenario:** Adapter sí (barato y es justo el punto de cambio). Observer sí: `MetricsObserver` da la métrica para comparar proveedores sin tocar el agente. Command sí: el historial muestra qué propuesta vino de qué origen. Strategy sí: es la alternativa A2. Decorator es neutral aquí. Template Method, con solo dos renderers, roza la sobre-ingeniería.
- **Qué cambia respecto de su recomendación del Deber 3:** [completar con lo que concluyeron en la revisión de literatura: qué recomendaron sobre autonomía, modelos y costos, y qué mantienen o cambian a la luz de que el costo del modelo resultó irrelevante frente al de la evaluación y la gobernanza].
- **Próximo paso concreto y medible (30 días):** construir 30 contextos de prueba con la respuesta esperada, medir la tasa de aceptación llm vs rule y añadir una métrica de tokens por propuesta al `MetricsObserver`.

## Evidencia de la demostración
Comandos: `make test-diseno` (14 pruebas en verde), `make autonomia`, `python3 deberes/diseno-sistemas/demo/demo_escenario_b.py` y `cd deberes/diseno-sistemas && python3 -m pytest demo -q` (4 pruebas de la demo). El parámetro que se cambia en vivo es el comportamiento del «proveedor B», conectado por `ToolCallsLLMAdapter` sin tocar `base/agent`.

| Caso | Resultado predicho | Resultado observado |
|---|---|---|
| Proveedor B correcto | Propuesta con origen `llm` | LP-DEMO01 y LP-DEMO05, origen `llm`, 2 llamadas |
| Proveedor B inventa un código | El validador rechaza y entra el fallback | Origen `fallback`, 5 pedidos por reglas, 3 llamadas |
| Proveedor B sin herramientas | El planificador no propone y entra el fallback | Origen `fallback`, 1 llamada |

## Declaración de uso de IA
Usamos Claude para leer el repositorio, redactar el borrador de este informe y escribir el script de la demostración. Verificamos a mano, ejecutando los comandos, las 14 pruebas, las cifras de `make autonomia` y la salida de la demo. No verificamos el comportamiento de ningún proveedor de IA real ni los precios por token, que están marcados como SUPUESTO. Cada integrante puede explicar y defender lo entregado.
