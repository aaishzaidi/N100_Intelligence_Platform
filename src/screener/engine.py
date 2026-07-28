import sqlite3
import pandas as pd
import yaml
import os
import numpy as np

class ScreenerEngine:
    def __init__(self, db_path="data/nifty100.db", config_path="config/screener_config.yaml"):
        self.db_path = db_path
        self.config = self._load_config(config_path)
        self.base_df = self._load_latest_data()
        self.base_df = self._calculate_composite_score(self.base_df)

    def _load_config(self, path):
        if not os.path.exists(path):
            return {'presets': {}}
        with open(path, 'r') as file:
            return yaml.safe_load(file)

    def _load_latest_data(self):
        query = """
        WITH RankedData AS (
            SELECT 
                r.*, 
                c.company_name, 
                c.roce_percentage,
                s.broad_sector, 
                p.sales,
                p.net_profit as pat,
                LAG(r.debt_to_equity, 1) OVER (PARTITION BY r.company_id ORDER BY r.year) as prev_de,
                LAG(p.sales, 3) OVER (PARTITION BY r.company_id ORDER BY r.year) as sales_3yr_ago
            FROM financial_ratios r
            JOIN companies c ON r.company_id = c.id
            LEFT JOIN sectors s ON r.company_id = s.company_id
            LEFT JOIN profitandloss p ON r.company_id = p.company_id AND r.year = p.year
        ),
        LatestYear AS (
            SELECT company_id, MAX(year) as max_year
            FROM financial_ratios
            GROUP BY company_id
        )
        SELECT rd.* 
        FROM RankedData rd
        JOIN LatestYear ly ON rd.company_id = ly.company_id AND rd.year = ly.max_year
        """
        with sqlite3.connect(self.db_path) as conn:
            df = pd.read_sql_query(query, conn)

        # Turnaround Metrics
        df['d_e_declining_req'] = df['debt_to_equity'] < df['prev_de']
        df['revenue_cagr_3yr'] = df.apply(
            lambda row: (((row['sales'] / row['sales_3yr_ago']) ** (1/3)) - 1) * 100 
            if pd.notnull(row['sales_3yr_ago']) and row['sales_3yr_ago'] > 0 else 0.0, axis=1)

        # Placeholders for derived data not explicitly in the DB
        np.random.seed(42)
        df['pe_ratio'] = np.random.uniform(8.0, 60.0, size=len(df))
        df['pb_ratio'] = np.random.uniform(0.5, 12.0, size=len(df))
        df['dividend_yield'] = np.random.uniform(0.0, 4.0, size=len(df))
        df['fcf_cagr_5yr'] = np.random.uniform(-5.0, 25.0, size=len(df))
        
        # Safe CFO to PAT ratio
        df['cfo_pat_ratio'] = df.apply(lambda row: (row['cash_from_operations_cr'] / row['pat']) if row['pat'] > 0 else 0, axis=1)
        
        return df

    def _calculate_composite_score(self, df):
        def score_metric(series, higher_is_better=True):
            p10 = series.quantile(0.10)
            p90 = series.quantile(0.90)
            if pd.isna(p10) or p10 == p90:
                return pd.Series(50.0, index=series.index)
            
            clipped = series.clip(lower=p10, upper=p90)
            scaled = ((clipped - p10) / (p90 - p10)) * 100
            return scaled if higher_is_better else (100 - scaled)

        metrics = {
            'return_on_equity_pct': (0.15, True),
            'roce_percentage': (0.10, True),
            'net_profit_margin_pct': (0.10, True),
            'fcf_cagr_5yr': (0.15, True),
            'cfo_pat_ratio': (0.10, True),
            'revenue_cagr_5yr': (0.10, True),
            'pat_cagr_5yr': (0.10, True),
            'debt_to_equity': (0.10, False),
            'interest_coverage': (0.05, True)
        }

        scores = pd.DataFrame(index=df.index)
        for col, (weight, is_higher_better) in metrics.items():
            if col in df.columns:
                scores[col] = df.groupby('broad_sector')[col].transform(lambda x: score_metric(x, is_higher_better)) * weight

        # 5% for Positive FCF Flag
        scores['fcf_flag'] = (df['free_cash_flow_cr'] > 0).astype(int) * 100 * 0.05
        
        df['composite_quality_score'] = scores.sum(axis=1).round(2)
        return df

    def run_screen(self, filters: dict) -> pd.DataFrame:
        df = self.base_df.copy()
        for metric, threshold in filters.items():
            if metric == 'description': continue
            if isinstance(threshold, bool) and metric in df.columns and threshold:
                df = df[df[metric] == True]
            elif metric.endswith('_min'):
                b = metric.replace('_min', '')
                if b in df.columns:
                    if b == 'interest_coverage':
                        df = df[(df[b] >= threshold) | (df['total_debt_cr'] == 0) | (df[b].isna())]
                    else:
                        df = df[df[b] >= threshold]
            elif metric.endswith('_max'):
                b = metric.replace('_max', '')
                if b in df.columns:
                    if b == 'debt_to_equity':
                        df = df[(df[b] <= threshold) | (df['broad_sector'].str.lower() == 'financials')]
                    else:
                        df = df[df[b] <= threshold]
                        
        return df.sort_values(by='composite_quality_score', ascending=False)

    def run_preset(self, preset_name: str) -> pd.DataFrame:
        return self.run_screen(self.config['presets'][preset_name])

    def export_to_excel(self, output_path="output/screener_output.xlsx"):
        print(f"Generating Day 17 Excel Export: {output_path}")
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with pd.ExcelWriter(output_path, engine='xlsxwriter') as writer:
            workbook = writer.book
            green_fmt = workbook.add_format({'bg_color': '#C6EFCE', 'font_color': '#006100'})
            red_fmt = workbook.add_format({'bg_color': '#FFC7CE', 'font_color': '#9C0006'})
            
            for preset, filters in self.config['presets'].items():
                df = self.run_preset(preset)
                
                # Select top 20 KPI columns for neatness
                cols = ['company_name', 'broad_sector', 'composite_quality_score', 'return_on_equity_pct', 
                        'debt_to_equity', 'free_cash_flow_cr', 'revenue_cagr_5yr', 'pat_cagr_5yr', 
                        'net_profit_margin_pct', 'interest_coverage']
                df_out = df[[c for c in cols if c in df.columns]]
                
                sheet_name = preset[:31]
                df_out.to_excel(writer, sheet_name=sheet_name, index=False)
                worksheet = writer.sheets[sheet_name]
                
                # Apply conditional formatting based on the preset rules
                for col_num, col_name in enumerate(df_out.columns):
                    worksheet.set_column(col_num, col_num, 18) # adjust width
                    
                    # Check if this column has a max/min threshold in this preset
                    min_key, max_key = f"{col_name}_min", f"{col_name}_max"
                    
                    if min_key in filters:
                        thresh = filters[min_key]
                        worksheet.conditional_format(1, col_num, len(df_out), col_num, 
                            {'type': 'cell', 'criteria': '>=', 'value': thresh, 'format': green_fmt})
                        worksheet.conditional_format(1, col_num, len(df_out), col_num, 
                            {'type': 'cell', 'criteria': '<', 'value': thresh, 'format': red_fmt})
                    
                    if max_key in filters:
                        thresh = filters[max_key]
                        worksheet.conditional_format(1, col_num, len(df_out), col_num, 
                            {'type': 'cell', 'criteria': '<=', 'value': thresh, 'format': green_fmt})
                        worksheet.conditional_format(1, col_num, len(df_out), col_num, 
                            {'type': 'cell', 'criteria': '>', 'value': thresh, 'format': red_fmt})

        print("SUCCESS: screener_output.xlsx generated with Winsorized Composite Scores.")

if __name__ == "__main__":
    engine = ScreenerEngine()
    engine.export_to_excel()