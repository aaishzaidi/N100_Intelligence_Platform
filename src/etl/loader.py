import pandas as pd
from src.etl.normaliser import normalize_ticker, normalize_year

def load_core_excel(file_path: str) -> pd.DataFrame:
    """
    Loads a core dataset Excel file skipping the first metadata row (header=1).
    Applies standard normalisations to company_id and year columns.
    """
    try:
        # Load skipping row 0
        df = pd.read_excel(file_path, header=1)
        
        # Normalise Tickers
        if 'company_id' in df.columns:
            df['company_id'] = df['company_id'].apply(normalize_ticker)
        elif 'id' in df.columns and 'company_name' in df.columns:
            # companies.xlsx uses 'id' as the ticker column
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
    Applies ticker normalisation.
    """
    try:
        df = pd.read_excel(file_path, header=0)
        
        if 'company_id' in df.columns:
            df['company_id'] = df['company_id'].apply(normalize_ticker)
            
        return df
        
    except Exception as e:
        print(f"Error loading supplementary file {file_path}: {str(e)}")
        raise

if __name__ == "__main__":
    print("ETL Loader Initialized. Ready for Day 3 Schema Validation.")