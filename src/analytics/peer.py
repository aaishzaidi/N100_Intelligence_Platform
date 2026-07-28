import sqlite3
import pandas as pd
import os

def setup_peer_groups(db_path, peer_file):
    """Creates a default peer_groups.xlsx from database sectors if missing."""
    if os.path.exists(peer_file):
        return
    
    print(f"Creating default {peer_file} from database sectors...")
    with sqlite3.connect(db_path) as conn:
        df = pd.read_sql_query("SELECT company_id, broad_sector as peer_group_name FROM sectors", conn)
        os.makedirs(os.path.dirname(peer_file), exist_ok=True)
        df.to_excel(peer_file, index=False)

def run_peer_engine():
    print("Starting Day 18 Peer Ranking Engine...")
    db_path = "data/nifty100.db"
    peer_file = "data/peer_groups.xlsx"
    
    # 1. Ensure peer groups file exists
    setup_peer_groups(db_path, peer_file)
    peers_df = pd.read_excel(peer_file)
    
    # 2. Extract latest financial metrics
    query = """
    WITH LatestYear AS (
        SELECT company_id, MAX(year) as max_year
        FROM financial_ratios
        GROUP BY company_id
    )
    SELECT r.*, c.roce_percentage 
    FROM financial_ratios r
    JOIN LatestYear ly ON r.company_id = ly.company_id AND r.year = ly.max_year
    JOIN companies c ON r.company_id = c.id
    """
    
    with sqlite3.connect(db_path) as conn:
        ratios_df = pd.read_sql_query(query, conn)
        
    # 3. Merge peer groups and check for missing assignments
    df = ratios_df.merge(peers_df, on='company_id', how='left')
    
    missing_peers = df[df['peer_group_name'].isna()]
    if not missing_peers.empty:
        for _, row in missing_peers.iterrows():
            print(f"[{row['company_id']}] No peer group assigned")
            
    # Drop unassigned companies from the ranking pool
    df = df.dropna(subset=['peer_group_name']).copy()
    
    # 4. Define the 10 target metrics and their ranking direction
    # True = Higher is better (Standard) | False = Lower is better (Inverse)
    metrics = {
        'return_on_equity_pct': True,
        'roce_percentage': True, 
        'net_profit_margin_pct': True,
        'debt_to_equity': False, 
        'free_cash_flow_cr': True,
        'pat_cagr_5yr': True, 
        'revenue_cagr_5yr': True,
        'eps_cagr_5yr': True, 
        'interest_coverage': True,
        'asset_turnover': True
    }
    
    # 5. Compute Percentile Ranks
    results = []
    for metric, higher_is_better in metrics.items():
        if metric not in df.columns:
            continue
            
        # Pandas rank(pct=True) computes percentile. 
        # For D/E (higher_is_better=False), ascending=False means the lowest debt gets the highest rank (1.0)
        df[f'{metric}_rank'] = df.groupby('peer_group_name')[metric].rank(pct=True, ascending=higher_is_better)
        
        # Restructure data into a clean, long-format table
        temp = df[['company_id', 'peer_group_name', 'year', metric, f'{metric}_rank']].copy()
        temp.columns = ['company_id', 'peer_group_name', 'year', 'value', 'percentile_rank']
        temp['metric'] = metric
        results.append(temp)
        
    final_df = pd.concat(results, ignore_index=True)
    final_df = final_df[['company_id', 'peer_group_name', 'metric', 'value', 'percentile_rank', 'year']]
    
    # 6. Save to SQLite
    with sqlite3.connect(db_path) as conn:
        final_df.to_sql('peer_percentiles', conn, if_exists='replace', index=False)
        
    print(f"SUCCESS: Populated peer_percentiles table with {len(final_df)} rows across {df['peer_group_name'].nunique()} peer groups.")

if __name__ == "__main__":
    run_peer_engine()