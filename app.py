import streamlit as st
import plotly.express as px
from src.db import load_transactions, load_dividends
from src.market_data import get_stock_info
from src.calculations import build_positions

st.set_page_config(page_title="Mi Cartera", layout="wide")

st.title("💼 Mi Cartera")

# Carga de datos
df_tx = load_transactions()
df_div = load_dividends()

tab_pos, tab_div, tab_mov = st.tabs(["Posiciones", "Dividendo", "Movimientos"])

# ==================== PESTAÑA 1: POSICIONES ====================
with tab_pos:
    if df_tx.empty:
        st.info("No hay movimientos de compra/venta en Supabase.")
    else:
        with st.spinner("Actualizando cotizaciones..."):
            mdata = get_stock_info(df_tx["ISIN"].dropna().unique().tolist())
            df_pos = build_positions(df_tx, mdata)

        valor_acciones = df_pos["valor_actual_eur"].sum()
        coste_total = df_pos["coste_total_eur"].sum()
        ganancia_total = valor_acciones - coste_total
        ganancia_pct = (ganancia_total / coste_total * 100) if coste_total > 0 else 0.0

        c1, c2, c3 = st.columns(3)
        c1.metric("Valor de las acciones", f"€{valor_acciones:,.2f}")
        c2.metric("Capital invertido", f"€{coste_total:,.2f}")
        c3.metric("Ganancias no realizadas", f"€{ganancia_total:,.2f}", f"{ganancia_pct:+.2f}%")

        st.subheader("Mapa de distribución")
        agrupar_por = st.radio("Agrupar por", ["sector", "pais"], horizontal=True, label_visibility="collapsed")
        
        fig_tree = px.treemap(
            df_pos,
            path=[agrupar_por, "ticker"],
            values="valor_actual_eur",
            color="ganancia_pct",
            color_continuous_scale=["#dc2626", "#1e3a8a", "#16a34a"],
            color_continuous_midpoint=0,
            custom_data=["nombre", "peso_pct", "ganancia_pct"]
        )
        fig_tree.update_traces(
            texttemplate="<b>%{label}</b><br>%{customdata[1]:.1f}%<br>€%{value:,.0f}",
            hovertemplate="<b>%{customdata[0]}</b><br>Valor: €%{value:,.2f}<br>Rentabilidad: %{customdata[2]:+.2f}%<extra></extra>"
        )
        fig_tree.update_layout(margin=dict(t=10, l=0, r=0, b=0), paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_tree, use_container_width=True)

        st.dataframe(
            df_pos[["ticker", "nombre", "titulos", "coste_total_eur", "valor_actual_eur", "ganancia_eur", "ganancia_pct", "peso_pct"]],
            use_container_width=True,
            hide_index=True,
            column_config={
                "coste_total_eur": st.column_config.NumberColumn("Invertido (€)", format="€%.2f"),
                "valor_actual_eur": st.column_config.NumberColumn("Valor (€)", format="€%.2f"),
                "ganancia_eur": st.column_config.NumberColumn("Ganancia (€)", format="€%.2f"),
                "ganancia_pct": st.column_config.NumberColumn("Rentabilidad (%)", format="%.2f%%"),
                "peso_pct": st.column_config.NumberColumn("Peso (%)", format="%.2f%%"),
            }
        )

# ==================== PESTAÑA 2: DIVIDENDOS ====================
with tab_div:
    if df_div.empty:
        st.info("No hay dividendos registrados en Supabase.")
    else:
        col_f1, col_f2 = st.columns([1, 3])
        vista = col_f1.radio("Vista", ["Anual", "Mensual"], horizontal=True)
        metrica_div = col_f2.radio("Importe", ["neto_ing", "bruto_ing"], format_func=lambda x: "Neto" if x == "neto_ing" else "Bruto", horizontal=True)

        if vista == "Anual":
            df_chart = df_div.groupby("ejercicio_fiscal", as_index=False)[metrica_div].sum()
            x_col = "ejercicio_fiscal"
        else:
            df_div["mes"] = df_div["fecha"].dt.to_period("M").astype(str)
            df_chart = df_div.groupby("mes", as_index=False)[metrica_div].sum().sort_values("mes")
            x_col = "mes"

        fig_div = px.bar(
            df_chart, x=x_col, y=metrica_div, text_auto=".2f",
            color_discrete_sequence=["#0070a8"]
        )
        fig_div.update_layout(
            xaxis_title="", yaxis_title="Euros (€)",
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)"
        )
        st.plotly_chart(fig_div, use_container_width=True)

        st.subheader("Últimos Dividendos")
        st.dataframe(
            df_div.sort_values("fecha", ascending=False)[["fecha", "empresa", "pais", "bruto_ing", "ret_origen_ing", "ret_destino_ing", "neto_ing"]],
            use_container_width=True,
            hide_index=True
        )

# ==================== PESTAÑA 3: MOVIMIENTOS ====================
with tab_mov:
    tipo_vista = st.radio("Mostrar", ["Compras / Ventas", "Dividendos"], horizontal=True)
    if tipo_vista == "Compras / Ventas":
        st.dataframe(df_tx.sort_values("FechaEjecucion", ascending=False), use_container_width=True, hide_index=True)
    else:
        st.dataframe(df_div.sort_values("fecha", ascending=False), use_container_width=True, hide_index=True)