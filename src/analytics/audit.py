import sqlite3
import pandas as pd
import os

def run_audit():
    print("Starting Day 13 Edge Case Audit...")
    db_path = "data/nifty100.db"
    
    # Get the latest computed ROE *per company*
    query = """
    WITH LatestYear AS (
        SELECT company_id, MAX(year) as max_year
        FROM financial_ratios
        GROUP BY company_id
    ),
    LatestRatios AS (
        SELECT r.company_id, r.return_on_equity_pct
        FROM financial_ratios r
        JOIN LatestYear ly ON r.company_id = ly.company_id AND r.year = ly.max_year
    )
    SELECT 
        c.id as company_id, 
        c.company_name, 
        c.roe_percentage as source_roe,
        r.return_on_equity_pct as calc_roe
    FROM companies c
    JOIN LatestRatios r ON c.id = r.company_id
    """
    
    with sqlite3.connect(db_path) as conn:
        df = pd.read_sql_query(query, conn)
        
    os.makedirs("output", exist_ok=True)
    log_path = "output/ratio_edge_cases.log"
    
    anomalies_found = 0
    with open(log_path, "w") as f:
        f.write("--- SPRINT 2 EDGE CASE LOG ---\n")
        f.write("Category | Company | Metric | Source Value | Calc Value | Diff\n\n")
        
        for _, row in df.iterrows():
            try:
                source_roe = float(row['source_roe']) if pd.notnull(row['source_roe']) else 0.0
                calc_roe = float(row['calc_roe']) if pd.notnull(row['calc_roe']) else 0.0
                
                diff = abs(source_roe - calc_roe)
                if diff > 5.0:
                    anomalies_found += 1
                    category = "Data Source Format Issue" if source_roe < 1.0 and calc_roe > 10 else "Formula/Version Discrepancy"
                    log_line = f"{category} | {row['company_id']} | ROE | {source_roe:.2f}% | {calc_roe:.2f}% | {diff:.2f}%\n"
                    f.write(log_line)
            except Exception as e:
                pass

    print(f"Audit Complete. Found {anomalies_found} edge cases. Saved to {log_path}")

if __name__ == "__main__":
    run_audit()