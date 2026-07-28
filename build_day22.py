import os

# 1. Create Directories
directories = [
    "src/dashboard/pages",
    "src/dashboard/utils"
]
for d in directories:
    os.makedirs(d, exist_ok=True)

# 2. Write db.py (The Cached Database Connector)
db_code = '''import sqlite3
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
'''
with open("src/dashboard/utils/db.py", "w") as f:
    f.write(db_code)

# 3. Write app.py (Entry Point)
app_code = '''import streamlit as st

# Must be the first Streamlit command
st.set_page_config(
    page_title="Nifty 100 Analytics", 
    layout="wide", 
    initial_sidebar_state="expanded"
)

st.title("Welcome to Nifty 100 Intelligence Platform")
st.markdown("""
Select a module from the sidebar to begin:
* **Home:** Market overview and top KPIs
* **Profile:** Deep dive into individual companies
* **Screener:** Filter and find specific equities
* **Peers:** Relative sector benchmarking
""")
'''
with open("src/dashboard/app.py", "w") as f:
    f.write(app_code)

# 4. Create the 8 blank pages
pages = [
    "01_home.py", "02_profile.py", "03_screener.py", "04_peers.py",
    "05_trends.py", "06_sectors.py", "07_capital.py", "08_reports.py"
]
for page in pages:
    with open(f"src/dashboard/pages/{page}", "w") as f:
        title = page.replace('.py', '').split('_')[1].title()
        f.write(f"import streamlit as st\n\nst.title('{title} Module')\n")

print("SUCCESS: Day 22 Streamlit scaffold generated!")