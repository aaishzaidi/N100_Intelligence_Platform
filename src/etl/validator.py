import pandas as pd
import os
import requests
from datetime import datetime

class DataValidator:
    def __init__(self, output_path="output/validation_failures.csv"):
        self.output_path = output_path
        self.failures = []
        
        # Initialize the CSV with headers if it doesn't exist
        os.makedirs(os.path.dirname(self.output_path), exist_ok=True)
        if not os.path.exists(self.output_path):
            with open(self.output_path, 'w', encoding='utf-8') as f:
                f.write("timestamp,table,company_id,year,rule_id,severity,issue\n")

    def log_failure(self, table: str, company_id: str, year: str, rule_id: str, severity: str, issue: str):
        """Records a DQ failure internally before batch writing to CSV."""
        self.failures.append({
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "table": table,
            "company_id": company_id,
            "year": year,
            "rule_id": rule_id,
            "severity": severity,
            "issue": issue
        })

    def flush_to_csv(self):
        """Writes all recorded failures to the CSV and clears the queue."""
        if not self.failures:
            return
        df = pd.DataFrame(self.failures)
        df.to_csv(self.output_path, mode='a', header=False, index=False)
        self.failures = [] 

    # ---------------------------------------------------------
    # Rule Implementations
    # ---------------------------------------------------------

    def run_dq01_company_pk(self, df: pd.DataFrame) -> pd.DataFrame:
        """DQ-01: Company PK Uniqueness (CRITICAL). Halts load if violated."""
        if 'id' not in df.columns:
            return df
            
        duplicates = df[df.duplicated(subset=['id'], keep=False)]
        for _, row in duplicates.iterrows():
            self.log_failure("companies", row['id'], "N/A", "DQ-01", "CRITICAL", "Duplicate company ticker")
            
        if not duplicates.empty:
            raise ValueError(f"CRITICAL DQ-01: {len(duplicates)} duplicate tickers found in companies table.")
            
        return df

    def run_dq02_annual_pk(self, df: pd.DataFrame, table_name: str) -> pd.DataFrame:
        """DQ-02: Annual PK Uniqueness (CRITICAL). Deduplicates by keeping the last occurrence."""
        if 'company_id' in df.columns and 'year' in df.columns:
            duplicates = df[df.duplicated(subset=['company_id', 'year'], keep=False)]
            
            # Log the duplicates
            for _, row in duplicates.iterrows():
                self.log_failure(table_name, row['company_id'], row['year'], "DQ-02", "CRITICAL", "Duplicate annual record")
            
            # Action: Keep last occurrence
            return df.drop_duplicates(subset=['company_id', 'year'], keep='last')
        return df

    def run_dq04_bs_balance(self, df: pd.DataFrame) -> pd.DataFrame:
        """DQ-04: Balance Sheet Balance (WARNING). Flags if Assets != Liabilities (1% tolerance)."""
        if 'total_assets' in df.columns and 'total_liabilities' in df.columns:
            for idx, row in df.iterrows():
                try:
                    assets = float(row['total_assets'])
                    liab = float(row['total_liabilities'])
                    if assets == 0 or abs((assets - liab) / assets) > 0.01:
                        self.log_failure("balancesheet", row['company_id'], row['year'], "DQ-04", "WARNING", f"Assets ({assets}) != Liabilities ({liab})")
                except (ValueError, TypeError):
                    continue
        return df

    def run_dq06_positive_sales(self, df: pd.DataFrame) -> pd.DataFrame:
        """DQ-06: Positive Sales (WARNING). Flags negative or zero sales."""
        if 'sales' in df.columns:
            for _, row in df[df['sales'] <= 0].iterrows():
                self.log_failure("profitandloss", row['company_id'], row['year'], "DQ-06", "WARNING", f"Sales <= 0: {row['sales']}")
        return df
    def run_dq05_opm_crosscheck(self, df: pd.DataFrame) -> pd.DataFrame:
        """DQ-05: OPM Cross-Check (WARNING). Flags if op_profit/sales doesn't match opm_percentage."""
        if all(col in df.columns for col in ['operating_profit', 'sales', 'opm_percentage']):
            for _, row in df.iterrows():
                try:
                    if float(row['sales']) > 0:
                        computed_opm = (float(row['operating_profit']) / float(row['sales'])) * 100
                        if abs(computed_opm - float(row['opm_percentage'])) > 1.0:
                            self.log_failure("profitandloss", row['company_id'], row['year'], "DQ-05", "WARNING", f"OPM mismatch: computed {computed_opm:.1f} vs source {row['opm_percentage']}")
                except (ValueError, TypeError):
                    continue
        return df

    def run_dq09_net_cash_check(self, df: pd.DataFrame) -> pd.DataFrame:
        """DQ-09: Net Cash Check (WARNING). Flags if CFO+CFI+CFF != net_cash_flow within 10 Cr."""
        req_cols = ['operating_activity', 'investing_activity', 'financing_activity', 'net_cash_flow']
        if all(col in df.columns for col in req_cols):
            for idx, row in df.iterrows():
                try:
                    components_sum = float(row['operating_activity']) + float(row['investing_activity']) + float(row['financing_activity'])
                    if abs(components_sum - float(row['net_cash_flow'])) > 10:
                        self.log_failure("cashflow", row['company_id'], row['year'], "DQ-09", "WARNING", f"Cash flow mismatch: sum={components_sum}, net={row['net_cash_flow']}")
                        # The rule states: "Flag and compute net_cash_flow from components if mismatch"
                        df.at[idx, 'net_cash_flow'] = components_sum
                except (ValueError, TypeError):
                    continue
        return df

    def run_dq10_non_negative_fixed_assets(self, df: pd.DataFrame) -> pd.DataFrame:
        """DQ-10: Non-Negative Fixed Assets (WARNING). Flags < 0 and coerces to 0."""
        if 'fixed_assets' in df.columns:
            for idx, row in df[df['fixed_assets'] < 0].iterrows():
                self.log_failure("balancesheet", row['company_id'], row['year'], "DQ-10", "WARNING", f"Negative fixed assets: {row['fixed_assets']}")
                df.at[idx, 'fixed_assets'] = 0
        return df

    def run_dq11_tax_rate_range(self, df: pd.DataFrame) -> pd.DataFrame:
        """DQ-11: Tax Rate Range (WARNING). Flags tax_percentage outside 0-60%."""
        if 'tax_percentage' in df.columns:
            for _, row in df.iterrows():
                try:
                    val = float(row['tax_percentage'])
                    if val < 0 or val > 60:
                        self.log_failure("profitandloss", row['company_id'], row['year'], "DQ-11", "WARNING", f"Tax rate out of range: {val}%")
                except (ValueError, TypeError):
                    continue
        return df

    def run_dq12_dividend_payout_cap(self, df: pd.DataFrame) -> pd.DataFrame:
        """DQ-12: Dividend Payout Cap (WARNING). Flags payout > 200%."""
        if 'dividend_payout' in df.columns:
            for _, row in df.iterrows():
                try:
                    val = float(row['dividend_payout'])
                    if val > 200:
                        self.log_failure("profitandloss", row['company_id'], row['year'], "DQ-12", "WARNING", f"Dividend payout > 200%: {val}%")
                except (ValueError, TypeError):
                    continue
        return df

    def run_dq13_url_validity(self, df: pd.DataFrame) -> pd.DataFrame:
        """DQ-13: URL Validity (WARNING). Pings Annual_Report URL to ensure it's not a 404."""
        if 'Annual_Report' in df.columns:
            for _, row in df.iterrows():
                url = str(row['Annual_Report'])
                if url and url.startswith('http'):
                    try:
                        # Timeout set to 3s so the ETL doesn't hang forever
                        response = requests.head(url, timeout=3, allow_redirects=True)
                        if response.status_code >= 400:
                            self.log_failure("documents", row['company_id'], str(row.get('Year', 'N/A')), "DQ-13", "WARNING", f"URL returned {response.status_code}")
                    except requests.RequestException:
                        self.log_failure("documents", row['company_id'], str(row.get('Year', 'N/A')), "DQ-13", "WARNING", "URL connection failed")
        return df

    def run_dq14_eps_sign_consistency(self, df: pd.DataFrame) -> pd.DataFrame:
        """DQ-14: EPS Sign Consistency (WARNING). Flags if net_profit > 0 but eps <= 0."""
        if 'net_profit' in df.columns and 'eps' in df.columns:
            for _, row in df.iterrows():
                try:
                    if float(row['net_profit']) > 0 and float(row['eps']) <= 0:
                        self.log_failure("profitandloss", row['company_id'], row['year'], "DQ-14", "WARNING", f"Positive net profit ({row['net_profit']}) but non-positive EPS ({row['eps']})")
                except (ValueError, TypeError):
                    continue
        return df
        
    def run_dq16_coverage_check(self, df: pd.DataFrame, table_name: str) -> pd.DataFrame:
        """DQ-16: Coverage Check (WARNING). Flags companies with < 5 years of history."""
        if 'company_id' in df.columns:
            counts = df.groupby('company_id').size()
            short_history = counts[counts < 5]
            for company_id, count in short_history.items():
                self.log_failure(table_name, company_id, "N/A", "DQ-16", "WARNING", f"Insufficient history: {count} years")
        return df
    def run_dq03_fk_integrity(self, child_df: pd.DataFrame, master_tickers: set, table_name: str) -> pd.DataFrame:
        """DQ-03: FK Integrity (CRITICAL). Rejects orphan rows where company_id is not in companies table."""
        if 'company_id' in child_df.columns:
            invalid_mask = ~child_df['company_id'].isin(master_tickers)
            orphans = child_df[invalid_mask]
            
            for _, row in orphans.iterrows():
                self.log_failure(table_name, row['company_id'], str(row.get('year', 'N/A')), "DQ-03", "CRITICAL", "Orphan row: company_id not in companies table")
                
            if not orphans.empty:
                # Reject orphan rows by keeping only the valid ones
                child_df = child_df[~invalid_mask]
                
        return child_df