import streamlit as st
import pandas as pd
import plotly.express as px
import sqlite3
from src.dashboard.utils.db import get_companies, get_sectors, get_connection

st.title("Home | Market Overview")

# 1. Sidebar Year Selector
st.sidebar.header("Global Filters")
# Fetch available years dynamically
with get_connection() as conn:
    years_df = pd.read_sql_query("SELECT DISTINCT year FROM financial_ratios WHERE year != 'TTM' ORDER BY year DESC", conn)

available_years = years_df['year'].tolist() if not years_df.empty else ['2024-03']
selected_year = st.sidebar.selectbox("Select Financial Year", available_years)

# 2. Fetch Data for the selected year
with get_connection() as conn:
    ratios_df = pd.read_sql_query(f"SELECT * FROM financial_ratios WHERE year = '{selected_year}'", conn)
    companies_df = get_companies()
    sectors_df = get_sectors()

if ratios_df.empty:
    st.warning(f"No financial data available for {selected_year}.")
else:
    # 3. Calculate Summary KPIs
    avg_roe = ratios_df['return_on_equity_pct'].mean()
    median_de = ratios_df['debt_to_equity'].median()
    total_companies = len(companies_df)
    median_rev_cagr = ratios_df['revenue_cagr_5yr'].median()
    debt_free_count = len(ratios_df[ratios_df['total_debt_cr'] == 0])
    
    # We'll use a placeholder for P/E until the Day 26 Valuation module is done
    median_pe = 22.5 

    # 4. Display KPI Tiles
    st.markdown("### Nifty 100 Snapshot")
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Average ROE", f"{avg_roe:.1f}%" if pd.notnull(avg_roe) else "N/A")
    c2.metric("Median P/E", f"{median_pe}")
    c3.metric("Median D/E", f"{median_de:.2f}" if pd.notnull(median_de) else "N/A")
    c4.metric("Total Companies", f"{total_companies}")
    c5.metric("Median Rev CAGR (5y)", f"{median_rev_cagr:.1f}%" if pd.notnull(median_rev_cagr) else "N/A")
    c6.metric("Debt-Free Cos", f"{debt_free_count}")

    st.divider()

    # 5. Charts and Tables Layout
    col_chart, col_table = st.columns([1, 1])

    with col_chart:
        st.markdown("### Sector Breakdown")
        if not sectors_df.empty:
            sector_counts = sectors_df['broad_sector'].value_counts().reset_index()
            sector_counts.columns = ['Sector', 'Count']
            fig = px.pie(sector_counts, names='Sector', values='Count', hole=0.4)
            fig.update_layout(margin=dict(t=0, b=0, l=0, r=0))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Sector data not available.")

    with col_table:
        st.markdown("### Top 5 Companies (Quality Score)")
        # Calculate a quick composite score for display if not saved in DB directly
        ratios_df['composite_score'] = (ratios_df['return_on_equity_pct'] * 0.4) + (ratios_df['revenue_cagr_5yr'] * 0.4) - (ratios_df['debt_to_equity'] * 10)
        
        top_5 = ratios_df.sort_values(by='composite_score', ascending=False).head(5)
        # Merge with company names
        top_5 = top_5.merge(companies_df, left_on='company_id', right_on='id', how='left')
        
        display_df = top_5[['company_name', 'return_on_equity_pct', 'debt_to_equity', 'revenue_cagr_5yr']].copy()
        display_df.columns = ['Company', 'ROE (%)', 'D/E', 'Rev CAGR 5Y (%)']
        st.dataframe(display_df.style.format({
            'ROE (%)': '{:.1f}%',
            'D/E': '{:.2f}',
            'Rev CAGR 5Y (%)': '{:.1f}%'
        }), use_container_width=True, hide_index=True)