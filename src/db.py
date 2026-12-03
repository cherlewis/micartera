import streamlit as st
import pandas as pd
from supabase import create_client, Client

@st.cache_resource
def init_connection() -> Client:
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)

@st.cache_data(ttl=300)
def load_transactions() -> pd.DataFrame:
    supabase = init_connection()
    response = supabase.table("MovimientosCompraVenta").select("*").execute()
    df = pd.DataFrame(response.data)
    if not df.empty:
        df["FechaEjecucion"] = pd.to_datetime(df["FechaEjecucion"])
        num_cols = ["Titulos", "Precio", "ImporteOperacion", "TotalComision", "ImporteTotal"]
        for col in num_cols:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    return df

@st.cache_data(ttl=300)
def load_dividends() -> pd.DataFrame:
    supabase = init_connection()
    response = supabase.table("MovimientosDividendos").select("*").execute()
    df = pd.DataFrame(response.data)
    if not df.empty:
        df["fecha"] = pd.to_datetime(df["fecha"])
        num_cols = ["bruto_ing", "ret_origen_ing", "ret_destino_ing", "neto_ing", "Recupera_ret_origen"]
        for col in num_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    return df
