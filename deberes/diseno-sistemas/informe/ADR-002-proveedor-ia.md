# ADR-002 · El proveedor de IA queda detrás del puerto `LLMClient`, con fallback determinista

- **Estado:** propuesto
- **Fecha:** 2026-12-05
- **Relacionado:** [ADR-001](../../../docs/ARQUITECTURA_MICROSERVICIOS_API_FIRST.md) (monolito modular para Pedidos y Flota) · [Análisis del escenario B](ANALISIS_ESCENARIO_B.md)

## Contexto
El proveedor de IA sube su precio 3×. El agente de despacho usa el LLM solo para **elegir** qué pedidos intentar (`LLMPlanner`); el solver calcula el recorrido y el validador determinista (`validator.py`) decide si la propuesta es válida. Una persona aprueba cada viaje (nivel 1).

Hechos medidos:
- El laboratorio de decisión no modela el LLM: el ahorro de +1.032 USD/mes (escenario normal, nivel 1, `make autonomia`) no depende de él.
- Una propuesta usa unas 2 llamadas y ~1.000 tokens de entrada y 108 de salida (`demo/demo_escenario_b.py`, contexto de 5 pedidos). Con precios **SUPUESTOS**, el 3× cuesta ~6 USD/mes.
- `ToolCallsLLMAdapter` conecta un proveedor con otro formato de API sin tocar `base/agent`.
- Si el modelo inventa códigos o no admite herramientas, el agente usa el `RulePlanner` (demostrado).

## Decisión
1. En producción, `LP_PLANNER=rule` (planificador por reglas con Strategy). El LLM queda como opción.
2. Todo proveedor de IA entra por el puerto `LLMClient` mediante un Adapter; el agente no conoce proveedores.
3. Ningún cambio de proveedor sin pasar un conjunto de evaluación (30 contextos con respuesta esperada) y comparar la tasa de aceptación `llm` vs `rule`.
4. Durante un cambio de proveedor se mantiene el nivel 1 de autonomía.

## Alternativas descartadas
| Alternativa | Por qué se descarta |
|---|---|
| Pagar el 3× sin plan | Barato hoy, pero deja la dependencia sin control ante la próxima subida |
| Cambiar ya de proveedor | El adaptador es barato, pero sin evaluación no se sabe si el modelo nuevo es igual de bueno |
| Pasarela multi-proveedor externa | Otro tercero con acceso a datos de clientes; no aísla el prompt |
| Modelo abierto en servidor propio | Costo fijo de GPU y operación muy superior a ~6 USD/mes para ~15 propuestas/día |

## Consecuencias
**Positivas**
- Cambiar de proveedor cuesta un adaptador de ~50 líneas y su prueba.
- Un fallo del modelo (alucinación, caída, sin herramientas) nunca detiene el despacho: entra el fallback.
- El costo de la IA deja de ser una variable de negocio.

**Negativas**
- El prompt (`SYSTEM`, descripciones de `TOOLS`) y la evaluación siguen atados a cada modelo: el Adapter no los aísla.
- Hay que mantener el conjunto de evaluación.
- `server.py` instancia `AnthropicClient` directamente: para cambiar de proveedor en el servidor hay que tocar esa raíz de composición (no el agente).

## Disparadores para revisar esta decisión
- El costo de la IA supera el **5 %** del ahorro mensual del sistema.
- El origen `llm` muestra al menos **5 puntos** más de tasa de aceptación que `rule` durante 30 días.
- Los contextos reales superan los 100 pedidos por propuesta (el costo crece con el contexto).

## Qué no se verificó
Ningún proveedor real (las pruebas usan clientes falsos); precios por token (**SUPUESTO**); cumplimiento LOPDP de un proveedor nuevo.
