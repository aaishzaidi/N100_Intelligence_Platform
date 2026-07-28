import sqlite3
import pandas as pd
import streamlit as st

DB_PATH = "data/nifty100.db"

def get_connection():
    return sqlite3.connect(DB_PATH)

@st.cache_data(ttl=600)
def get_companies():
    with get_connection() as conn:
        return pd.read_sql_query("SELECT * FROM companies", conn)

@st.cache_data(ttl=600)
def get_ratios(ticker, year=None):
    with get_connection() as conn:
        query = f"SELECT * FROM financial_ratios WHERE company_id = '{ticker}'"
        if year:
            query += f" AND year = '{year}'"
        return pd.read_sql_query(query, conn)

@st.cache_data(ttl=600)
def get_pl(ticker):
    with get_connection() as conn:
        return pd.read_sql_query(f"SELECT * FROM profitandloss WHERE company_id = '{ticker}'", conn)

@st.cache_data(ttl=600)
def get_bs(ticker):
    with get_connection() as conn:
        return pd.read_sql_query(f"SELECT * FROM balancesheet WHERE company_id = '{ticker}'", conn)

@st.cache_data(ttl=600)
def get_cf(ticker):
    with get_connection() as conn:
        return pd.read_sql_query(f"SELECT * FROM cashflow WHERE company_id = '{ticker}'", conn)

@st.cache_data(ttl=600)
def get_sectors():
    with get_connection() as conn:
        return pd.read_sql_query("SELECT * FROM sectors", conn)

@st.cache_data(ttl=600)
def get_peers(group_name):
    with get_connection() as conn:
        return pd.read_sql_query(f"SELECT * FROM peer_percentiles WHERE peer_group_name = '{group_name}'", conn)

@st.cache_data(ttl=600)
def get_valuation(ticker):
    # Stub for Day 26 Valuation Module
    return pd.DataFrame()
