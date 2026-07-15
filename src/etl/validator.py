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