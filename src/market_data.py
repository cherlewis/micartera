import streamlit as st
import pandas as pd
import yfinance as yf

CURRENCY_MAP = {
    "€": "EUR",
    "EUR": "EUR",
    "$": "USD",
    "USD": "USD",
    "£": "GBP",
    "GBP": "GBP",
    "GBp": "GBp",
    "GBX": "GBp",
    "CAD": "CAD",
    "C$": "CAD",
    "CHF": "CHF",
}


@st.cache_data(ttl=900)
def get_fx_rates() -> dict:
    """Devuelve cuántos EUR vale 1 unidad de cada divisa."""
    rates = {"EUR": 1.0}
    pairs = {
        "USD": "USDEUR=X",
        "GBP": "GBPEUR=X",
        "CAD": "CADEUR=X",
        "CHF": "CHFEUR=X",
    }
    for curr, symbol in pairs.items():
        try:
            price = yf.Ticker(symbol).fast_info.get("lastPrice")
            if price and price > 0:
                rates[curr] = float(price)
            else:
                hist = yf.download(symbol, period="5d", progress=False)
                val = hist["Close"].dropna().iloc[-1]
                rates[curr] = float(val.iloc[0] if isinstance(val, pd.Series) else val)
        except Exception:
            rates[curr] = 1.0

    # Yahoo Finance cotiza las acciones de Londres (.L) en peniques (GBp = GBP / 100)
    rates["GBp"] = rates.get("GBP", 1.0) / 100.0
    return rates


@st.cache_data(ttl=900)
def get_live_prices_eur(df_companies: pd.DataFrame) -> dict:
    """Descarga en bloque el precio actual en EUR para cada ISIN con TickerYahoo."""
    if df_companies.empty:
        return {}

    fx = get_fx_rates()
    valid = df_companies[df_companies["TickerYahoo"] != ""].drop_duplicates(subset=["ISIN"])
    tickers = valid["TickerYahoo"].unique().tolist()

    raw_prices = {}
    if tickers:
        try:
            if len(tickers) == 1:
                tk = tickers[0]
                hist = yf.download(tk, period="5d", progress=False)
                if not hist.empty and "Close" in hist:
                    val = hist["Close"].dropna().iloc[-1]
                    raw_prices[tk] = float(val.iloc[0] if isinstance(val, pd.Series) else val)
            else:
                hist = yf.download(tickers, period="5d", progress=False, group_by="ticker")
                avail = set(hist.columns.get_level_values(0))
                for tk in tickers:
                    if tk in avail and "Close" in hist[tk]:
                        serie = hist[tk]["Close"].dropna()
                        if not serie.empty:
                            raw_prices[tk] = float(serie.iloc[-1])
        except Exception:
            pass

    prices_eur = {}
    for _, row in valid.iterrows():
        isin = row["ISIN"]
        tk = row["TickerYahoo"]
        price = raw_prices.get(tk)

        # Fallback individual si la descarga en bloque omitió algún ticker
        if price is None:
            try:
                p = yf.Ticker(tk).fast_info.get("lastPrice")
                price = float(p) if p else 0.0
            except Exception:
                price = 0.0

        raw_curr = row.get("MonedaCotizacion", "")
        curr_norm = CURRENCY_MAP.get(raw_curr, raw_curr if raw_curr in fx else "EUR")

        # Si cotiza en Londres (.L) y la moneda está marcada como £ o GBP, Yahoo devuelve peniques (GBp)
        if tk.endswith(".L") and curr_norm in ("GBP", "GBp"):
            curr_norm = "GBp"

        prices_eur[isin] = float(price) * fx.get(curr_norm, 1.0)

    return prices_eur