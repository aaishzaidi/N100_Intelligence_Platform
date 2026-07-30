import streamlit as st
import pandas as pd
import plotly.express as px
from src.dashboard.utils.db import get_connection

st.title("Capital Allocation | Cashflow Map")

@st.cache_data(ttl=600)
def load_capital_data():
    query = '''
    WITH LatestYear AS (SELECT company_id, MAX(year) as max_year FROM financial_ratios GROUP BY company_id)
    SELECT r.company_id, c.company_name, s.broad_sector, r.free_cash_flow_cr, r.cash_from_operations_cr, r.debt_to_equity
    FROM financial_ratios r
    JOIN LatestYear ly ON r.company_id = ly.company_id AND r.year = ly.max_year
    JOIN companies c ON r.company_id = c.id
    LEFT JOIN sectors s ON r.company_id = s.company_id
    '''
    with get_connection() as conn:
        df = pd.read_sql_query(query, conn)
        
    def classify_pattern(row):
        cfo = 0 if pd.isna(row.get('cash_from_operations_cr')) else row.get('cash_from_operations_cr')
        fcf = 0 if pd.isna(row.get('free_cash_flow_cr')) else row.get('free_cash_flow_cr')
        de = 0 if pd.isna(row.get('debt_to_equity')) else row.get('debt_to_equity')
        
        if cfo > 0 and fcf > 0 and de < 0.5: return "1. Self-Funded Compounder"
        if cfo > 0 and fcf > 0 and de >= 0.5: return "2. Leveraged Cash Cow"
        if cfo > 0 and fcf < 0 and de < 1.0: return "3. Aggressive Reinvestment"
        if cfo > 0 and fcf < 0 and de >= 1.0: return "4. Debt-Fueled Expansion"
        if cfo <= 0 and fcf < 0 and de < 0.5: return "5. Cash Burner (Safe Balance Sheet)"
        if cfo <= 0 and fcf < 0 and de >= 0.5: return "6. High Risk / Distress"
        if cfo > 0 and fcf == 0: return "7. Balanced Maintenance"
        return "8. Unclassified"
        
    df['allocation_pattern'] = df.apply(classify_pattern, axis=1)
    df['size'] = df['cash_from_operations_cr'].abs().clip(lower=100)
    return df

df = load_capital_data()

fig = px.treemap(
    df, path=[px.Constant("All Companies"), 'allocation_pattern', 'broad_sector', 'company_name'],
    values='size', color='allocation_pattern',
    hover_data=['cash_from_operations_cr', 'free_cash_flow_cr']
)
fig.update_layout(margin=dict(t=20, l=0, r=0, b=0), height=700)
st.plotly_chart(fig, use_container_width=True)

st.markdown("### Companies by Pattern")
selected_pattern = st.selectbox("Filter Pattern", df['allocation_pattern'].sort_values().unique())
display_df = df[df['allocation_pattern'] == selected_pattern][['company_name', 'broad_sector', 'cash_from_operations_cr', 'free_cash_flow_cr', 'debt_to_equity']]
st.dataframe(display_df, use_container_width=True, hide_index=True)