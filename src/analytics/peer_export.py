import sqlite3
import pandas as pd
import os

def generate_peer_excel():
    print("Starting Day 20 Peer Comparison Export...")
    db_path = "data/nifty100.db"
    output_path = "output/peer_comparison.xlsx"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    # 1. Fetch raw metrics and latest year data
    query_ratios = """
    WITH LatestYear AS (
        SELECT company_id, MAX(year) as max_year
        FROM financial_ratios
        GROUP BY company_id
    )
    SELECT r.*, c.company_name, c.roce_percentage, s.broad_sector as peer_group_name
    FROM financial_ratios r
    JOIN LatestYear ly ON r.company_id = ly.company_id AND r.year = ly.max_year
    JOIN companies c ON r.company_id = c.id
    LEFT JOIN sectors s ON r.company_id = s.company_id
    """
    
    with sqlite3.connect(db_path) as conn:
        raw_df = pd.read_sql_query(query_ratios, conn)
        percentiles_df = pd.read_sql_query("SELECT * FROM peer_percentiles", conn)

    # 2. Pivot percentiles to wide format (columns like 'return_on_equity_pct_rank')
    pt_wide = percentiles_df.pivot_table(
        index=['company_id', 'peer_group_name'], 
        columns='metric', 
        values='percentile_rank'
    ).reset_index()
    
    # Add '_rank' suffix to distinguish from raw metrics
    rename_cols = {col: f"{col}_rank" for col in pt_wide.columns if col not in ['company_id', 'peer_group_name']}
    pt_wide = pt_wide.rename(columns=rename_cols)

    # 3. Merge raw data with percentile ranks
    merged_df = raw_df.merge(pt_wide, on=['company_id', 'peer_group_name'], how='inner')

    # Identify the metric columns we want in the final report
    metrics = [
        'return_on_equity_pct', 'roce_percentage', 'net_profit_margin_pct', 
        'debt_to_equity', 'free_cash_flow_cr', 'pat_cagr_5yr', 'revenue_cagr_5yr', 
        'eps_cagr_5yr', 'interest_coverage', 'asset_turnover'
    ]
    
    # Build final column order: ID, Name, [Metric 1, Rank 1], [Metric 2, Rank 2]...
    final_cols = ['company_id', 'company_name']
    for m in metrics:
        if m in merged_df.columns and f"{m}_rank" in merged_df.columns:
            final_cols.extend([m, f"{m}_rank"])

    # 4. Generate Excel with formatting
    with pd.ExcelWriter(output_path, engine='xlsxwriter') as writer:
        workbook = writer.book
        
        # Define Formats
        green_fmt = workbook.add_format({'bg_color': '#C6EFCE', 'font_color': '#006100', 'num_format': '0%'})
        yellow_fmt = workbook.add_format({'bg_color': '#FFEB9C', 'font_color': '#9C6500', 'num_format': '0%'})
        red_fmt = workbook.add_format({'bg_color': '#FFC7CE', 'font_color': '#9C0006', 'num_format': '0%'})
        percent_fmt = workbook.add_format({'num_format': '0%'})
        median_row_fmt = workbook.add_format({'bg_color': '#FCE4D6', 'bold': True, 'border': 1})
        
        peer_groups = merged_df['peer_group_name'].dropna().unique()
        
        for group in peer_groups:
            group_df = merged_df[merged_df['peer_group_name'] == group][final_cols].copy()
            
            if group_df.empty:
                continue
                
            # 5. Calculate Group Median Summary Row
            median_row = {'company_id': 'BENCHMARK', 'company_name': f'{group} Median'}
            for col in group_df.columns[2:]:
                median_row[col] = group_df[col].median()
                
            # Append median row
            group_df = pd.concat([group_df, pd.DataFrame([median_row])], ignore_index=True)
            
            # Excel sheet names cannot exceed 31 characters
            sheet_name = str(group)[:31].replace('/', '_')
            group_df.to_excel(writer, sheet_name=sheet_name, index=False)
            worksheet = writer.sheets[sheet_name]
            
            # 6. Apply Formatting
            num_rows = len(group_df)
            worksheet.set_column(0, 1, 20) # Widen ID and Name columns
            
            # Format the Median Row (last row)
            worksheet.set_row(num_rows, None, median_row_fmt)
            
            for col_num, col_name in enumerate(group_df.columns):
                if col_name.endswith('_rank'):
                    worksheet.set_column(col_num, col_num, 12, percent_fmt)
                    
                    # Apply heat-mapping to the percentiles (excluding the median row)
                    # Green: >= 75th percentile (0.75)
                    worksheet.conditional_format(1, col_num, num_rows - 1, col_num,
                        {'type': 'cell', 'criteria': '>=', 'value': 0.75, 'format': green_fmt})
                    
                    # Yellow: between 25th and 75th percentile
                    worksheet.conditional_format(1, col_num, num_rows - 1, col_num,
                        {'type': 'cell', 'criteria': 'between', 'minimum': 0.25, 'maximum': 0.749, 'format': yellow_fmt})
                    
                    # Red: <= 25th percentile
                    worksheet.conditional_format(1, col_num, num_rows - 1, col_num,
                        {'type': 'cell', 'criteria': '<', 'value': 0.25, 'format': red_fmt})
                else:
                    worksheet.set_column(col_num, col_num, 15)

    print(f"SUCCESS: peer_comparison.xlsx generated with {len(peer_groups)} sector sheets and colored percentiles.")

if __name__ == "__main__":
    generate_peer_excel()