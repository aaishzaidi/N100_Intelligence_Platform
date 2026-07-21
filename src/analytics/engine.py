import sqlite3
import pandas as pd
import os
from src.analytics.ratios import (
    calculate_npm, calculate_opm, calculate_roe, 
    calculate_debt_to_equity, calculate_asset_turnover
)
from src.analytics.cagr import calculate_cagr
from src.analytics.cashflow_kpis import calculate_fcf, classify_capital_allocation

def run_ratio_engine():
    db_path = "data/nifty100.db"
    print("Starting Day 12 Ratio Engine...")

    # 1. Extract and Join Data (Now correctly joining the 'sectors' table)
    with sqlite3.connect(db_path) as conn:
        query = """
        SELECT 
            p.company_id, p.year, p.sales, p.operating_profit, p.net_profit,
            b.equity_capital, b.reserves, b.borrowings, b.total_assets, b.investments,
            c.operating_activity as cfo, 
            c.investing_activity as cfi, 
            c.financing_activity as cff,
            s.broad_sector
        FROM profitandloss p
        LEFT JOIN balancesheet b ON p.company_id = b.company_id AND p.year = b.year
        LEFT JOIN cashflow c ON p.company_id = c.company_id AND p.year = c.year
        LEFT JOIN sectors s ON p.company_id = s.company_id
        WHERE p.year != 'TTM'
        """
        df = pd.read_sql_query(query, conn)

    # Fill missing values with 0.0 to prevent NoneType math errors
    numeric_cols = ['sales', 'operating_profit', 'net_profit', 'equity_capital', 
                    'reserves', 'borrowings', 'total_assets', 'investments', 
                    'cfo', 'cfi', 'cff']
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0.0)

    print(f"Extracted {len(df)} financial records. Applying KPI math...")

    # 2. Apply Profitability & Efficiency Ratios
    df['net_profit_margin_pct'] = df.apply(lambda row: calculate_npm(row['net_profit'], row['sales']), axis=1)
    df['operating_profit_margin_pct'] = df.apply(lambda row: calculate_opm(row['operating_profit'], row['sales']), axis=1)
    df['return_on_equity_pct'] = df.apply(lambda row: calculate_roe(row['net_profit'], row['equity_capital'], row['reserves']), axis=1)
    df['asset_turnover'] = df.apply(lambda row: calculate_asset_turnover(row['sales'], row['total_assets']), axis=1)
    
    # Apply Leverage Ratios
    df['debt_to_equity'] = df.apply(
        lambda row: calculate_debt_to_equity(row['borrowings'], row['equity_capital'], row['reserves'], row['broad_sector'])[0], axis=1
    )
    
    # 3. Apply Cash Flow KPIs
    df['free_cash_flow_cr'] = df.apply(lambda row: calculate_fcf(row['cfo'], row['cfi']), axis=1)
    df['pattern_label'] = df.apply(lambda row: classify_capital_allocation(row['cfo'], row['cfi'], row['cff']), axis=1)

    # 4. Apply 5-Year CAGR Engine
    df = df.sort_values(by=['company_id', 'year'])
    df['sales_5yr_ago'] = df.groupby('company_id')['sales'].shift(5)
    
    cagr_results = df.apply(lambda row: pd.Series(calculate_cagr(row['sales_5yr_ago'], row['sales'], 5)), axis=1)
    df['revenue_cagr_5yr'] = cagr_results[0]
    df['revenue_cagr_5yr_flag'] = cagr_results[1]

    # 5. Generate Capital Allocation Deliverable
    cap_alloc_df = df[['company_id', 'year', 'cfo', 'cfi', 'cff', 'pattern_label']].copy()
    cap_alloc_df.columns = ['company_id', 'year', 'cfo_sign', 'cfi_sign', 'cff_sign', 'pattern_label']
    os.makedirs("output", exist_ok=True)
    cap_alloc_df.to_csv("output/capital_allocation.csv", index=False)
    print(f"Generated output/capital_allocation.csv")

    # 6. Save Final KPIs to SQLite
    final_kpi_columns = [
        'company_id', 'year', 'net_profit_margin_pct', 'operating_profit_margin_pct', 
        'return_on_equity_pct', 'debt_to_equity', 'asset_turnover', 'free_cash_flow_cr',
        'revenue_cagr_5yr', 'revenue_cagr_5yr_flag', 'pattern_label'
    ]
    ratios_df = df[final_kpi_columns]
    
    with sqlite3.connect(db_path) as conn:
        ratios_df.to_sql('financial_ratios', conn, if_exists='replace', index=False)
    
    print(f"SUCCESS: Populated financial_ratios table with {len(ratios_df)} rows.")

if __name__ == "__main__":
    run_ratio_engine()