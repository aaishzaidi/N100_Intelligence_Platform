import streamlit as st

# Must be the first Streamlit command
st.set_page_config(
    page_title="Nifty 100 Analytics", 
    layout="wide", 
    initial_sidebar_state="expanded"
)

st.title("Welcome to Nifty 100 Intelligence Platform")
st.markdown("""
Select a module from the sidebar to begin:
* **Home:** Market overview and top KPIs
* **Profile:** Deep dive into individual companies
* **Screener:** Filter and find specific equities
* **Peers:** Relative sector benchmarking
""")
