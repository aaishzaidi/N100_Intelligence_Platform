import streamlit as st

# Must be the first Streamlit command
st.set_page_config(
    page_title="Nifty 100 Analytics", 
    layout="wide", 
    initial_sidebar_state="expanded",
    page_icon=""
)

# 1. Hero Section
st.title(" Nifty 100 Intelligence Platform")
st.markdown("### Institutional-Grade Equity Screening & Analysis")
st.divider()

# 2. Introduction
st.markdown("""
Welcome to the ultimate quantitative analysis engine for the Nifty 100 universe. 
This platform aggregates 10 years of financial data, synthesizes complex capital allocation patterns, 
and ranks companies against their peers using advanced percentile modeling.
""")
st.write("") # Spacer

# 3. Feature Grid
st.markdown("###  Core Modules")
col1, col2 = st.columns(2)

with col1:
    st.info(" Market & Profile (Screens 1-2)  \nGet a macro view of the Nifty 100 landscape and dive deep into individual 10-year company financials with automated strength/weakness detection.")
    st.success(" Screener & Peers (Screens 3-4)  \nFilter the universe using 10 custom metrics or predefined institutional presets. Benchmark companies against their sector peers using interactive radar charts.")

with col2:
    st.warning(" Trends & Sectors (Screens 5-6)  \nOverlay multiple financial metrics to spot long-term trajectories, and map out competitive sector landscapes based on Revenue and ROE.")
    st.error(" Capital & Reports (Screens 7-8) \nAnalyze how management allocates cash through interactive treemaps, and instantly access a library of annual reports.")

st.divider()

# 4. Call to Action
st.markdown("""
👈 **To begin, select a module from the sidebar menu.** 

*Tip: Start with the **Home** page for a macroeconomic snapshot, or jump straight into the **Screener** to hunt for alpha.*
""")