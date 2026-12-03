import streamlit as st
import pandas as pd
from supabase import create_client, Client


@st.cache_resource
def init_connection() -> Client:
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)


@st.cache_data(ttl=300)
def load_companies() -> pd.DataFrame:
    supabase = init_connection()
    response = supabase.table("Empresas").select("*").execute()
    df = pd.DataFrame(response.data)
    if not df.empty:
        df["ISIN"] = df["ISIN"].astype(str).str.strip()
        for col in ["NombreING", "NombreHacienda", "Pais", "Sector", "Subsector", "Capitalizacion", "Ticker", "TickerYahoo", "MonedaCotizacion"]:
            if col in df.columns:
                df[col] = df[col].fillna("").astype(str).str.strip()
    return df


@st.cache_data(ttl=300)
def load_transactions() -> pd.DataFrame:
    supabase = init_connection()
    response = supabase.table("MovimientosCompraVenta").select("*").execute()
    df = pd.DataFrame(response.data)
    if not df.empty:
        df["ISIN"] = df["ISIN"].astype(str).str.strip()
        df["FechaEjecucion"] = pd.to_datetime(df["FechaEjecucion"], errors="coerce")
        num_cols = ["Titulos", "Precio", "ImporteOperacion", "Comision", "Gastos", "TotalComision", "ImporteTotal", "ComisionCambioDivisa"]
        for col in num_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    return df


@st.cache_data(ttl=300)
def load_dividends() -> pd.DataFrame:
    supabase = init_connection()
    response = supabase.table("MovimientosDividendos").select("*").execute()
    df = pd.DataFrame(response.data)
    if not df.empty:
        df["isin"] = df["isin"].astype(str).str.strip()
        df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce")
        num_cols = ["bruto_ing", "ret_origen_ing", "ret_destino_ing", "titulos", "importe_por_titulo", "Recupera_ret_origen", "neto_ing", "Bruto_Extranjero"]
        for col in num_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    return df


def insert_transaction(payload: dict) -> None:
    supabase = init_connection()
    supabase.table("MovimientosCompraVenta").insert(payload).execute()
    load_transactions.clear()