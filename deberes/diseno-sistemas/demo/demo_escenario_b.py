"""Demo · Escenario B: el proveedor de IA sube el precio 3x.

Muestra tres cosas sin tocar base/agent:
  1. Un «proveedor B» con API estilo tool_calls se conecta al agente con ToolCallsLLMAdapter.
  2. Si el proveedor inventa códigos o no admite herramientas, el validador lo frena y entra el fallback por reglas.
  3. Cuánto texto se envía al modelo por propuesta, y su costo con precios SUPUESTOS a x1, x3 y x10.

Ejecutar desde la raíz del repo:
    python3 deberes/diseno-sistemas/demo/demo_escenario_b.py
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))                                  # lp_patterns
sys.path.insert(0, str(HERE.parent.parent.parent / "base" / "agent"))  # lpagent

from lpagent.agent import DispatchAgent  # noqa: E402
from lpagent.audit import Audit, MemorySink  # noqa: E402
from lpagent.baseline import BaselineSolver, DryRunActuator, FixtureData  # noqa: E402
from lpagent.planner import LLMPlanner  # noqa: E402
from lp_patterns.adapter import ToolCallsLLMAdapter  # noqa: E402

# SUPUESTOS de costo: el laboratorio no trae precios de IA.
PRECIO_ENTRADA_USD_MTOK = 3.0
PRECIO_SALIDA_USD_MTOK = 15.0
PROPUESTAS_POR_DIA = 15  # ~13,6 aprobaciones/día en `make autonomia` (nivel 1, escenario normal)
CARACTERES_POR_TOKEN = 4

COMPORTAMIENTOS = ("bueno", "alucina", "sin_herramientas")


@dataclass
class Resultado:
    comportamiento: str
    origen: str | None
    pedidos: list[str]
    fallback: bool
    llamadas: int
    tokens_entrada: int
    tokens_salida: int


def proveedor_b(contador: dict, comportamiento: str = "bueno"):
    """Simula un proveedor con API estilo tool_calls (distinta del formato del agente)."""
    def call(messages, tools):
        contador["llamadas"] += 1
        contador["chars_in"] += len(json.dumps(messages, ensure_ascii=False)) + len(json.dumps(tools, ensure_ascii=False))
        if comportamiento == "sin_herramientas":
            out = {"message": {"content": "Sugiero despachar los pedidos más urgentes.", "tool_calls": None}}
        else:
            tool_msgs = [m for m in messages if m["role"] == "tool"]
            if not tool_msgs:
                out = {"message": {"content": None, "tool_calls": [
                    {"id": "c1", "function": {"name": "list_orders", "arguments": "{}"}},
                    {"id": "c2", "function": {"name": "list_robots", "arguments": "{}"}}]}}
            else:
                datos: dict = {}
                for m in tool_msgs:
                    datos.update(json.loads(m["content"]))
                robot = next(r["code"] for r in datos["robots"] if r["status"] == "IDLE")
                top = [o["code"] for o in sorted(datos["orders"], key=lambda o: -o["priority"])[:2]]
                if comportamiento == "alucina":
                    top = ["LP-INVENTADO-99"]
                out = {"message": {"content": None, "tool_calls": [
                    {"id": "c3", "function": {"name": "propose_trip", "arguments": json.dumps(
                        {"robot_code": robot, "order_codes": top, "rationale": "los dos pedidos de mayor prioridad"})}}]}}
        contador["chars_out"] += len(json.dumps(out, ensure_ascii=False))
        return out
    return call


def correr(comportamiento: str) -> Resultado:
    contador = {"llamadas": 0, "chars_in": 0, "chars_out": 0}
    sink = MemorySink()
    planner = LLMPlanner(ToolCallsLLMAdapter(proveedor_b(contador, comportamiento)), BaselineSolver(), max_steps=3)
    agent = DispatchAgent(FixtureData(), BaselineSolver(), DryRunActuator(), Audit(sink), planner)
    p, _ = agent.plan()
    return Resultado(
        comportamiento=comportamiento,
        origen=p.source if p else None,
        pedidos=list(p.order_codes) if p else [],
        fallback=any(e["kind"] == "fallback_used" for e in sink.events),
        llamadas=contador["llamadas"],
        tokens_entrada=contador["chars_in"] // CARACTERES_POR_TOKEN,
        tokens_salida=contador["chars_out"] // CARACTERES_POR_TOKEN,
    )


def costo_por_propuesta(r: Resultado, factor: float = 1.0) -> float:
    base = r.tokens_entrada * PRECIO_ENTRADA_USD_MTOK / 1e6 + r.tokens_salida * PRECIO_SALIDA_USD_MTOK / 1e6
    return base * factor


def main() -> None:
    resultados = [correr(c) for c in COMPORTAMIENTOS]
    for r in resultados:
        print(f"\n== Proveedor B · {r.comportamiento} ==")
        print(f"propuesta: {r.pedidos} · origen={r.origen} · fallback={'sí' if r.fallback else 'no'}")
        print(f"llamadas al modelo: {r.llamadas} · tokens aprox. entrada={r.tokens_entrada} salida={r.tokens_salida}")
    bueno = resultados[0]
    print("\nCosto con precios SUPUESTOS (caso «bueno»):")
    for f in (1, 3, 10):
        c = costo_por_propuesta(bueno, f)
        print(f"  precio x{f}: USD {c:.4f}/propuesta · USD {c * PROPUESTAS_POR_DIA * 30:.2f}/mes")


if __name__ == "__main__":
    main()
