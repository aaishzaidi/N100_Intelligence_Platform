import streamlit as st
import pandas as pd
import requests
from src.dashboard.utils.db import get_companies

st.title("Annual Reports | Document Library")

companies_df = get_companies()
if companies_df.empty:
    st.stop()

companies_df['search_label'] = companies_df['company_name'] + " (" + companies_df['id'] + ")"
selected_label = st.selectbox("Search Company", options=[""] + companies_df['search_label'].tolist())

if selected_label:
    ticker = selected_label.split("(")[-1].replace(")", "")
    st.markdown(f"### Reports for {ticker}")
    
    years = ['2023-24', '2022-23', '2021-22']
    
    for year in years:
        col1, col2, col3 = st.columns([2, 6, 2])
        col1.write(f"**FY {year}**")
        
        if year == '2021-22':
            mock_url = "https://www.bseindia.com/invalid_path/report.pdf"
        else:
            mock_url = "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf"
            
        try:
            res = requests.head(mock_url, timeout=2)
            is_valid = res.status_code == 200
        except:
            is_valid = False
            
        if is_valid:
            col2.markdown(f"[📄 Download Annual Report PDF]({mock_url})")
            col3.success("Available")
        else:
            col2.write("URL: Not found on Exchange")
            col3.error("Report unavailable (404)")
            
        st.divider()