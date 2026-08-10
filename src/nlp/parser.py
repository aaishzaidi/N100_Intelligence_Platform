import os
import re
import sqlite3
import pandas as pd
import numpy as np

def create_mock_analysis_if_missing(filepath):
    """Generates a mock analysis.xlsx if it doesn't exist to prevent file errors."""
    if not os.path.exists(filepath):
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        # Create some messy text data similar to screener.in exports
        mock_data = {
            'company_id': ['RELIANCE', 'TCS', 'HDFCBANK', 'ITC', 'INFY'],
            'compounded_sales_growth': ['10 Years: 12%\n5 Years: 14%', '10 Years: 15%\n5 Years: 10%', '5 Years: 18%', '5 Years: 9%', '10 Years: 14%\n5 Years: 12%'],
            'compounded_profit_growth': ['10 Years: 10%\n5 Years: 12%', '10 Years: 14%\n5 Years: 11%', '5 Years: 20%', '5 Years: 11%', '5 Years: 9%'],
            'stock_price_cagr': ['10 Years: 18%\n5 Years: 22%', '10 Years: 20%', '5 Years: 15%', '10 Years: 12%', '5 Years: 14%'],
            'roe': ['10 Years: 9%\n5 Years: 10%', '10 Years: 38%\n5 Years: 40%', '5 Years: 16%', '5 Years: 28%', '5 Years: 30%'],
            'bad_column_test': ['No numbers here', 'Just text', '5 Years 20', '10 Yrs 10%', 'Broken']
        }
        pd.DataFrame(mock_data).to_excel(filepath, index=False)
        print(f"Created mock data at {filepath}")

def run_parser():
    print("Starting Day 29: NLP Analysis Text Parser...")
    
    raw_file = "data/analysis.xlsx"
    db_path = "data/nifty100.db"
    
    create_mock_analysis_if_missing(raw_file)
    df_raw = pd.read_excel(raw_file)
    
    target_fields = ['compounded_sales_growth', 'compounded_profit_growth', 'stock_price_cagr', 'roe']
    
    # Regex: captures digits for years, ignores optional 's' or ':', captures decimal/digits for percentage
    pattern = re.compile(r'(\d+)\s*Years?:?\s*([\d.]+)%')
    
    parsed_records = []
    failed_records = []

    # 1. Parse the text fields
    for index, row in df_raw.iterrows():
        cid = row['company_id']
        for field in target_fields:
            if field in df_raw.columns and pd.notna(row[field]):
                text_block = str(row[field])
                # Find all matches in the cell (handles multi-line cells)
                matches = pattern.findall(text_block)
                
                if matches:
                    for match in matches:
                        period = int(match[0])
                        val = float(match[1])
                        parsed_records.append({
                            'company_id': cid,
                            'metric_type': field,
                            'period_years': period,
                            'value_pct': val
                        })
                else:
                    # Log failure if it wasn't empty but didn't match our regex
                    failed_records.append({
                        'company_id': cid,
                        'metric_type': field,
                        'raw_text': text_block
                    })

    df_parsed = pd.DataFrame(parsed_records)
    df_failures = pd.DataFrame(failed_records)
    
    os.makedirs("output", exist_ok=True)
    df_parsed.to_csv("output/analysis_parsed.csv", index=False)
    if not df_failures.empty:
        df_failures.to_csv("output/parse_failures.csv", index=False)
        print(f"Logged {len(df_failures)} parsing failures.")

    # 2. Cross-Validate against the Ratio Engine (SQLite)
    print("Cross-validating 5-Year CAGR metrics against database...")
    
    with sqlite3.connect(db_path) as conn:
        # Fetch the latest year's computed CAGRs
        query = """
        WITH LatestYear AS (SELECT company_id, MAX(year) as max_year FROM financial_ratios GROUP BY company_id)
        SELECT r.company_id, r.revenue_cagr_5yr, r.pat_cagr_5yr 
        FROM financial_ratios r
        JOIN LatestYear ly ON r.company_id = ly.company_id AND r.year = ly.max_year
        """
        df_db = pd.read_sql_query(query, conn)
        
    # Filter our parsed data to only 5-year periods for comparison
    df_5yr = df_parsed[df_parsed['period_years'] == 5].copy()
    
    divergence_flags = []
    
    for _, row in df_5yr.iterrows():
        cid = row['company_id']
        metric = row['metric_type']
        parsed_val = row['value_pct']
        
        db_match = df_db[df_db['company_id'] == cid]
        if not db_match.empty:
            computed_val = None
            if metric == 'compounded_sales_growth':
                computed_val = db_match['revenue_cagr_5yr'].iloc[0]
            elif metric == 'compounded_profit_growth':
                computed_val = db_match['pat_cagr_5yr'].iloc[0]
                
            if computed_val is not None and pd.notna(computed_val):
                diff = abs(parsed_val - computed_val)
                if diff > 5.0:  # Tolerance threshold from rubric
                    divergence_flags.append({
                        'company_id': cid,
                        'metric_type': metric,
                        'parsed_value': parsed_val,
                        'computed_value': computed_val,
                        'divergence': diff
                    })

    if divergence_flags:
        df_div = pd.DataFrame(divergence_flags)
        df_div.to_csv("output/cagr_divergence_flags.csv", index=False)
        print(f"⚠️ Flagged {len(df_div)} records with >5% divergence (saved to output/cagr_divergence_flags.csv).")
    else:
        print("✅ All parsed 5-year CAGRs align closely with computed database metrics!")

    print(f"SUCCESS: Exported {len(df_parsed)} parsed metrics to output/analysis_parsed.csv")

if __name__ == "__main__":
    run_parser()