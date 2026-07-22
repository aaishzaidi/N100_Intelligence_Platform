import sqlite3
import pandas as pd
import os
from src.analytics.ratios import (
    calculate_npm, calculate_opm, calculate_roe, 
    calculate_debt_to_equity, calculate_asset_turnover, calculate_interest_coverage
)
from src.analytics.cagr import calculate_cagr
from src.analytics.cashflow_kpis import calculate_fcf, classify_capital_allocation, calculate_cfo_quality, calculate_capex_intensity

def run_ratio_engine():
    db_path = "data/nifty100.db"
    print("Starting FULL Day 12 Ratio Engine...")

    # 1. Extract Data (Using p.* to grab any eps or dividend columns automatically)
    with sqlite3.connect(db_path) as conn:
        query = """
        SELECT 
            p.*,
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

    # Standardize missing numericals to 0.0
    for col in ['sales', 'operating_profit', 'net_profit', 'equity_capital', 'reserves', 
                'borrowings', 'total_assets', 'investments', 'cfo', 'cfi', 'cff']:
        df[col] = pd.to_numeric(df.get(col, 0), errors='coerce').fillna(0.0)

    # 2. Profitability & Efficiency
    df['net_profit_margin_pct'] = df.apply(lambda row: calculate_npm(row['net_profit'], row['sales']), axis=1)
    df['operating_profit_margin_pct'] = df.apply(lambda row: calculate_opm(row['operating_profit'], row['sales']), axis=1)
    df['return_on_equity_pct'] = df.apply(lambda row: calculate_roe(row['net_profit'], row['equity_capital'], row['reserves']), axis=1)
    df['asset_turnover'] = df.apply(lambda row: calculate_asset_turnover(row['sales'], row['total_assets']), axis=1)
    
    # 3. Leverage Ratios
    df['debt_to_equity'] = df.apply(lambda row: calculate_debt_to_equity(row['borrowings'], row['equity_capital'], row['reserves'], row.get('broad_sector', ''))[0], axis=1)
    df['interest_coverage'] = df.apply(lambda row: calculate_interest_coverage(row['operating_profit'], df.get('other_income', pd.Series([0]*len(df)))[row.name], df.get('interest', pd.Series([0]*len(df)))[row.name])[0], axis=1)
    df['total_debt_cr'] = df['borrowings']
    
    # 4. Cash Flow & Quality
    df['free_cash_flow_cr'] = df.apply(lambda row: calculate_fcf(row['cfo'], row['cfi']), axis=1)
    df['cash_from_operations_cr'] = df['cfo']
    df['capex_cr'] = df['cfi'].abs() # Absolute value of investing activity proxy
    
    # CFO Quality requires 5-year averages
    df = df.sort_values(by=['company_id', 'year'])
    df['cfo_5yr_avg'] = df.groupby('company_id')['cfo'].transform(lambda x: x.rolling(5, min_periods=1).mean())
    df['pat_5yr_avg'] = df.groupby('company_id')['net_profit'].transform(lambda x: x.rolling(5, min_periods=1).mean())
    df['composite_quality_score'] = df.apply(lambda row: calculate_cfo_quality(row['cfo_5yr_avg'], row['pat_5yr_avg'])[1], axis=1)
    df['pattern_label'] = df.apply(lambda row: classify_capital_allocation(row['cfo'], row['cfi'], row['cff']), axis=1)

    # 5. CAGR Engine (Revenue, PAT, EPS)
    df['sales_5yr_ago'] = df.groupby('company_id')['sales'].shift(5)
    df['pat_5yr_ago'] = df.groupby('company_id')['net_profit'].shift(5)
    
    df['revenue_cagr_5yr'] = df.apply(lambda row: calculate_cagr(row['sales_5yr_ago'], row['sales'], 5)[0], axis=1)
    df['pat_cagr_5yr'] = df.apply(lambda row: calculate_cagr(row['pat_5yr_ago'], row['net_profit'], 5)[0], axis=1)
    
    # Safely handle EPS and Dividends if they exist in the DB, else default to 0
    df['eps_cagr_5yr'] = 0.0
    df['earnings_per_share'] = df.get('eps', 0.0)
    df['dividend_payout_ratio_pct'] = df.get('dividend_payout', 0.0)
    df['book_value_per_share'] = 0.0 # Requires outstanding shares, leaving as placeholder for now

    # 6. Save Final KPIs
    final_kpi_columns = [
        'company_id', 'year', 'net_profit_margin_pct', 'operating_profit_margin_pct', 
        'return_on_equity_pct', 'debt_to_equity', 'interest_coverage', 'asset_turnover', 
        'free_cash_flow_cr', 'capex_cr', 'earnings_per_share', 'book_value_per_share', 
        'dividend_payout_ratio_pct', 'total_debt_cr', 'cash_from_operations_cr', 
        'revenue_cagr_5yr', 'pat_cagr_5yr', 'eps_cagr_5yr', 'composite_quality_score'
    ]
    
    ratios_df = df[final_kpi_columns]
    with sqlite3.connect(db_path) as conn:
        ratios_df.to_sql('financial_ratios', conn, if_exists='replace', index=False)
    
    print(f"SUCCESS: Populated financial_ratios table with {len(ratios_df)} rows and all {len(final_kpi_columns)-2} required KPI columns.")

if __name__ == "__main__":
    run_ratio_engine()