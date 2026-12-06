# Mapa de patrones · LOGISTPULSE

Los seis patrones rodean al agente sin modificar `base/agent`. La composición está solo en `lp_patterns/compose.py`. GitHub dibuja este diagrama automáticamente.

```mermaid
flowchart LR
    subgraph Canales["Canales (HTTP, CLI, chat)"]
        CMD["Command<br/>PlanCommand · ApproveCommand · RejectCommand<br/>CommandBus con historial"]
    end

    subgraph Agente["base/agent (no se modifica)"]
        AG["DispatchAgent"]
        VAL["Validador determinista"]
        FB["RulePlanner (fallback)"]
    end

    STR["Strategy<br/>PolicyPlanner: PriorityFirst · ClosestFirst · ValueDensity<br/>LP_STRATEGY"]
    ADP["Adapter<br/>ToolCallsLLMAdapter (proveedor de IA)<br/>LabOrderAdapter (DTO del lab)"]
    LLM[("Proveedor de IA<br/>A o B")]
    DEC["Decorator<br/>AuditedActuator → RetryingActuator → actuador"]
    OBS["Observer<br/>EventBus → MetricsObserver · ApproverNotifier"]
    TPL["Template Method<br/>ProposalRenderer → Markdown · Plain"]

    CMD --> AG
    STR -- "elige pedidos" --> AG
    ADP -- "puerto LLMClient" --> AG
    LLM --> ADP
    AG --> VAL
    VAL -- "rechaza" --> FB
    AG -- "aprobado: ejecuta" --> DEC
    AG -- "eventos de auditoría" --> OBS
    OBS -- "notifica al aprobador" --> TPL
```

## Dónde caería cada patrón en la cadena

| Etapa | Patrón | Pregunta que defendemos |
|---|---|---|
| 1 · Smart inventory | Observer | Qué se pierde si el aviso de stock bajo pasa a ser un mensaje en cola (orden, duplicados, atomicidad) |
| 2 · Pedidos | Template Method | A partir de cuántas etapas vale el esqueleto validar → ejecutar → auditar |
| 3 · Reposición | Strategy | A partir de cuántas políticas supera a un `if/elif` |
| 4 · Packing | Decorator | Qué cambia en la auditoría si se invierte el orden de las capas |
| 5 · Delivery | Command + Adapter | Por qué una aprobación ejecutada se compensa y no se deshace; qué pasa si el proveedor de IA cambia (escenario B) |
