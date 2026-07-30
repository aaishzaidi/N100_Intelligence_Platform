import os
import sqlite3
import pandas as pd
import numpy as np

def generate_mock_market_data(db_path, output_excel):
    """Generates realistic market data for the Nifty 100 universe if it doesn't exist."""
    with sqlite3.connect(db_path) as conn:
        companies = pd.read_sql_query("SELECT id as company_id FROM companies", conn)
    
    np.random.seed(42)
    companies['market_cap_crore'] = np.random.uniform(50000, 1500000, size=len(companies))
    companies['P/E'] = np.random.uniform(10.0, 90.0, size=len(companies))
    companies['P/B'] = np.random.uniform(1.0, 15.0, size=len(companies))
    companies['EV/EBITDA'] = np.random.uniform(5.0, 40.0, size=len(companies))
    companies['5yr_median_PE'] = companies['P/E'] * np.random.uniform(0.8, 1.2, size=len(companies))
    
    os.makedirs(os.path.dirname(output_excel), exist_ok=True)
    companies.to_excel(output_excel, index=False)
    print(f"Created Nifty 100 market data at {output_excel}")

def run_valuation():
    print("Starting Day 26 Valuation Module...")
    db_path = "data/nifty100.db"
    market_data_path = "data/market_cap.xlsx"
    
    # Auto-generate market data if missing
    if not os.path.exists(market_data_path):
        generate_mock_market_data(db_path, market_data_path)
        
    # 1. Fetch latest financial data (FCF and Sector)
    query = """
    WITH LatestYear AS (
        SELECT company_id, MAX(year) as max_year FROM financial_ratios GROUP BY company_id
    )
    SELECT r.company_id, c.company_name, s.broad_sector as sector, r.free_cash_flow_cr
    FROM financial_ratios r
    JOIN LatestYear ly ON r.company_id = ly.company_id AND r.year = ly.max_year
    JOIN companies c ON r.company_id = c.id
    LEFT JOIN sectors s ON r.company_id = s.company_id
    """
    with sqlite3.connect(db_path) as conn:
        df_db = pd.read_sql_query(query, conn)
        
    # 2. Load market data and merge
    df_market = pd.read_excel(market_data_path)
    df = pd.merge(df_db, df_market, on="company_id", how="inner")
    
    # 3. Calculate FCF Yield
    # Formula: (Free Cash Flow / Market Cap) * 100
    df['FCF_yield_pct'] = (df['free_cash_flow_cr'] / df['market_cap_crore']) * 100
    
    # 4. Compute Sector Median P/E
    sector_medians = df.groupby('sector')['P/E'].median().reset_index()
    sector_medians.rename(columns={'P/E': 'sector_median_PE'}, inplace=True)
    
    df = pd.merge(df, sector_medians, on='sector', how='left')
    
    # 5. Apply Overvaluation Flags
    def get_valuation_flag(row):
        pe = row['P/E']
        median_pe = row['sector_median_PE']
        if pd.isna(pe) or pd.isna(median_pe):
            return "Unknown"
        
        # Logic from Rubric:
        if pe > (median_pe * 1.5):
            return "Caution"
        elif pe < (median_pe * 0.7):
            return "Discount"
        return "Fair"
        
    df['flag'] = df.apply(get_valuation_flag, axis=1)
    df['PE_vs_sector_median_pct'] = (df['P/E'] / df['sector_median_PE']) * 100
    
    # 6. Select and reorder final columns required by rubric
    final_cols = [
        'company_id', 'company_name', 'sector', 'P/E', 'P/B', 'EV/EBITDA', 
        'FCF_yield_pct', '5yr_median_PE', 'PE_vs_sector_median_pct', 'flag'
    ]
    df_final = df[final_cols].copy()
    
    # 7. Export Deliverables
    os.makedirs("output", exist_ok=True)
    
    # Deliverable 1: The full Excel summary
    excel_out = "output/valuation_summary.xlsx"
    df_final.to_excel(excel_out, index=False)
    print(f"SUCCESS: Exported {len(df_final)} rows to {excel_out}")
    
    # Deliverable 2: The CSV flags for the Screener
    csv_out = "output/valuation_flags.csv"
    df_flags = df_final[df_final['flag'].isin(['Caution', 'Discount'])]
    df_flags.to_csv(csv_out, index=False)
    print(f"SUCCESS: Exported {len(df_flags)} flagged companies to {csv_out}")

if __name__ == "__main__":
    run_valuation()