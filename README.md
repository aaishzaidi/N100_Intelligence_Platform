# Nifty 100 Intelligence Platform

An institutional-grade equity screening and quantitative analysis platform built in Python and Streamlit. This engine aggregates 10 years of financial data, synthesizes complex capital allocation patterns, computes sector-relative rankings, and provides an interactive front-end for rapid equity research.

## 🚀 How to Run the Dashboard

1. **Install Dependencies:**
   Ensure you have the required libraries installed:
   ```bash
   pip install pandas numpy sqlite3 plotly streamlit requests openpyxl

2. **Launch the Application:**
From the root directory of the project, start the Streamlit server:
bash
    python -m streamlit run src/dashboard/app.py

*The dashboard will automatically open in your default web browser at `http://localhost:8501`.*

## 📊 Dashboard Modules (8 Screens)

* **01. Home:** A macroeconomic snapshot of the Nifty 100 universe featuring 6 core KPI tiles, a sector distribution donut chart, and a live leaderboard of the Top 5 Quality Compounders.
* **02. Company Profile:** A deep-dive view for individual tickers. Features 10-year Revenue/Profit bar charts, ROE trend lines, and an automated algorithm that flags fundamental Strengths (✅) and Weaknesses (❌).
* **03. Screener:** An interactive alpha-generation tool with 10 customizable metric sliders. Includes 6 institutional presets (Quality, Value, Growth, Dividend, Debt-Free, Turnaround) and 1-click CSV export.
* **04. Peers:** A relative-value benchmarking tool that uses an interactive 8-axis Plotly Radar Chart to overlay a selected company against its sector median (50th percentile).
* **05. Trends:** A longitudinal analysis screen allowing users to overlay up to 3 financial metrics on a single 10-year chart, featuring automated Year-over-Year (YoY) percentage annotations.
* **06. Sectors:** A competitive landscape mapper. Uses a dynamic bubble chart (Revenue vs. ROE, sized by Market Cap) to visualize sub-sector positioning.
* **07. Capital Allocation:** An interactive treemap that categorizes the entire Nifty 100 universe into 8 distinct behavioral patterns based on Free Cash Flow, CFO, and Debt metrics.
* **08. Annual Reports:** A mock document library demonstrating live URL pinging and dynamic 404 error-handling badges for missing Exchange filings.

## 🧮 Valuation Engine (`src/analytics/valuation.py`)
A standalone valuation module that computes Free Cash Flow (FCF) Yields and flags companies as **Discount**, **Caution**, or **Fair** based on sector median P/E divergence. Outputs are generated in the `output/` directory (`valuation_summary.xlsx` and `valuation_flags.csv`).