import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from src.dashboard.utils.db import get_companies, get_sectors, get_pl, get_connection

st.title("Company Profile")

# 1. Search Box
companies_df = get_companies()
if companies_df.empty:
    st.error("No companies found in database.")
    st.stop()

# Create a display format like "Reliance Industries Ltd (RELIANCE)"
companies_df['search_label'] = companies_df['company_name'] + " (" + companies_df['id'] + ")"
selected_label = st.selectbox("Search Company or Ticker", options=[""] + companies_df['search_label'].tolist())

if selected_label:
    # Extract the ticker ID from the parentheses
    ticker = selected_label.split("(")[-1].replace(")", "")
    
    comp_info = companies_df[companies_df['id'] == ticker].iloc[0]
    sectors_df = get_sectors()
    sector_info = sectors_df[sectors_df['company_id'] == ticker]
    
    broad_sector = sector_info['broad_sector'].iloc[0] if not sector_info.empty else "Unknown"
    sub_sector = sector_info['sub_sector'].iloc[0] if not sector_info.empty else "Unknown"

    # 2. Company Card
    st.markdown(f"## {comp_info['company_name']}")
    st.markdown(f"**Ticker:** `{ticker}` | **Sector:** {broad_sector} | **Sub-Sector:** {sub_sector}")
    
    # 3. Fetch latest metrics
    with get_connection() as conn:
        ratios_df = pd.read_sql_query(f"SELECT * FROM financial_ratios WHERE company_id = '{ticker}' ORDER BY year DESC", conn)
        pl_df = pd.read_sql_query(f"SELECT * FROM profitandloss WHERE company_id = '{ticker}' AND year != 'TTM' ORDER BY year ASC", conn)
        
    if ratios_df.empty:
        st.warning("Ticker not found — please try another or check data availability.")
        st.stop()
        
    latest = ratios_df.iloc[0]
    
    # 4. KPI Tiles
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("ROE", f"{latest.get('return_on_equity_pct', 0):.1f}%")
    # For ROCE, it might be in companies table or ratios, safely get it:
    roce = comp_info.get('roce_percentage', latest.get('roce_percentage', 0))
    c2.metric("ROCE", f"{roce:.1f}%" if pd.notnull(roce) else "N/A")
    c3.metric("Net Margin", f"{latest.get('net_profit_margin_pct', 0):.1f}%")
    c4.metric("D/E Ratio", f"{latest.get('debt_to_equity', 0):.2f}")
    c5.metric("Rev CAGR (5Y)", f"{latest.get('revenue_cagr_5yr', 0):.1f}%")
    c6.metric("FCF (Latest)", f"₹{latest.get('free_cash_flow_cr', 0):,.0f}")

    st.divider()

    # 5. Charts
    col_bar, col_line = st.columns(2)
    
    with col_bar:
        st.markdown("### 10-Year Revenue & Net Profit")
        if not pl_df.empty:
            fig_bar = go.Figure()
            fig_bar.add_trace(go.Bar(x=pl_df['year'], y=pl_df['sales'], name='Revenue (Cr)', marker_color='royalblue'))
            fig_bar.add_trace(go.Bar(x=pl_df['year'], y=pl_df['net_profit'], name='Net Profit (Cr)', marker_color='seagreen'))
            fig_bar.update_layout(barmode='group', margin=dict(t=0, b=0, l=0, r=0), legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01))
            st.plotly_chart(fig_bar, use_container_width=True)
        else:
            st.info("P&L data missing.")

    with col_line:
        st.markdown("### ROE & Return Trends")
        if not ratios_df.empty:
            # Sort ascending for plotting
            plot_ratios = ratios_df.sort_values(by='year')
            fig_line = go.Figure()
            fig_line.add_trace(go.Scatter(x=plot_ratios['year'], y=plot_ratios['return_on_equity_pct'], mode='lines+markers', name='ROE %', line=dict(color='darkorange', width=3)))
            fig_line.update_layout(margin=dict(t=0, b=0, l=0, r=0), legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01))
            st.plotly_chart(fig_line, use_container_width=True)

    st.divider()
    
    # 6. Automated Pros & Cons
    st.markdown("### Quick Strengths & Weaknesses")
    p_col, c_col = st.columns(2)
    
    with p_col:
        if latest.get('return_on_equity_pct', 0) > 15:
            st.markdown("✅ **High Profitability:** ROE is consistently above 15%.")
        if latest.get('revenue_cagr_5yr', 0) > 10:
            st.markdown("✅ **Strong Growth:** Double-digit revenue CAGR over 5 years.")
        if latest.get('debt_to_equity', 1) < 0.5:
            st.markdown("✅ **Low Leverage:** Minimal debt on the balance sheet.")
        if latest.get('free_cash_flow_cr', 0) > 0:
            st.markdown("✅ **Cash Generative:** Positive Free Cash Flow in the latest year.")
            
    with c_col:
        if latest.get('return_on_equity_pct', 0) < 10:
            st.markdown("❌ **Low Returns:** ROE is lagging below 10%.")
        if latest.get('revenue_cagr_5yr', 0) < 5:
            st.markdown("❌ **Stagnant Top-line:** 5-Year Revenue growth is sluggish.")
        if latest.get('debt_to_equity', 0) > 2.0 and broad_sector != 'Financials':
            st.markdown("❌ **High Debt:** Highly leveraged balance sheet.")
        if latest.get('free_cash_flow_cr', 0) < 0:
            st.markdown("❌ **Cash Burn:** Negative Free Cash Flow reported recently.")
else:
    st.info("👈 Please select a company from the dropdown to view its profile.")
