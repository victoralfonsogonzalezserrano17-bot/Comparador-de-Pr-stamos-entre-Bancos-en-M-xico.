"""
mercado.py — Simula cómo un mercado de ahorradores y acreditados se reparte
entre los bancos (incluyendo al banco del jugador) según las tasas que
cada uno ofrece.

Simplificación del modelo: en vez de simular clientes uno por uno, se
reparten "pools" de dinero mensuales entre los bancos elegibles usando una
función softmax sobre su atractivo relativo (mayor GAT real → más
captación; menor CAT → más colocación). Es una aproximación razonable del
comportamiento agregado del mercado, no un modelo actuarial completo.
"""

import math
from typing import List, Dict

from . import tasas_mx, eventos_banxico

SEGMENTOS = ["bajo", "medio", "alto"]

# Tamaño del mercado simulado cada mes (en pesos mexicanos).
POOL_AHORRO_MENSUAL = 50_000_000
POOL_CREDITO_MENSUAL = {"bajo": 20_000_000, "medio": 15_000_000, "alto": 10_000_000}

# Morosidad base por segmento de riesgo (antes de estacionalidad).
MOROSIDAD_BASE = {"bajo": 0.02, "medio": 0.06, "alto": 0.18}

# Qué segmentos de cliente acepta cada apetito de riesgo declarado por un banco.
SEGMENTOS_QUE_ACEPTA = {
    "bajo": ["bajo"],
    "medio": ["bajo", "medio"],
    "alto": ["bajo", "medio", "alto"],
}

# Supuestos fijos para cotizar el CAT comparativo de cada banco (crédito de referencia).
MONTO_CREDITO_REFERENCIA = 50_000
PLAZO_CREDITO_REFERENCIA_MESES = 24


def _softmax(valores: List[float], sensibilidad: float) -> List[float]:
    maximo = max(valores)
    exponentes = [math.exp((v - maximo) * sensibilidad) for v in valores]
    total = sum(exponentes)
    return [e / total for e in exponentes]


def gat_real_de(banco: Dict, inflacion_pct: float) -> float:
    gat_nom = tasas_mx.gat_nominal(banco["tasa_captacion"])
    return tasas_mx.gat_real(gat_nom, inflacion_pct)


def cat_de(banco: Dict) -> float:
    comision = banco["comision_apertura_pct"] / 100 * MONTO_CREDITO_REFERENCIA
    resultado = tasas_mx.calcular_cat(
        MONTO_CREDITO_REFERENCIA, banco["tasa_credito"],
        PLAZO_CREDITO_REFERENCIA_MESES, comision,
    )
    return resultado["cat_anual_pct"]


def simular_mes(bancos: List[Dict], jugador: Dict, mes_calendario: int,
                 inflacion_pct: float) -> List[Dict]:
    """
    Reparte captación y colocación del mes entre todos los bancos (incluido
    el jugador) y calcula la utilidad neta de cada uno.
    """
    factor_demanda = eventos_banxico.factor_demanda_credito(mes_calendario)
    factor_mora = eventos_banxico.factor_morosidad(mes_calendario)
    participantes = bancos + [jugador]

    # --- Captación: se reparte según qué tan atractivo es el GAT real de cada banco ---
    gats = [gat_real_de(b, inflacion_pct) for b in participantes]
    shares_ahorro = _softmax(gats, sensibilidad=0.6)
    captacion = {p["id"]: POOL_AHORRO_MENSUAL * s for p, s in zip(participantes, shares_ahorro)}

    # --- Colocación: se reparte por segmento, solo entre bancos que lo aceptan ---
    colocacion = {p["id"]: 0.0 for p in participantes}
    cartera_vencida = {p["id"]: 0.0 for p in participantes}

    for segmento in SEGMENTOS:
        elegibles = [p for p in participantes if segmento in SEGMENTOS_QUE_ACEPTA[p["apetito_riesgo"]]]
        if not elegibles:
            continue
        cats = [cat_de(p) for p in elegibles]
        shares = _softmax([-c for c in cats], sensibilidad=0.08)  # menor CAT = más atractivo
        pool_segmento = POOL_CREDITO_MENSUAL[segmento] * factor_demanda
        for p, s in zip(elegibles, shares):
            monto = pool_segmento * s
            colocacion[p["id"]] += monto
            cartera_vencida[p["id"]] += monto * MOROSIDAD_BASE[segmento] * factor_mora

    # --- Utilidad neta simplificada: interés cobrado - interés pagado - cartera vencida ---
    resultados = []
    for p in participantes:
        ingreso_intereses = colocacion[p["id"]] * (p["tasa_credito"] / 100) / 12
        costo_fondeo = captacion[p["id"]] * (p["tasa_captacion"] / 100) / 12
        perdida_por_mora = cartera_vencida[p["id"]]
        utilidad = ingreso_intereses - costo_fondeo - perdida_por_mora
        resultados.append({
            "id": p["id"],
            "nombre": p["nombre"],
            "mes_calendario": mes_calendario,
            "captacion": round(captacion[p["id"]], 2),
            "colocacion": round(colocacion[p["id"]], 2),
            "cartera_vencida": round(cartera_vencida[p["id"]], 2),
            "utilidad_neta": round(utilidad, 2),
        })
    return resultados
