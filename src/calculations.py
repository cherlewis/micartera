import numpy as np
import pandas as pd


def build_positions(df_tx: pd.DataFrame, df_companies: pd.DataFrame, prices_eur: dict) -> pd.DataFrame:
    """Calcula posiciones abiertas usando coste medio ponderado y cruza con la tabla Empresas."""
    if df_tx is None or df_tx.empty:
        return pd.DataFrame()

    df = df_tx.copy()
    sort_cols = [c for c in ["FechaEjecucion", "id"] if c in df.columns]
    if sort_cols:
        df = df.sort_values(sort_cols, ascending=[True] * len(sort_cols), na_position="last")

    records = []

    for isin, group in df.groupby("ISIN", sort=False):
        shares = 0.0
        cost_basis = 0.0
        realized_pnl = 0.0

        for _, row in group.iterrows():
            tipo = str(row.get("TipoOperacion", "") or "").strip().lower()
            qty = float(row.get("Titulos", 0.0) or 0.0)
            total_eur = float(row.get("ImporteTotal", 0.0) or 0.0)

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
                    "ISIN": str(isin).strip(),
                    "titulos": shares,
                    "coste_total_eur": cost_basis,
                    "precio_medio_eur": cost_basis / shares,
                    "ganancia_realizada_eur": realized_pnl,
                }
            )

    if not records:
        return pd.DataFrame()

    pos = pd.DataFrame(records)

    if df_companies is not None and not df_companies.empty:
        comp = df_companies.drop_duplicates(subset=["ISIN"]).copy()
        pos = pos.merge(comp, on="ISIN", how="left")

    text_cols = [
        "NombreING",
        "NombreHacienda",
        "Pais",
        "Sector",
        "Subsector",
        "Capitalizacion",
        "Ticker",
        "TickerYahoo",
        "MonedaCotizacion",
    ]
    for col in text_cols:
        if col not in pos.columns:
            pos[col] = ""
        pos[col] = pos[col].fillna("").astype(str).str.strip()

    pos["empresa"] = np.where(
        pos["NombreING"] != "",
        pos["NombreING"],
        np.where(pos["NombreHacienda"] != "", pos["NombreHacienda"], pos["ISIN"]),
    )
    pos["ticker_display"] = np.where(
        pos["TickerYahoo"] != "",
        pos["TickerYahoo"],
        np.where(pos["Ticker"] != "", pos["Ticker"], pos["ISIN"]),
    )
    pos["Sector"] = np.where(pos["Sector"] != "", pos["Sector"], "Sin sector")
    pos["Subsector"] = np.where(pos["Subsector"] != "", pos["Subsector"], "Sin subsector")
    pos["Pais"] = np.where(pos["Pais"] != "", pos["Pais"], "Sin país")
    pos["Capitalizacion"] = np.where(pos["Capitalizacion"] != "", pos["Capitalizacion"], "Sin clasificar")

    prices_map = prices_eur if isinstance(prices_eur, dict) else {}
    pos["precio_actual_eur"] = pos["ISIN"].map(prices_map).fillna(0.0).astype(float)
    pos["valor_actual_eur"] = pos["titulos"] * pos["precio_actual_eur"]
    pos["ganancia_eur"] = pos["valor_actual_eur"] - pos["coste_total_eur"]

    # Cálculo seguro de rentabilidad porcentual evitando divisiones por cero o pd.NA
    pos["ganancia_pct"] = np.where(
        pos["coste_total_eur"] > 0,
        (pos["ganancia_eur"] / pos["coste_total_eur"]) * 100.0,
        0.0,
    )

    total_val = float(pos["valor_actual_eur"].sum())
    pos["peso_pct"] = (pos["valor_actual_eur"] / total_val * 100.0) if total_val > 0 else 0.0

    return pos.sort_values("valor_actual_eur", ascending=False).reset_index(drop=True)