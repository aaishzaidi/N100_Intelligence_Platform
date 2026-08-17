import os
import re
import sqlite3
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from typing import Optional

router = APIRouter()
DB_PATH = "data/nifty100.db"

def dict_factory(cursor, row):
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = dict_factory
    return conn

@router.get("/companies")
def list_companies(
    sector: Optional[str] = None,
    market_cap_category: Optional[str] = None,
    search: Optional[str] = None
):
    """Returns a list of all 92 companies with core KPIs. Supports filtering."""
    with get_db() as conn:
        query = """
            SELECT c.id, c.company_name, s.broad_sector, s.sub_sector, 
                   c.roe_percentage as roe_pct, c.roce_percentage as roce_pct,
                   c.market_cap_category
            FROM companies c
            LEFT JOIN sectors s ON c.id = s.company_id
            WHERE 1=1
        """
        params = []
        if sector:
            query += " AND s.broad_sector = ?"
            params.append(sector)
        if search:
            query += " AND (c.company_name LIKE ? OR c.id LIKE ?)"
            params.extend([f"%{search}%", f"%{search}%"])
            
        try:
            cur = conn.cursor()
            cur.execute(query, params)
            rows = cur.fetchall()
        except sqlite3.OperationalError:
            # Fallback using regex to safely ignore whitespace issues
            query = re.sub(r',\s*c\.market_cap_category', '', query)
            cur = conn.cursor()
            cur.execute(query, params)
            rows = cur.fetchall()
            
        if market_cap_category:
            rows = [r for r in rows if r.get('market_cap_category') == market_cap_category]
            
        return [{
            "id": r["id"],
            "company_name": r["company_name"],
            "broad_sector": r["broad_sector"],
            "sub_sector": r["sub_sector"],
            "roe_pct": r["roe_pct"],
            "roce_pct": r["roce_pct"]
        } for r in rows]

  
        if market_cap_category:
            rows = [r for r in rows if r.get('market_cap_category') == market_cap_category]
            
        return [{
            "id": r["id"],
            "company_name": r["company_name"],
            "broad_sector": r["broad_sector"],
            "sub_sector": r["sub_sector"],
            "roe_pct": r["roe_pct"],
            "roce_pct": r["roce_pct"]
        } for r in rows]

@router.get("/companies/{ticker}")
def get_company_profile(ticker: str):
    """Returns the full profile, sector data, and latest KPIs for a single ticker."""
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM companies WHERE id = ?", (ticker,))
        company = cur.fetchone()
        if not company:
            raise HTTPException(status_code=404, detail="Company not found")
            
        cur.execute("SELECT * FROM sectors WHERE company_id = ?", (ticker,))
        sector = cur.fetchone()
        
        cur.execute("SELECT * FROM financial_ratios WHERE company_id = ? ORDER BY year DESC LIMIT 1", (ticker,))
        latest_kpis = cur.fetchone()
        
        return {
            "profile": company,
            "sector": sector,
            "latest_kpis": latest_kpis
        }

@router.get("/companies/{ticker}/pl")
def get_company_pl(ticker: str, from_year: Optional[str] = None, to_year: Optional[str] = None):
    """Returns the P&L history with optional YYYY-MM year filtering."""
    with get_db() as conn:
        query = "SELECT * FROM profitandloss WHERE company_id = ?"
        params = [ticker]
        if from_year:
            query += " AND year >= ?"
            params.append(from_year)
        if to_year:
            query += " AND year <= ?"
            params.append(to_year)
        query += " ORDER BY year ASC"
        
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

@router.get("/companies/{ticker}/bs")
def get_company_bs(ticker: str, from_year: Optional[str] = None, to_year: Optional[str] = None):
    """Returns the Balance Sheet history with optional YYYY-MM year filtering."""
    with get_db() as conn:
        tables = [r['name'] for r in conn.cursor().execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        bs_table = "balancesheet" if "balancesheet" in tables else "balance_sheet"
        
        query = f"SELECT * FROM {bs_table} WHERE company_id = ?"
        params = [ticker]
        if from_year:
            query += " AND year >= ?"
            params.append(from_year)
        if to_year:
            query += " AND year <= ?"
            params.append(to_year)
        query += " ORDER BY year ASC"
        
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

@router.get("/companies/{ticker}/cashflow")
def get_company_cf(ticker: str, from_year: Optional[str] = None, to_year: Optional[str] = None):
    """Returns the Cash Flow history with optional YYYY-MM year filtering."""
    with get_db() as conn:
        query = "SELECT * FROM cashflow WHERE company_id = ?"
        params = [ticker]
        if from_year:
            query += " AND year >= ?"
            params.append(from_year)
        if to_year:
            query += " AND year <= ?"
            params.append(to_year)
        query += " ORDER BY year ASC"
        
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

@router.get("/companies/{ticker}/ratios")
def get_company_ratios(ticker: str, year: Optional[str] = None):
    """Returns all computed KPIs. Allows fetching a specific year."""
    with get_db() as conn:
        query = "SELECT * FROM financial_ratios WHERE company_id = ?"
        params = [ticker]
        if year:
            query += " AND year = ?"
            params.append(year)
        query += " ORDER BY year ASC"
        
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

@router.get("/companies/{ticker}/tearsheet")
def get_tearsheet(ticker: str):
    """Downloads the pre-generated PDF tearsheet."""
    file_path = f"reports/tearsheets/{ticker}_tearsheet.pdf"
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"Tearsheet not found for {ticker}")
    
    return FileResponse(file_path, media_type="application/pdf", filename=f"{ticker}_tearsheet.pdf")