import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np
from src.dashboard.utils.db import get_connection

st.title("Sector Analysis | Peer Positioning")

@st.cache_data(ttl=600)
def load_sector_data():
    query = '''
    WITH LatestYear AS (SELECT company_id, MAX(year) as max_year FROM financial_ratios GROUP BY company_id)
    SELECT r.company_id, c.company_name, s.broad_sector, s.sub_sector, p.sales, r.return_on_equity_pct
    FROM financial_ratios r
    JOIN LatestYear ly ON r.company_id = ly.company_id AND r.year = ly.max_year
    JOIN companies c ON r.company_id = c.id
    LEFT JOIN sectors s ON r.company_id = s.company_id
    LEFT JOIN profitandloss p ON r.company_id = p.company_id AND p.year = r.year
    '''
    with get_connection() as conn:
        df = pd.read_sql_query(query, conn)
    
    # Placeholder for Market Cap (driving bubble size)
    np.random.seed(42)
    df['market_cap'] = df['sales'] * np.random.uniform(1.5, 10.0, size=len(df))
    return df.dropna(subset=['sales', 'return_on_equity_pct', 'broad_sector'])

df = load_sector_data()
sectors = df['broad_sector'].unique().tolist()

selected_sector = st.selectbox("Select Sector", sectors)
sector_df = df[df['broad_sector'] == selected_sector].copy()

if not sector_df.empty:
    st.markdown(f"### {selected_sector} Landscape")
    fig = px.scatter(
        sector_df, x="sales", y="return_on_equity_pct", size="market_cap", color="sub_sector",
        hover_name="company_name", text="company_name", size_max=60,
        labels={"sales": "Revenue (Cr)", "return_on_equity_pct": "ROE (%)"}
    )
    fig.update_traces(textposition='top center')
    fig.update_layout(height=600)
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("### Sub-Sector Medians")
    medians = sector_df.groupby('sub_sector')[['sales', 'return_on_equity_pct']].median().reset_index()
    fig_bar = px.bar(medians, x='sub_sector', y='return_on_equity_pct', color='sub_sector', text_auto='.1f')
    st.plotly_chart(fig_bar, use_container_width=True)