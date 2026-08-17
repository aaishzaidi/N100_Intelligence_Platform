import sqlite3
from fastapi import APIRouter, HTTPException, Query
from typing import Optional

router = APIRouter()
DB_PATH = "data/nifty100.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@router.get("/screener")
def run_screener(
    min_roe: Optional[float] = None,
    max_de: Optional[float] = None,
    min_fcf: Optional[float] = None,
    sector: Optional[str] = None,
    min_rev_cagr_5yr: Optional[float] = None,
    min_pat_cagr_5yr: Optional[float] = None
):
    """Dynamic stock screener based on core financial metrics."""
    
    # Validation: Trigger HTTP 400 for invalid parameters
    if (min_roe is not None and min_roe < -1000) or (max_de is not None and max_de < 0):
        raise HTTPException(status_code=400, detail="Invalid parameter values provided.")

    with get_db() as conn:
        query = """
            SELECT c.id, c.company_name, s.broad_sector, 
                   r.return_on_equity_pct, r.debt_to_equity, 
                   r.free_cash_flow_cr, r.revenue_cagr_5yr, r.pat_cagr_5yr
            FROM companies c
            LEFT JOIN sectors s ON c.id = s.company_id
            LEFT JOIN financial_ratios r ON c.id = r.company_id
            WHERE r.year = (SELECT MAX(year) FROM financial_ratios WHERE company_id = c.id AND year != 'TTM')
        """
        params = []
        
        # Dynamically build the SQL query based on filters
        if min_roe is not None: 
            query += " AND r.return_on_equity_pct >= ?"
            params.append(min_roe)
        if max_de is not None: 
            query += " AND r.debt_to_equity <= ?"
            params.append(max_de)
        if min_fcf is not None: 
            query += " AND r.free_cash_flow_cr >= ?"
            params.append(min_fcf)
        if sector is not None: 
            query += " AND s.broad_sector = ?"
            params.append(sector)
        if min_rev_cagr_5yr is not None: 
            query += " AND r.revenue_cagr_5yr >= ?"
            params.append(min_rev_cagr_5yr)
        if min_pat_cagr_5yr is not None: 
            query += " AND r.pat_cagr_5yr >= ?"
            params.append(min_pat_cagr_5yr)
            
        cur = conn.cursor()
        cur.execute(query, params)
        results = [dict(row) for row in cur.fetchall()]
        
        return {"count": len(results), "results": results}