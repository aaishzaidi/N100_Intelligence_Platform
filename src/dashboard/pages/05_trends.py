import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from src.dashboard.utils.db import get_companies, get_connection

st.title("Trend Analysis | 10-Year View")

companies_df = get_companies()
if companies_df.empty:
    st.error("No data found in database.")
    st.stop()

companies_df['search_label'] = companies_df['company_name'] + " (" + companies_df['id'] + ")"
selected_label = st.selectbox("Search Company", options=[""] + companies_df['search_label'].tolist())

if selected_label:
    ticker = selected_label.split("(")[-1].replace(")", "")
    
    with get_connection() as conn:
        df = pd.read_sql_query(f'''
            SELECT p.year, p.sales, p.net_profit, r.return_on_equity_pct, r.debt_to_equity
            FROM profitandloss p
            LEFT JOIN financial_ratios r ON p.company_id = r.company_id AND p.year = r.year
            WHERE p.company_id = '{ticker}' AND p.year != 'TTM'
            ORDER BY p.year ASC
        ''', conn)
        
    if not df.empty:
        metrics = ['sales', 'net_profit', 'return_on_equity_pct', 'debt_to_equity']
        selected_metrics = st.multiselect("Select Metrics to Overlay (Max 3)", metrics, default=['sales'])
        
        if len(selected_metrics) > 3:
            st.warning("Please select up to 3 metrics only.")
        elif len(selected_metrics) > 0:
            fig = go.Figure()
            for m in selected_metrics:
                df[f'{m}_yoy'] = df[m].pct_change() * 100
                
                fig.add_trace(go.Scatter(
                    x=df['year'], y=df[m], mode='lines+markers+text',
                    name=m,
                    text=[f"{val:+.1f}%" if pd.notnull(val) else "" for val in df[f'{m}_yoy']],
                    textposition="top center",
                    textfont=dict(size=9)
                ))
            fig.update_layout(height=600, margin=dict(t=30, b=30, l=30, r=30), hovermode='x unified')
            st.plotly_chart(fig, use_container_width=True)