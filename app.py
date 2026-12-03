import datetime
import streamlit as st
import pandas as pd
import plotly.express as px
from src.db import load_companies, load_transactions, load_dividends, insert_transaction
from src.market_data import get_live_prices_eur
from src.calculations import build_positions

st.set_page_config(page_title="Mi Cartera", page_icon="💼", layout="wide")

st.title("💼 Mi Cartera")

df_companies = load_companies()
df_tx = load_transactions()
df_div = load_dividends()

tab_pos, tab_div, tab_mov = st.tabs(["Posiciones", "Dividendo", "Movimientos"])

# ==================== PESTAÑA 1: POSICIONES ====================
with tab_pos:
    if df_tx.empty:
        st.info("No hay movimientos registrados en la tabla MovimientosCompraVenta.")
    else:
        with st.spinner("Actualizando cotizaciones en tiempo real..."):
            prices_eur = get_live_prices_eur(df_companies)
            df_pos = build_positions(df_tx, df_companies, prices_eur)

        if df_pos.empty:
            st.warning("No tienes posiciones abiertas actualmente.")
        else:
            valor_acciones = df_pos["valor_actual_eur"].sum()
            coste_total = df_pos["coste_total_eur"].sum()
            ganancia_total = valor_acciones - coste_total
            ganancia_pct = (ganancia_total / coste_total * 100.0) if coste_total > 0 else 0.0

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Valor de las acciones", f"€{valor_acciones:,.2f}")
            c2.metric("Capital invertido", f"€{coste_total:,.2f}")
            c3.metric("Ganancias no realizadas", f"€{ganancia_total:,.2f}", f"{ganancia_pct:+.2f}%")
            c4.metric("Posiciones activas", f"{len(df_pos)}")

            sin_ticker = df_pos[df_pos["TickerYahoo"].fillna("") == ""]
            if not sin_ticker.empty:
                st.caption(
                    f"⚠️ {len(sin_ticker)} posición(es) sin `TickerYahoo` configurado en la tabla `Empresas` "
                    f"({', '.join(sin_ticker['empresa'].tolist())})."
                )

            st.subheader("Mapa de distribución")
            agrupar_por = st.radio(
                "Agrupar por",
                ["Sector", "Subsector", "Pais", "Capitalizacion"],
                horizontal=True,
                label_visibility="collapsed",
            )

            df_tree = df_pos[df_pos["valor_actual_eur"] > 0].copy()
            if not df_tree.empty:
                fig_tree = px.treemap(
                    df_tree,
                    path=[agrupar_por, "ticker_display"],
                    values="valor_actual_eur",
                    color="ganancia_pct",
                    color_continuous_scale=["#dc2626", "#1e3a8a", "#16a34a"],
                    color_continuous_midpoint=0,
                    custom_data=["empresa", "peso_pct", "ganancia_pct"],
                )
                fig_tree.update_traces(
                    texttemplate="<b>%{label}</b><br>%{customdata[1]:.1f}%<br>€%{value:,.0f}",
                    hovertemplate=(
                        "<b>%{customdata[0]}</b><br>"
                        "Valor: €%{value:,.2f}<br>"
                        "Peso: %{customdata[1]:.2f}%<br>"
                        "Rentabilidad: %{customdata[2]:+.2f}%<extra></extra>"
                    ),
                )
                fig_tree.update_layout(margin=dict(t=10, l=0, r=0, b=0), paper_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig_tree, use_container_width=True)

            st.subheader("Detalle de posiciones")
            cols_tabla = [
                "ticker_display",
                "empresa",
                "Pais",
                "Sector",
                "titulos",
                "precio_medio_eur",
                "precio_actual_eur",
                "coste_total_eur",
                "valor_actual_eur",
                "ganancia_eur",
                "ganancia_pct",
                "peso_pct",
            ]
            st.dataframe(
                df_pos[cols_tabla],
                use_container_width=True,
                hide_index=True,
                column_config={
                    "ticker_display": "Ticker",
                    "empresa": "Empresa",
                    "Pais": "País",
                    "Sector": "Sector",
                    "titulos": st.column_config.NumberColumn("Títulos", format="%.2f"),
                    "precio_medio_eur": st.column_config.NumberColumn("P. Medio (€)", format="€%.2f"),
                    "precio_actual_eur": st.column_config.NumberColumn("Precio (€)", format="€%.2f"),
                    "coste_total_eur": st.column_config.NumberColumn("Invertido (€)", format="€%.2f"),
                    "valor_actual_eur": st.column_config.NumberColumn("Valor (€)", format="€%.2f"),
                    "ganancia_eur": st.column_config.NumberColumn("Ganancia (€)", format="€%.2f"),
                    "ganancia_pct": st.column_config.NumberColumn("Rentab. (%)", format="%.2f%%"),
                    "peso_pct": st.column_config.NumberColumn("Peso (%)", format="%.2f%%"),
                },
            )

# ==================== PESTAÑA 2: DIVIDENDOS ====================
with tab_div:
    if df_div.empty:
        st.info("No hay dividendos registrados en la tabla MovimientosDividendos.")
    else:
        total_neto = df_div["neto_ing"].sum()
        total_bruto = df_div["bruto_ing"].sum()
        total_ret = df_div["ret_origen_ing"].sum() + df_div["ret_destino_ing"].sum()
        total_recup = df_div["Recupera_ret_origen"].sum() if "Recupera_ret_origen" in df_div.columns else 0.0

        d1, d2, d3, d4 = st.columns(4)
        d1.metric("Dividendos Netos Históricos", f"€{total_neto:,.2f}")
        d2.metric("Dividendos Brutos", f"€{total_bruto:,.2f}")
        d3.metric("Retenciones Totales", f"€{total_ret:,.2f}")
        d4.metric("Recuperable IRPF (Doble Imp.)", f"€{total_recup:,.2f}")

        st.subheader("Dividendos Históricos")
        col_f1, col_f2 = st.columns([1, 3])
        vista = col_f1.radio("Agrupación", ["Anual", "Mensual"], horizontal=True, label_visibility="collapsed")
        metrica_div = col_f2.radio(
            "Tipo de importe",
            ["neto_ing", "bruto_ing"],
            format_func=lambda x: "Neto recibido" if x == "neto_ing" else "Bruto",
            horizontal=True,
            label_visibility="collapsed",
        )

        if vista == "Anual":
            df_chart = df_div.groupby("ejercicio_fiscal", as_index=False)[metrica_div].sum().sort_values("ejercicio_fiscal")
            df_chart["ejercicio_fiscal"] = df_chart["ejercicio_fiscal"].astype(str)
            x_col = "ejercicio_fiscal"
        else:
            df_div_m = df_div.dropna(subset=["fecha"]).copy()
            df_div_m["mes"] = df_div_m["fecha"].dt.to_period("M").astype(str)
            df_chart = df_div_m.groupby("mes", as_index=False)[metrica_div].sum().sort_values("mes")
            x_col = "mes"

        fig_div = px.bar(
            df_chart,
            x=x_col,
            y=metrica_div,
            text_auto=".2f",
            color_discrete_sequence=["#0070a8"],
        )
        fig_div.update_traces(texttemplate="€%{y:,.2f}", textposition="outside")
        fig_div.update_layout(
            xaxis_title="",
            yaxis_title="Euros (€)",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_div, use_container_width=True)

        st.subheader("Últimos Dividendos")
        cols_div = [c for c in ["fecha", "empresa", "isin", "pais", "titulos", "bruto_ing", "ret_origen_ing", "ret_destino_ing", "neto_ing", "Recupera_ret_origen"] if c in df_div.columns]
        st.dataframe(
            df_div.sort_values("fecha", ascending=False)[cols_div],
            use_container_width=True,
            hide_index=True,
            column_config={
                "fecha": st.column_config.DateColumn("Fecha", format="YYYY-MM-DD"),
                "empresa": "Empresa",
                "isin": "ISIN",
                "pais": "País",
                "titulos": st.column_config.NumberColumn("Títulos", format="%.2f"),
                "bruto_ing": st.column_config.NumberColumn("Bruto (€)", format="€%.2f"),
                "ret_origen_ing": st.column_config.NumberColumn("Ret. Origen (€)", format="€%.2f"),
                "ret_destino_ing": st.column_config.NumberColumn("Ret. España (€)", format="€%.2f"),
                "neto_ing": st.column_config.NumberColumn("Neto (€)", format="€%.2f"),
                "Recupera_ret_origen": st.column_config.NumberColumn("Recupera IRPF (€)", format="€%.2f"),
            },
        )

# ==================== PESTAÑA 3: MOVIMIENTOS ====================
with tab_mov:
    with st.expander("➕ Añadir movimiento manual de compra/venta"):
        with st.form("form_nuevo_mov", clear_on_submit=True):
            f1, f2, f3 = st.columns(3)
            opciones_isin = df_companies["ISIN"].tolist() if not df_companies.empty else []
            nombres_map = dict(zip(df_companies["ISIN"], df_companies["NombreING"])) if not df_companies.empty else {}

            isin_sel = f1.selectbox(
                "ISIN / Empresa",
                options=opciones_isin,
                format_func=lambda x: f"{x} - {nombres_map.get(x, '')}" if nombres_map.get(x) else x,
            )
            tipo_op = f2.selectbox("Tipo de operación", ["Compra", "Venta"])
            fecha_ej = f3.date_input("Fecha ejecución", value=datetime.date.today())

            f4, f5, f6 = st.columns(3)
            titulos_in = f4.number_input("Títulos", min_value=0.0001, value=1.0, step=1.0)
            precio_in = f5.number_input("Precio título (divisa original)", min_value=0.0, value=0.0, step=0.1)
            importe_total_in = f6.number_input("Importe Total (€ con comisiones)", min_value=0.0, value=0.0, step=1.0)

            submitted = st.form_submit_button("Guardar en Supabase")
            if submitted and isin_sel:
                insert_transaction(
                    {
                        "ISIN": isin_sel,
                        "TipoOperacion": tipo_op,
                        "FechaEjecucion": fecha_ej.isoformat(),
                        "Titulos": titulos_in,
                        "Precio": precio_in,
                        "ImporteTotal": importe_total_in,
                    }
                )
                st.success("Movimiento guardado correctamente.")
                st.rerun()

    col_m1, col_m2 = st.columns([1, 2])
    tipo_vista = col_m1.radio("Tabla", ["Compras / Ventas", "Dividendos"], horizontal=True, label_visibility="collapsed")
    busqueda = col_m2.text_input("Buscar acción...", placeholder="Filtra por nombre, ISIN o ticker...", label_visibility="collapsed")

    if tipo_vista == "Compras / Ventas":
        df_show = df_tx.copy()
        if not df_companies.empty:
            comp_min = df_companies[["ISIN", "NombreING", "TickerYahoo"]].drop_duplicates(subset=["ISIN"])
            df_show = df_show.merge(comp_min, on="ISIN", how="left")
        if busqueda:
            mask = df_show.astype(str).apply(lambda col: col.str.contains(busqueda, case=False, na=False)).any(axis=1)
            df_show = df_show[mask]
        st.dataframe(df_show.sort_values("FechaEjecucion", ascending=False), use_container_width=True, hide_index=True)
    else:
        df_show = df_div.copy()
        if busqueda:
            mask = df_show.astype(str).apply(lambda col: col.str.contains(busqueda, case=False, na=False)).any(axis=1)
            df_show = df_show[mask]
        st.dataframe(df_show.sort_values("fecha", ascending=False), use_container_width=True, hide_index=True)