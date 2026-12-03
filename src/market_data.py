import streamlit as st
import yfinance as yf

# Añade aquí tus ISINs -> Tickers de Yahoo Finance
ISIN_TO_TICKER = {
    "US6092071058": "MDLZ",      # Mondelez
    "GB00BJFFLV09": "CRDA.L",    # Croda International (LSE)
    "FR0000121014": "MC.PA",     # LVMH (Euronext Paris)
    "GB0002374006": "DGE.L",     # Diageo (LSE)
    "US7561091049": "O",         # Realty Income
    "GB0002875804": "BATS.L",    # British American Tobacco
    "US03027X1000": "AMT",       # American Tower
    "US92936U1097": "WPC",       # W. P. Carey
}

@st.cache_data(ttl=900)
def get_fx_rates() -> dict:
    """Devuelve cuántos EUR vale 1 unidad de cada divisa."""
    rates = {"EUR": 1.0}
    pairs = {"USD": "USDEUR=X", "GBP": "GBPEUR=X", "GBp": "GBPEUR=X"}
    for curr, symbol in pairs.items():
        try:
            price = yf.Ticker(symbol).fast_info["lastPrice"]
            # La Bolsa de Londres (LSE) suele cotizar en peniques (GBp = GBP / 100)
            rates[curr] = price / 100.0 if curr == "GBp" else price
        except Exception:
            rates[curr] = 1.0
    return rates

@st.cache_data(ttl=900)
def get_stock_info(isins: list) -> dict:
    """Obtiene precio actual en EUR, nombre, sector y país para cada ISIN."""
    fx = get_fx_rates()
    data = {}
    for isin in set(isins):
        ticker_sym = ISIN_TO_TICKER.get(isin)
        if not ticker_sym:
            data[isin] = {
                "ticker": isin, "nombre": isin, "precio_eur": 0.0,
                "sector": "Sin mapear", "pais": "Desconocido"
            }
            continue
        try:
            tk = yf.Ticker(ticker_sym)
            info = tk.info
            curr = info.get("currency", "EUR")
            last_price = tk.fast_info.get("lastPrice") or info.get("currentPrice") or 0.0
            precio_eur = last_price * fx.get(curr, 1.0)
            data[isin] = {
                "ticker": ticker_sym,
                "nombre": info.get("shortName", ticker_sym),
                "precio_eur": precio_eur,
                "sector": info.get("sector", "Otros"),
                "pais": info.get("country", "Otros"),
            }
        except Exception:
            data[isin] = {
                "ticker": ticker_sym, "nombre": ticker_sym, "precio_eur": 0.0,
                "sector": "Error", "pais": "Error"
            }
    return data