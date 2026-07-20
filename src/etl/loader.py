import pandas as pd
import sqlite3
import os
import glob
import time
from datetime import datetime
from src.etl.normaliser import normalize_ticker, normalize_year
from src.etl.validator import DataValidator

def load_core_excel(file_path: str) -> pd.DataFrame:
    """
    Loads a core dataset Excel file skipping the first metadata row (header=1).
    Applies standard normalisations and handles NOT NULL database constraints.
    """
    try:
        # Load skipping row 0
        df = pd.read_excel(file_path, header=1)
        
        # 1. Clean "Ghost Rows"
        if 'id' in df.columns:
            df = df.dropna(subset=['id'])
        elif 'company_id' in df.columns:
            df = df.dropna(subset=['company_id'])
            
        # 2. Clean Text Columns (Strip whitespace and newlines)
        for col in df.select_dtypes(include=['object']).columns:
            df[col] = df[col].apply(lambda x: str(x).strip() if pd.notnull(x) else x)
            
        # 3. Fill Missing NOT NULL constraints with 0.0
        not_null_columns = [
            'face_value', 'sales', 'expenses', 
            'operating_profit', 'opm_percentage'
        ]
        for col in not_null_columns:
            if col in df.columns:
                df[col] = df[col].fillna(0.0)
        
        # Normalise Tickers
        if 'company_id' in df.columns:
            df['company_id'] = df['company_id'].apply(normalize_ticker)
        elif 'id' in df.columns and 'company_name' in df.columns:
            df['id'] = df['id'].apply(normalize_ticker)
            
        # Normalise Years
        if 'year' in df.columns:
            df['year'] = df['year'].apply(normalize_year)
            
        return df
        
    except Exception as e:
        print(f"Error loading core file {file_path}: {str(e)}")
        raise

def load_supplementary_excel(file_path: str) -> pd.DataFrame:
    """
    Loads a supplementary dataset Excel file (header=0).
    Applies ticker normalisation and string stripping.
    """
    try:
        df = pd.read_excel(file_path, header=0)
        
        for col in df.select_dtypes(include=['object']).columns:
            df[col] = df[col].apply(lambda x: str(x).strip() if pd.notnull(x) else x)
        
        if 'company_id' in df.columns:
            df['company_id'] = df['company_id'].apply(normalize_ticker)
            
        return df
        
    except Exception as e:
        print(f"Error loading supplementary file {file_path}: {str(e)}")
        raise

def init_db(db_path="data/nifty100.db", schema_path="src/etl/schema.sql"):
    """Initializes the SQLite database using the schema.sql file."""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        with open(schema_path, 'r') as f:
            conn.executescript(f.read())
    print(f"Database initialized at {db_path}")

def run_etl_pipeline():
    """Main execution loop for Day 5 Full Data Load."""
    db_path = os.getenv("DB_PATH", "data/nifty100.db")
    init_db(db_path)
    
    validator = DataValidator()
    audit_log = []
    
    def process_file(file_path, is_core=True, master_tickers=None):
        start_time = time.time()
        table_name = os.path.basename(file_path).replace(".xlsx", "").lower()
        print(f"Processing {table_name}...")
        
        # Load
        if is_core:
            df = load_core_excel(file_path)
        else:
            df = load_supplementary_excel(file_path)
            
        rows_in = len(df)
        
        # Validate
        if table_name == "companies":
            df = validator.run_dq01_company_pk(df)
        else:
            df = validator.run_dq03_fk_integrity(df, master_tickers, table_name)
            df = validator.run_dq02_annual_pk(df, table_name)
            
            # Fallback deduplication for tables without a 'year' column
            if 'year' not in df.columns and 'company_id' in df.columns:
                df = df.drop_duplicates(subset=['company_id'], keep='last')
            
            # CLEANUP: Drop stray 'id' or index columns from Excel exports
            if 'id' in df.columns:
                df = df.drop(columns=['id'])
            if 'Unnamed: 0' in df.columns:
                df = df.drop(columns=['Unnamed: 0'])
            
        rows_out = len(df)
        rejected = rows_in - rows_out
        
        # Save to SQLite
        with sqlite3.connect(db_path) as conn:
            df.to_sql(table_name, conn, if_exists="append", index=False)
            
        # Log Audit
        audit_log.append({
            "table": table_name,
            "rows_in": rows_in,
            "rows_out": rows_out,
            "rejected": rejected,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "runtime_s": round(time.time() - start_time, 2)
        })
        
        return df

    print("Starting ETL Pipeline...")
    
    # 1. Load Master Table First
    companies_df = process_file("data/raw/companies.xlsx", is_core=True)
    master_tickers = set(companies_df['id'].dropna().unique())
    print(f"Loaded {len(master_tickers)} master companies.")

    # 2. Load Core Files
    for file_path in glob.glob("data/raw/*.xlsx"):
        if "companies.xlsx" not in file_path:
            process_file(file_path, is_core=True, master_tickers=master_tickers)

    # 3. Load Supplementary Files
    for file_path in glob.glob("data/supporting/*.xlsx"):
        process_file(file_path, is_core=False, master_tickers=master_tickers)

    # 4. Finalize Outputs
    validator.flush_to_csv()
    
    # Save Load Audit
    os.makedirs("output", exist_ok=True)
    pd.DataFrame(audit_log).to_csv("output/load_audit.csv", index=False)
    print("ETL Pipeline Complete. Check output/ directory for audit logs and validation failures.")

if __name__ == "__main__":
    run_etl_pipeline()