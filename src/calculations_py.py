import pandas as pd


def build_positions(df_tx: pd.DataFrame, df_companies: pd.DataFrame, prices_eur: dict) -> pd.DataFrame:
    """Calcula posiciones abiertas usando coste medio ponderado y cruza con la tabla Empresas."""
    if df_tx.empty:
        return pd.DataFrame()

    df = df_tx.sort_values(["FechaEjecucion", "id"], ascending=[True, True]).copy()
    records = []

    for isin, group in df.groupby("ISIN", sort=False):
        shares = 0.0
        cost_basis = 0.0
        realized_pnl = 0.0

        for _, row in group.iterrows():
            tipo = str(row.get("TipoOperacion", "")).strip().lower()
            qty = float(row.get("Titulos", 0.0))
            total_eur = float(row.get("ImporteTotal", 0.0))

            if "venta" in tipo:
                if shares > 0:
                    avg_cost = cost_basis / shares
                    sold = min(qty, shares)
                    cost_removed = sold * avg_cost
                    realized_pnl += total_eur - cost_removed
                    shares -= sold
                    cost_basis -= cost_removed
            else:
                # Compra / Suscripción / Reinversión
                shares += qty
                cost_basis += total_eur

        if shares > 0.0001:
            records.append(
                {
                    "ISIN": isin,
                    "titulos": shares,
                    "coste_total_eur": cost_basis,
                    "precio_medio_eur": cost_basis / shares,
                    "ganancia_realizada_eur": realized_pnl,
                }
            )

    if not records:
        return pd.DataFrame()

    pos = pd.DataFrame(records)

    if not df_companies.empty:
        comp = df_companies.drop_duplicates(subset=["ISIN"]).copy()
        pos = pos.merge(comp, on="ISIN", how="left")
    else:
        for col in ["NombreING", "NombreHacienda", "Pais", "Sector", "Subsector", "Capitalizacion", "Ticker", "TickerYahoo", "MonedaCotizacion"]:
            pos[col] = ""

    pos["empresa"] = pos["NombreING"].replace("", pd.NA).fillna(pos["NombreHacienda"]).fillna(pos["ISIN"])
    pos["ticker_display"] = pos["TickerYahoo"].replace("", pd.NA).fillna(pos["Ticker"]).fillna(pos["ISIN"])
    pos["Sector"] = pos["Sector"].replace("", pd.NA).fillna("Sin sector")
    pos["Subsector"] = pos["Subsector"].replace("", pd.NA).fillna("Sin subsector")
    pos["Pais"] = pos["Pais"].replace("", pd.NA).fillna("Sin país")
    pos["Capitalizacion"] = pos["Capitalizacion"].replace("", pd.NA).fillna("Sin clasificar")

    pos["precio_actual_eur"] = pos["ISIN"].map(prices_eur).fillna(0.0)
    pos["valor_actual_eur"] = pos["titulos"] * pos["precio_actual_eur"]
    pos["ganancia_eur"] = pos["valor_actual_eur"] - pos["coste_total_eur"]
    pos["ganancia_pct"] = (pos["ganancia_eur"] / pos["coste_total_eur"].replace(0, pd.NA)) * 100.0
    pos["ganancia_pct"] = pos["ganancia_pct"].fillna(0.0)

    total_val = pos["valor_actual_eur"].sum()
    pos["peso_pct"] = (pos["valor_actual_eur"] / total_val * 100.0) if total_val > 0 else 0.0

    return pos.sort_values("valor_actual_eur", ascending=False).reset_index(drop=True)