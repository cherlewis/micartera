import pandas as pd

def build_positions(df_tx: pd.DataFrame, market_data: dict) -> pd.DataFrame:
    if df_tx.empty:
        return pd.DataFrame()

    # Normalizamos signo de títulos y coste según Compra / Venta
    df = df_tx.copy()
    df["tipo_norm"] = df["TipoOperacion"].str.strip().str.lower()
    df["titulos_signed"] = df.apply(
        lambda r: r["Titulos"] if "compra" in r["tipo_norm"] else -r["Titulos"], axis=1
    )
    df["coste_signed"] = df.apply(
        lambda r: r["ImporteTotal"] if "compra" in r["tipo_norm"] else -r["ImporteTotal"], axis=1
    )

    pos = df.groupby("ISIN", as_index=False).agg(
        titulos=("titulos_signed", "sum"),
        coste_total_eur=("coste_signed", "sum"),
    )
    # Filtramos solo posiciones abiertas
    pos = pos[pos["titulos"] > 0.0001].copy()

    pos["ticker"] = pos["ISIN"].map(lambda x: market_data[x]["ticker"])
    pos["nombre"] = pos["ISIN"].map(lambda x: market_data[x]["nombre"])
    pos["sector"] = pos["ISIN"].map(lambda x: market_data[x]["sector"])
    pos["pais"] = pos["ISIN"].map(lambda x: market_data[x]["pais"])
    pos["precio_actual_eur"] = pos["ISIN"].map(lambda x: market_data[x]["precio_eur"])

    pos["valor_actual_eur"] = pos["titulos"] * pos["precio_actual_eur"]
    pos["ganancia_eur"] = pos["valor_actual_eur"] - pos["coste_total_eur"]
    pos["ganancia_pct"] = (pos["ganancia_eur"] / pos["coste_total_eur"].replace(0, pd.NA)) * 100
    total_val = pos["valor_actual_eur"].sum()
    pos["peso_pct"] = (pos["valor_actual_eur"] / total_val * 100) if total_val > 0 else 0.0

    return pos.sort_values("valor_actual_eur", ascending=False)
