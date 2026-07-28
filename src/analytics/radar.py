import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os

def run_radar_engine():
    print("Starting Day 19 Radar Chart Generation...")
    db_path = "data/nifty100.db"
    output_dir = "reports/radar_charts"
    os.makedirs(output_dir, exist_ok=True)

    # The 7 percentile-based metrics + 1 composite score
    db_metrics = [
        'return_on_equity_pct', 'roce_percentage', 'net_profit_margin_pct', 
        'debt_to_equity', 'free_cash_flow_cr', 'pat_cagr_5yr', 'revenue_cagr_5yr'
    ]
    labels = ['ROE', 'ROCE', 'NPM', 'D/E (Inv)', 'FCF', 'PAT CAGR', 'Rev CAGR', 'Composite']

    # 1. Fetch Percentiles
    with sqlite3.connect(db_path) as conn:
        percentiles = pd.read_sql_query("SELECT * FROM peer_percentiles", conn)
        
        # Fetch composite scores separately as they are already 0-100 scaled
        composite = pd.read_sql_query("""
            WITH LatestYear AS (SELECT company_id, MAX(year) as max_year FROM financial_ratios GROUP BY company_id)
            SELECT r.company_id, r.composite_quality_score, c.company_name
            FROM financial_ratios r
            JOIN LatestYear ly ON r.company_id = ly.company_id AND r.year = ly.max_year
            JOIN companies c ON r.company_id = c.id
        """, conn)

    # Restructure percentiles (wide format)
    pt_wide = percentiles.pivot_table(index=['company_id', 'peer_group_name'], columns='metric', values='percentile_rank').reset_index()
    pt_wide = pt_wide.merge(composite, on='company_id', how='left')

    # Angles for the 8 axes (needs to close the loop so we add the first angle to the end)
    angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False).tolist()
    angles += angles[:1]

    generated_count = 0
    
    # 2. Generate charts for the first 5 companies (to save time during testing)
    # In production, remove `.head(5)` to loop through all 92 companies
    for _, row in pt_wide.head(5).iterrows():
        company_id = row['company_id']
        company_name = row['company_name']
        peer_group = row['peer_group_name']
        
        # Extract the 7 metric percentiles (scale 0-1 to 0-100)
        values = []
        for m in db_metrics:
            val = row.get(m, 0.5) * 100 # Default to 50th percentile if missing
            values.append(val)
            
        # Add composite score as the 8th metric
        values.append(row.get('composite_quality_score', 50.0))
        
        # Close the polygon loop
        values += values[:1]

        # 3. Plotting Setup
        fig, ax = plt.subplots(figsize=(6, 6), subplot_kw=dict(polar=True))
        
        # Fix axes and limits
        ax.set_theta_offset(np.pi / 2)
        ax.set_theta_direction(-1)
        ax.set_ylim(0, 100)
        plt.xticks(angles[:-1], labels, size=10)
        ax.set_yticklabels([]) # Hide concentric circle numbers for cleaner look

        # 4. Draw Peer Group Average (50th Percentile Benchmark)
        benchmark_values = [50] * 8 + [50]
        ax.plot(angles, benchmark_values, linewidth=1.5, linestyle='dashed', color='grey', label=f'{peer_group} Avg')

        # 5. Draw Company Polygon
        ax.plot(angles, values, linewidth=2, color='royalblue', label=company_name)
        ax.fill(angles, values, 'royalblue', alpha=0.25)

        # Title and legend
        plt.title(f"{company_name} vs {peer_group}", size=12, y=1.1, fontweight='bold')
        ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))

        # Export
        filepath = os.path.join(output_dir, f"{company_id}_radar.png")
        plt.savefig(filepath, bbox_inches='tight', dpi=150)
        plt.close()
        generated_count += 1

    print(f"SUCCESS: Generated {generated_count} radar charts in {output_dir}/")

if __name__ == "__main__":
    run_radar_engine()