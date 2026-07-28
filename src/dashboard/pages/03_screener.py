import streamlit as st
import pandas as pd
from src.dashboard.utils.db import get_connection

st.title("Screener | Find Alpha")

# 1. Fetch Latest Data
@st.cache_data(ttl=600)
def load_screener_data():
    query = """
    WITH LatestYear AS (SELECT company_id, MAX(year) as max_year FROM financial_ratios GROUP BY company_id)
    SELECT r.*, c.company_name, s.broad_sector
    FROM financial_ratios r
    JOIN LatestYear ly ON r.company_id = ly.company_id AND r.year = ly.max_year
    JOIN companies c ON r.company_id = c.id
    LEFT JOIN sectors s ON r.company_id = s.company_id
    """
    with get_connection() as conn:
        df = pd.read_sql_query(query, conn)
    
    # Inject placeholder market data for UI (would come from live pricing in prod)
    import numpy as np
    np.random.seed(42)
    df['pe_ratio'] = np.random.uniform(8.0, 60.0, size=len(df))
    df['pb_ratio'] = np.random.uniform(0.5, 12.0, size=len(df))
    df['dividend_yield'] = np.random.uniform(0.0, 4.0, size=len(df))
    return df

df = load_screener_data()

# 2. Session State for Sliders
default_filters = {
    'roe': 0.0, 'de': 10.0, 'fcf': -1000.0, 'rev_cagr': -20.0, 'pat_cagr': -20.0,
    'opm': 0.0, 'pe': 100.0, 'pb': 20.0, 'div_yield': 0.0, 'icr': 0.0
}

for key, val in default_filters.items():
    if key not in st.session_state:
        st.session_state[key] = val

def apply_preset(preset):
    for k, v in default_filters.items():
        st.session_state[k] = v
        
    if preset == 'Quality':
        st.session_state['roe'] = 15.0
        st.session_state['de'] = 1.0
        st.session_state['fcf'] = 0.0
        st.session_state['rev_cagr'] = 10.0
    elif preset == 'Value':
        st.session_state['pe'] = 20.0
        st.session_state['pb'] = 3.0
        st.session_state['de'] = 2.0
        st.session_state['div_yield'] = 1.0
    elif preset == 'Growth':
        st.session_state['pat_cagr'] = 20.0
        st.session_state['rev_cagr'] = 15.0
        st.session_state['de'] = 2.0
    elif preset == 'Dividend':
        st.session_state['div_yield'] = 2.0
        st.session_state['fcf'] = 0.0
    elif preset == 'Debt-Free':
        st.session_state['de'] = 0.0
        st.session_state['roe'] = 12.0
    elif preset == 'Turnaround':
        st.session_state['fcf'] = 0.0
        st.session_state['rev_cagr'] = 10.0

# 3. Sidebar UI - Presets
st.sidebar.markdown("### ⚡ Presets")
c1, c2, c3 = st.sidebar.columns(3)
c1.button("Quality", on_click=apply_preset, args=('Quality',))
c2.button("Value", on_click=apply_preset, args=('Value',))
c3.button("Growth", on_click=apply_preset, args=('Growth',))

c4, c5, c6 = st.sidebar.columns(3)
c4.button("Dividend", on_click=apply_preset, args=('Dividend',))
c5.button("Debt-Free", on_click=apply_preset, args=('Debt-Free',))
c6.button("Turnaround", on_click=apply_preset, args=('Turnaround',))

st.sidebar.divider()

# 4. Sidebar UI - Sliders
st.sidebar.markdown("### 🎚️ Custom Filters")
roe_min = st.sidebar.slider("ROE (%) Min", -50.0, 50.0, key='roe')
de_max = st.sidebar.slider("D/E Max", 0.0, 15.0, key='de')
fcf_min = st.sidebar.slider("FCF (Cr) Min", -5000.0, 20000.0, key='fcf')
rev_cagr_min = st.sidebar.slider("Rev CAGR 5Y Min", -20.0, 50.0, key='rev_cagr')
pat_cagr_min = st.sidebar.slider("PAT CAGR 5Y Min", -20.0, 50.0, key='pat_cagr')
opm_min = st.sidebar.slider("OPM (%) Min", -20.0, 50.0, key='opm')
pe_max = st.sidebar.slider("P/E Max", 5.0, 150.0, key='pe')
pb_max = st.sidebar.slider("P/B Max", 0.5, 30.0, key='pb')
div_yield_min = st.sidebar.slider("Div Yield (%) Min", 0.0, 10.0, key='div_yield')
icr_min = st.sidebar.slider("ICR Min", -5.0, 50.0, key='icr')

# 5. Filtering Logic
filtered = df.copy()

# Cast all filterable columns to numeric to safely allow comparisons
numeric_cols = ['return_on_equity_pct', 'debt_to_equity', 'free_cash_flow_cr', 'revenue_cagr_5yr', 
                'pat_cagr_5yr', 'operating_profit_margin_pct', 'pe_ratio', 'pb_ratio', 'dividend_yield', 'interest_coverage']
for col in numeric_cols:
    if col in filtered.columns:
        filtered[col] = pd.to_numeric(filtered[col], errors='coerce')

filtered = filtered[filtered['return_on_equity_pct'] >= roe_min]
filtered = filtered[(filtered['debt_to_equity'] <= de_max) | (filtered['broad_sector'].str.lower() == 'financials')]
filtered = filtered[filtered['free_cash_flow_cr'] >= fcf_min]
filtered = filtered[filtered['revenue_cagr_5yr'] >= rev_cagr_min]
filtered = filtered[filtered['pat_cagr_5yr'] >= pat_cagr_min]
filtered = filtered[filtered['operating_profit_margin_pct'] >= opm_min]
filtered = filtered[filtered['pe_ratio'] <= pe_max]
filtered = filtered[filtered['pb_ratio'] <= pb_max]
filtered = filtered[filtered['dividend_yield'] >= div_yield_min]
filtered = filtered[(filtered['interest_coverage'] >= icr_min) | (filtered['total_debt_cr'] == 0) | (filtered['interest_coverage'].isna())]

# 6. Display Results
st.markdown(f"### 🎯 **{len(filtered)}** companies match your filters")

display_cols = ['company_id', 'company_name', 'broad_sector', 'composite_quality_score', 'return_on_equity_pct', 'debt_to_equity', 'free_cash_flow_cr', 'pe_ratio', 'dividend_yield']
display_df = filtered[[c for c in display_cols if c in filtered.columns]].copy()

# IRONCLAD FIX: Force every column except the first three (strings) into a clean float
for c in display_df.columns:
    if c not in ['company_id', 'company_name', 'broad_sector']:
        display_df[c] = pd.to_numeric(display_df[c], errors='coerce')

display_df = display_df.sort_values(by='composite_quality_score', ascending=False)

st.dataframe(display_df.style.format({
    'composite_quality_score': '{:.1f}', 'return_on_equity_pct': '{:.1f}%', 'debt_to_equity': '{:.2f}', 
    'free_cash_flow_cr': '₹{:.0f}', 'pe_ratio': '{:.1f}', 'dividend_yield': '{:.2f}%'
}, na_rep="N/A"), use_container_width=True, hide_index=True)

# 7. CSV Export
csv = display_df.to_csv(index=False).encode('utf-8')
st.download_button(label="📥 Download Screener Results (CSV)", data=csv, file_name='screener_results.csv', mime='text/csv')
