"""
app.py — Comparador de Préstamos entre Bancos en México (v2).

Desde la perspectiva de alguien que quiere pedir un crédito: compara tasa,
comisión, pago mensual, CAT y costo total entre varios bancos mexicanos.

Corre con: streamlit run app.py
"""

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from logic import tasas_mx

st.set_page_config(page_title="Comparador de Préstamos MX", page_icon="💳", layout="wide")

# ---------------------------------------------------------------------------
# Estilo: oculta el menú/pie de Streamlit y afina tarjetas de métricas
# ---------------------------------------------------------------------------
st.markdown("""
<style>
#MainMenu, footer, header {visibility: hidden;}
div[data-testid="stMetric"] {
    background: #F4F6FA; border: 1px solid #E3E6EC; border-radius: 10px;
    padding: 14px 16px;
}
div[data-testid="stMetricLabel"] { font-size: 13px; color: #5A5F6A; }
.banco-badge {
    display:inline-block; padding:2px 10px; border-radius:999px;
    background:#EEF2FF; color:#0F62FE; font-size:12px; font-weight:600;
}
</style>
""", unsafe_allow_html=True)

TIPO_EMOJI = {
    "Banca tradicional": "🏛️",
    "Neobanco / Sofipo": "📱",
    "Financiera de consumo": "🛍️",
}

SEGMENTOS_QUE_ACEPTA = {
    "bajo": ["bajo"],
    "medio": ["bajo", "medio"],
    "alto": ["bajo", "medio", "alto"],
}


@st.cache_data
def cargar_bancos():
    ruta = Path(__file__).parent / "data" / "bancos_mx.json"
    return json.loads(ruta.read_text(encoding="utf-8"))


bancos = cargar_bancos()

# ---------------------------------------------------------------------------
# Encabezado
# ---------------------------------------------------------------------------
st.markdown("## 💳 Comparador de Préstamos entre Bancos en México")
st.caption("Compara tasa, CAT, pago mensual y costo total antes de firmar un crédito.")

# ---------------------------------------------------------------------------
# Barra lateral: datos del usuario
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🧾 Tu préstamo")
    monto = st.number_input("Monto que necesitas ($)", 1000.0, 2_000_000.0, 50000.0, 1000.0)
    plazo_meses = st.slider("Plazo (meses)", 3, 60, 24)
    perfil_riesgo = st.selectbox(
        "Tu perfil crediticio", ["bajo", "medio", "alto"], index=1,
        help=("bajo = buen historial / ingresos comprobables. "
              "medio = historial limitado. alto = sin historial o score bajo."),
    )

    st.divider()
    st.markdown("### 🏦 Filtrar bancos")
    tipos_disponibles = sorted({b["tipo"] for b in bancos})
    tipos_incluir = st.multiselect("Tipo de institución", tipos_disponibles, default=tipos_disponibles)

    st.divider()
    st.markdown("### 💰 Capacidad de pago (opcional)")
    ingreso_mensual = st.number_input(
        "Tu ingreso mensual neto ($)", 0.0, 500000.0, 0.0, 500.0,
        help="Si lo llenas, te decimos qué tan sano es el pago mensual frente a tu ingreso.",
    )

bancos_filtrados = [b for b in bancos if b["tipo"] in tipos_incluir]

# ---------------------------------------------------------------------------
# Cálculo por banco
# ---------------------------------------------------------------------------
filas = []
for b in bancos_filtrados:
    te_acepta = perfil_riesgo in SEGMENTOS_QUE_ACEPTA.get(b["apetito_riesgo"], [])
    comision_monto = monto * b["comision_apertura_pct"] / 100
    resultado = tasas_mx.calcular_cat(monto, b["tasa_credito"], plazo_meses, comision_monto)
    costo_total = resultado["pago_mensual"] * plazo_meses
    filas.append({
        "Banco": f'{TIPO_EMOJI.get(b["tipo"], "🏦")} {b["nombre"]}',
        "Tipo": b["tipo"],
        "Tasa anual (%)": b["tasa_credito"],
        "Comisión apertura ($)": round(comision_monto, 2),
        "Pago mensual ($)": resultado["pago_mensual"],
        "CAT (%)": resultado["cat_anual_pct"],
        "Costo total del crédito ($)": round(costo_total, 2),
        "Tiempo de aprobación": b["tiempo_aprobacion"],
        "Requisito principal": b["requisito_principal"],
        "_acepta": te_acepta,
        "_nombre_simple": b["nombre"],
    })

df = pd.DataFrame(filas)

if df.empty:
    st.warning("Quita algún filtro: no queda ningún banco para mostrar.")
    st.stop()

df_elegibles = df[df["_acepta"]].sort_values("CAT (%)").reset_index(drop=True)
df_no_elegibles = df[~df["_acepta"]].sort_values("CAT (%)").reset_index(drop=True)

# ---------------------------------------------------------------------------
# Métricas destacadas
# ---------------------------------------------------------------------------
if df_elegibles.empty:
    st.warning("Con tu perfil de riesgo, ningún banco de la lista te aceptaría para este crédito.")
else:
    mejor = df_elegibles.iloc[0]
    peor = df_elegibles.iloc[-1]
    ahorro = peor["Costo total del crédito ($)"] - mejor["Costo total del crédito ($)"]

    cols = st.columns(4) if ingreso_mensual > 0 else st.columns(3)
    cols[0].metric("Mejor opción (menor CAT)", mejor["Banco"], f"{mejor['CAT (%)']:.1f}% CAT")
    cols[1].metric("Pago mensual con esa opción", f"${mejor['Pago mensual ($)']:,.2f}")
    cols[2].metric("Te ahorras vs. la peor opción", f"${ahorro:,.2f}",
                   help="Comparado contra el banco más caro que sí te aceptaría.")
    if ingreso_mensual > 0:
        ratio = mejor["Pago mensual ($)"] / ingreso_mensual
        sano = ratio <= 0.30
        cols[3].metric(
            "% de tu ingreso mensual", f"{ratio * 100:.1f}%",
            delta=("Dentro de lo recomendado" if sano else "Más alto de lo recomendado"),
            delta_color=("normal" if sano else "inverse"),
            help="Regla general: que el pago del crédito no pase del 30% de tu ingreso mensual.",
        )

    st.markdown("#### Bancos que te aceptarían, del más barato al más caro")
    fig = px.bar(
        df_elegibles, x="CAT (%)", y="Banco", orientation="h", color="Tipo",
        title="CAT por banco (entre más corta la barra, más barato es para ti)",
        color_discrete_sequence=["#0F62FE", "#00B8A3", "#FF7A59"],
    )
    fig.update_yaxes(categoryorder="total descending")
    fig.update_layout(plot_bgcolor="white", paper_bgcolor="white")
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        df_elegibles.drop(columns=["_acepta", "_nombre_simple"]),
        hide_index=True, use_container_width=True,
        column_config={
            "Tasa anual (%)": st.column_config.NumberColumn(format="%.1f%%"),
            "CAT (%)": st.column_config.NumberColumn(format="%.1f%%"),
            "Comisión apertura ($)": st.column_config.NumberColumn(format="$%.2f"),
            "Pago mensual ($)": st.column_config.NumberColumn(format="$%.2f"),
            "Costo total del crédito ($)": st.column_config.NumberColumn(format="$%.2f"),
        },
    )

    csv = df_elegibles.drop(columns=["_acepta", "_nombre_simple"]).to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Descargar esta comparación (CSV)", csv, "comparacion_prestamos.csv", "text/csv")

if not df_no_elegibles.empty:
    with st.expander(f"Bancos que NO te aceptarían con perfil '{perfil_riesgo}' ({len(df_no_elegibles)})"):
        st.dataframe(df_no_elegibles.drop(columns=["_acepta", "_nombre_simple"]),
                     hide_index=True, use_container_width=True)

# ---------------------------------------------------------------------------
# Comparación cabeza a cabeza
# ---------------------------------------------------------------------------
st.divider()
st.markdown("### 🥊 Comparación cabeza a cabeza")
opciones = df["Banco"].tolist()
col_a, col_b = st.columns(2)
banco_a = col_a.selectbox("Banco A", opciones, index=0, key="banco_a")
banco_b = col_b.selectbox("Banco B", opciones, index=min(1, len(opciones) - 1), key="banco_b")
fila_a = df[df["Banco"] == banco_a].iloc[0]
fila_b = df[df["Banco"] == banco_b].iloc[0]

with col_a:
    st.markdown(f'<span class="banco-badge">{fila_a["Tipo"]}</span>', unsafe_allow_html=True)
    st.metric("Tasa anual", f"{fila_a['Tasa anual (%)']:.1f}%")
    st.metric("CAT", f"{fila_a['CAT (%)']:.1f}%")
    st.metric("Pago mensual", f"${fila_a['Pago mensual ($)']:,.2f}")
    st.metric("Costo total del crédito", f"${fila_a['Costo total del crédito ($)']:,.2f}")
    st.caption(f"⏱ Aprobación: {fila_a['Tiempo de aprobación']} · 📋 {fila_a['Requisito principal']}")

with col_b:
    st.markdown(f'<span class="banco-badge">{fila_b["Tipo"]}</span>', unsafe_allow_html=True)
    d_tasa = fila_b["Tasa anual (%)"] - fila_a["Tasa anual (%)"]
    d_cat = fila_b["CAT (%)"] - fila_a["CAT (%)"]
    d_pago = fila_b["Pago mensual ($)"] - fila_a["Pago mensual ($)"]
    d_costo = fila_b["Costo total del crédito ($)"] - fila_a["Costo total del crédito ($)"]
    st.metric("Tasa anual", f"{fila_b['Tasa anual (%)']:.1f}%", f"{d_tasa:+.1f} pp vs A", delta_color="inverse")
    st.metric("CAT", f"{fila_b['CAT (%)']:.1f}%", f"{d_cat:+.1f} pp vs A", delta_color="inverse")
    st.metric("Pago mensual", f"${fila_b['Pago mensual ($)']:,.2f}", f"${d_pago:+,.2f} vs A", delta_color="inverse")
    st.metric("Costo total del crédito", f"${fila_b['Costo total del crédito ($)']:,.2f}",
              f"${d_costo:+,.2f} vs A", delta_color="inverse")
    st.caption(f"⏱ Aprobación: {fila_b['Tiempo de aprobación']} · 📋 {fila_b['Requisito principal']}")

# ---------------------------------------------------------------------------
# Amortización y curva de saldo
# ---------------------------------------------------------------------------
st.divider()
st.markdown("### 📉 Tabla de amortización y curva de pago")
banco_detalle = st.selectbox("Elige un banco para ver el detalle", df["_nombre_simple"].tolist())
banco_obj = next(b for b in bancos_filtrados if b["nombre"] == banco_detalle)
tabla = tasas_mx.amortizacion_francesa(monto, banco_obj["tasa_credito"], int(plazo_meses))
df_tabla = pd.DataFrame(tabla)

fig_saldo = px.area(df_tabla, x="mes", y="saldo", title=f"Saldo insoluto — {banco_detalle}")
fig_saldo.update_traces(line_color="#0F62FE", fillcolor="rgba(15,98,254,0.15)")
fig_saldo.update_layout(plot_bgcolor="white", paper_bgcolor="white")
st.plotly_chart(fig_saldo, use_container_width=True)

with st.expander("Ver tabla de amortización completa, mes a mes"):
    st.dataframe(
        df_tabla, hide_index=True, use_container_width=True,
        column_config={
            "pago": st.column_config.NumberColumn(format="$%.2f"),
            "interes": st.column_config.NumberColumn(format="$%.2f"),
            "capital": st.column_config.NumberColumn(format="$%.2f"),
            "saldo": st.column_config.NumberColumn(format="$%.2f"),
        },
    )

st.divider()
st.caption(
    "⚠️ Tasas y comisiones de ejemplo con fines educativos; no son las vigentes de cada "
    "institución. El CAT se calcula con un método simplificado (TIR del flujo de pagos), "
    "no el procedimiento oficial de CONDUSEF. Verifica siempre directamente con el banco."
)
