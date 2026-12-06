"""Pruebas de la demo del escenario B. Se corren aparte para no alterar las 14 pruebas base:
    cd deberes/diseno-sistemas && python3 -m pytest demo -q
"""
from demo_escenario_b import correr, costo_por_propuesta


def test_proveedor_b_propone_por_el_adapter_sin_tocar_el_agente():
    r = correr("bueno")
    assert r.origen == "llm" and not r.fallback and r.pedidos


def test_codigo_inventado_lo_frena_el_validador_y_entra_el_fallback():
    r = correr("alucina")
    assert r.origen == "fallback" and r.fallback
    assert "LP-INVENTADO-99" not in r.pedidos


def test_proveedor_sin_herramientas_cae_al_fallback():
    r = correr("sin_herramientas")
    assert r.origen == "fallback" and r.llamadas == 1


def test_costo_escala_lineal_con_el_precio():
    r = correr("bueno")
    assert abs(costo_por_propuesta(r, 3) - 3 * costo_por_propuesta(r, 1)) < 1e-12
