import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from src.dashboard.utils.db import get_connection

st.title("Peer Comparison | Relative Value")

@st.cache_data(ttl=600)
def get_peer_groups():
    with get_connection() as conn:
        return pd.read_sql_query("SELECT DISTINCT peer_group_name FROM peer_percentiles", conn)['peer_group_name'].tolist()

groups = get_peer_groups()
if not groups:
    st.error("No peer groups found. Did you run Day 18 Peer Engine?")
    st.stop()

# 1. Selection
selected_group = st.selectbox("Select Peer Group (Sector)", groups)

@st.cache_data(ttl=600)
def get_sector_data(group):
    # FIX: Removed the global MAX(year) filter. 
    # p.year = r.year is all we need since peer_percentiles already holds the latest data.
    query = f"""
    SELECT c.company_name, p.company_id, p.metric, p.percentile_rank, r.return_on_equity_pct, 
           c.roce_percentage, r.net_profit_margin_pct, r.debt_to_equity, r.free_cash_flow_cr, 
           r.pat_cagr_5yr, r.revenue_cagr_5yr, r.interest_coverage
    FROM peer_percentiles p
    JOIN companies c ON p.company_id = c.id
    JOIN financial_ratios r ON p.company_id = r.company_id AND p.year = r.year
    WHERE p.peer_group_name = '{group}'
    """
    with get_connection() as conn:
        return pd.read_sql_query(query, conn)

df = get_sector_data(selected_group)

if not df.empty:
    companies = df['company_name'].unique().tolist()
    selected_company = st.selectbox("Highlight Company in Radar", companies)

    st.divider()
    col1, col2 = st.columns([1.2, 1])

    # 2. Interactive Radar Chart
    with col1:
        st.markdown(f"### {selected_company} vs Sector Median")
        
        comp_df = df[df['company_name'] == selected_company]
        
        # The 8 metrics for the radar axes
        metrics = ['return_on_equity_pct', 'roce_percentage', 'net_profit_margin_pct', 'debt_to_equity', 
                   'free_cash_flow_cr', 'pat_cagr_5yr', 'revenue_cagr_5yr', 'interest_coverage']
        labels = ['ROE', 'ROCE', 'NPM', 'D/E (Inv)', 'FCF', 'PAT CAGR', 'Rev CAGR', 'ICR']
        
        comp_vals = []
        for m in metrics:
            val = comp_df[comp_df['metric'] == m]['percentile_rank'].values
            comp_vals.append(val[0] * 100 if len(val) > 0 else 50.0)

        # Close the loop for the radar polygon
        comp_vals += comp_vals[:1]
        angles = labels + [labels[0]]
        benchmark = [50] * 9  # 8 metrics + 1 closing point

        fig = go.Figure()
        # Benchmark (50th Percentile)
        fig.add_trace(go.Scatterpolar(r=benchmark, theta=angles, mode='lines', name='Sector Median (50th Pct)', line=dict(color='grey', dash='dash')))
        # Company
        fig.add_trace(go.Scatterpolar(r=comp_vals, theta=angles, fill='toself', name=selected_company, line=dict(color='royalblue')))

        fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 100])), margin=dict(t=40, b=40, l=40, r=40))
        st.plotly_chart(fig, use_container_width=True)

    # 3. Sector KPI Table
    with col2:
        st.markdown("### Raw Metric Comparison")
        
        # Extract raw metrics and drop duplicates (since df is long-format for percentiles)
        raw_table = df[['company_name', 'return_on_equity_pct', 'debt_to_equity', 'revenue_cagr_5yr', 'interest_coverage']].drop_duplicates()
        raw_table.columns = ['Company', 'ROE (%)', 'D/E', 'Rev CAGR (%)', 'ICR']
        
        # Ensure safe numeric conversion before median
        for col in ['ROE (%)', 'D/E', 'Rev CAGR (%)', 'ICR']:
            raw_table[col] = pd.to_numeric(raw_table[col], errors='coerce')
        
        # Add median row
        median_row = pd.DataFrame([{
            'Company': '⭐ SECTOR MEDIAN',
            'ROE (%)': raw_table['ROE (%)'].median(),
            'D/E': raw_table['D/E'].median(),
            'Rev CAGR (%)': raw_table['Rev CAGR (%)'].median(),
            'ICR': raw_table['ICR'].median()
        }])
        raw_table = pd.concat([raw_table, median_row], ignore_index=True)
        
        def highlight_median(s):
            return ['background-color: #ffeb9c; font-weight: bold; color: black' if s['Company'] == '⭐ SECTOR MEDIAN' else '' for _ in s]
        
        st.dataframe(raw_table.style.apply(highlight_median, axis=1).format({
            'ROE (%)': '{:.1f}%', 'D/E': '{:.2f}', 'Rev CAGR (%)': '{:.1f}%', 'ICR': '{:.2f}'
        }, na_rep="N/A"), use_container_width=True, hide_index=True)
else:
    st.warning("No data found for this sector.")