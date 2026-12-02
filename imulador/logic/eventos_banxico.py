"""
eventos_banxico.py — Simula las decisiones de política monetaria de Banxico,
la trayectoria de inflación y los efectos estacionales del consumo en México.
"""

import random
from typing import Tuple


def decidir_banxico(tasa_actual_pct: float, inflacion_actual_pct: float,
                     inflacion_objetivo_pct: float = 3.0) -> Tuple[float, str]:
    """
    Regla simplificada tipo Taylor: Banxico reacciona a la desviación de la
    inflación respecto a su objetivo (3% +/-1pp es la banda de tolerancia real).
    Devuelve (nueva_tasa, movimiento) donde movimiento es 'sube' | 'baja' | 'mantiene'.
    """
    desviacion = inflacion_actual_pct - inflacion_objetivo_pct
    if desviacion > 1:
        return round(tasa_actual_pct + 0.25, 2), "sube"
    if desviacion < -1:
        return round(max(0.0, tasa_actual_pct - 0.25), 2), "baja"
    return tasa_actual_pct, "mantiene"


def simular_inflacion(inflacion_actual_pct: float) -> float:
    """Camina aleatoriamente la inflación mes a mes (simplificación del dato INEGI)."""
    cambio = random.uniform(-0.3, 0.3)
    return round(max(0.0, inflacion_actual_pct + cambio), 2)


def factor_demanda_credito(mes_calendario: int) -> float:
    """
    Multiplicador de demanda de crédito al consumo según el mes del año
    (1=enero ... 12=diciembre). El Buen Fin (noviembre) y diciembre disparan
    la demanda; enero ("la cuesta de enero") la reduce.
    """
    if mes_calendario == 11:
        return 1.3
    if mes_calendario == 12:
        return 1.2
    if mes_calendario == 1:
        return 0.8
    return 1.0


def factor_morosidad(mes_calendario: int) -> float:
    """Multiplicador de morosidad: enero sube por la 'cuesta de enero'."""
    if mes_calendario == 1:
        return 1.4
    return 1.0
