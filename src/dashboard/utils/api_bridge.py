import requests
import pandas as pd
import streamlit as st

API_URL = "http://127.0.0.1:8000/api/v1"

@st.cache_data(ttl=300)
def get_companies():
    """Replaces the old DB get_companies function."""
    try:
        res = requests.get(f"{API_URL}/companies", timeout=5)
        if res.status_code == 200:
            return pd.DataFrame(res.json())
    except requests.exceptions.RequestException:
        st.error("API Connection Error. Ensure Uvicorn is running.")
    return pd.DataFrame()

@st.cache_data(ttl=300)
def get_sectors():
    """Replaces the old DB get_sectors function."""
    try:
        res = requests.get(f"{API_URL}/sectors", timeout=5)
        if res.status_code == 200:
            return pd.DataFrame(res.json())
    except requests.exceptions.RequestException:
        pass
    return pd.DataFrame()
    
def get_connection():
    """
    Warning shim: If your old code used raw SQL via get_connection(), 
    it will need to be refactored to use an API endpoint instead.
    """
    st.warning("Direct database connections are deprecated. Please use the API.")
    return None
