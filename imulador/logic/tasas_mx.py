"""
tasas_mx.py — Fórmulas financieras mexicanas usadas por el simulador.

Todas las tasas de entrada y salida están en PORCENTAJE anual (ej. 11.5
significa 11.5%), salvo que se indique lo contrario en el nombre del
parámetro (p. ej. *_mensual).

Referencias conceptuales (simplificadas para fines educativos, no son el
cálculo regulatorio exacto que usa CONDUSEF):
- GAT Nominal: rendimiento anualizado de una cuenta de ahorro/pagaré,
  considerando capitalización mensual.
- GAT Real: GAT Nominal descontando la inflación estimada.
- CAT: costo anualizado de un crédito, incluyendo intereses y comisiones,
  calculado como la tasa interna de retorno (TIR) del flujo de pagos.
"""

from typing import List, Dict


def gat_nominal(tasa_anual_pct: float) -> float:
    """GAT Nominal con capitalización mensual a partir de una tasa anual simple."""
    tasa_mensual = tasa_anual_pct / 100 / 12
    return round((((1 + tasa_mensual) ** 12) - 1) * 100, 2)


def gat_real(gat_nominal_pct: float, inflacion_anual_pct: float) -> float:
    """GAT Real = rendimiento nominal descontando la inflación (efecto Fisher)."""
    factor = (1 + gat_nominal_pct / 100) / (1 + inflacion_anual_pct / 100) - 1
    return round(factor * 100, 2)


def amortizacion_francesa(monto: float, tasa_anual_pct: float, meses: int) -> List[Dict]:
    """Tabla de amortización con pagos mensuales fijos (sistema francés)."""
    tasa_mensual = tasa_anual_pct / 100 / 12
    if tasa_mensual == 0:
        pago = monto / meses
    else:
        pago = monto * tasa_mensual / (1 - (1 + tasa_mensual) ** -meses)

    saldo = monto
    tabla = []
    for mes in range(1, meses + 1):
        interes = saldo * tasa_mensual
        capital = pago - interes
        saldo = max(0.0, saldo - capital)
        tabla.append({
            "mes": mes,
            "pago": round(pago, 2),
            "interes": round(interes, 2),
            "capital": round(capital, 2),
            "saldo": round(saldo, 2),
        })
    return tabla


def calcular_cat(monto: float, tasa_anual_pct: float, meses: int,
                  comision_apertura: float = 0.0, seguro_mensual: float = 0.0) -> Dict:
    """
    Calcula el CAT (Costo Anual Total) aproximado como la tasa interna de
    retorno anualizada del flujo: el banco entrega (monto - comisión) y
    recibe `meses` pagos fijos (pago del crédito + seguro mensual, si aplica).

    Se resuelve la tasa mensual `r` por bisección (sin dependencias externas)
    y se anualiza. Es una aproximación educativa, no el cálculo oficial de CONDUSEF.
    """
    tasa_mensual_nominal = tasa_anual_pct / 100 / 12
    if tasa_mensual_nominal == 0:
        pago_base = monto / meses
    else:
        pago_base = monto * tasa_mensual_nominal / (1 - (1 + tasa_mensual_nominal) ** -meses)

    pago_total = pago_base + seguro_mensual
    monto_neto = monto - comision_apertura

    def valor_presente_neto(r: float) -> float:
        return sum(pago_total / ((1 + r) ** t) for t in range(1, meses + 1)) - monto_neto

    lo, hi = 0.0, 2.0  # tasa mensual entre 0% y 200% (cubre casos extremos)
    for _ in range(100):
        mid = (lo + hi) / 2
        if valor_presente_neto(mid) > 0:
            lo = mid
        else:
            hi = mid
    tasa_mensual_efectiva = (lo + hi) / 2
    cat_anual = round((((1 + tasa_mensual_efectiva) ** 12) - 1) * 100, 2)

    return {
        "cat_anual_pct": cat_anual,
        "pago_mensual": round(pago_total, 2),
        "monto_neto_recibido": round(monto_neto, 2),
    }
