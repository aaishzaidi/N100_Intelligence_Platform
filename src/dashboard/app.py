import streamlit as st
import requests
import pandas as pd

# Configure the page
st.set_page_config(page_title="Nifty 100 Intelligence", layout="wide")
API_URL = "http://127.0.0.1:8000/api/v1"

st.title("📊 Nifty 100 Intelligence Platform")
st.markdown("---")

# Sidebar Navigation
menu = st.sidebar.radio("Navigation", ["🏢 Company Explorer", "🎯 Dynamic Screener", "📈 Sector Analysis"])

if menu == "🏢 Company Explorer":
    st.header("Company Explorer")
    
    try:
        res = requests.get(f"{API_URL}/companies")
        if res.status_code == 200:
            df = pd.DataFrame(res.json())
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.error("Failed to fetch companies from API.")
    except requests.exceptions.ConnectionError:
        st.error("🚨 CRITICAL ERROR: Could not connect to FastAPI. Is Uvicorn running on Port 8000?")

elif menu == "🎯 Dynamic Screener":
    st.header("Dynamic Screener")
    
    col1, col2 = st.columns(2)
    with col1:
        min_roe = st.slider("Minimum Return on Equity (ROE %)", 0.0, 40.0, 15.0)
    with col2:
        max_de = st.slider("Maximum Debt-to-Equity", 0.0, 3.0, 1.0)
        
    if st.button("Run Screener", type="primary"):
        res = requests.get(f"{API_URL}/screener", params={"min_roe": min_roe, "max_de": max_de})
        if res.status_code == 200:
            data = res.json()
            st.success(f"Found {data['count']} companies matching your criteria!")
            if data['count'] > 0:
                st.dataframe(pd.DataFrame(data['results']), use_container_width=True, hide_index=True)

elif menu == "📈 Sector Analysis":
    st.header("Sector Analysis")
    res = requests.get(f"{API_URL}/sectors")
    if res.status_code == 200:
        df = pd.DataFrame(res.json())
        st.dataframe(df, use_container_width=True, hide_index=True)