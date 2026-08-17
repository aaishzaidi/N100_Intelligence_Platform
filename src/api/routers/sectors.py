import sqlite3
from fastapi import APIRouter, HTTPException

router = APIRouter()
DB_PATH = "data/nifty100.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@router.get("/sectors")
def get_all_sectors():
    """Returns all sectors with company counts and median metrics."""
    with get_db() as conn:
        cur = conn.cursor()
        query = """
            SELECT s.broad_sector as sector, COUNT(DISTINCT c.id) as company_count,
                   ROUND(AVG(r.return_on_equity_pct), 2) as avg_roe,
                   ROUND(AVG(r.debt_to_equity), 2) as avg_de
            FROM sectors s
            JOIN companies c ON s.company_id = c.id
            JOIN financial_ratios r ON c.id = r.company_id
            WHERE r.year = (SELECT MAX(year) FROM financial_ratios WHERE company_id = c.id AND year != 'TTM')
            GROUP BY s.broad_sector
            HAVING s.broad_sector IS NOT NULL
        """
        cur.execute(query)
        return [dict(row) for row in cur.fetchall()]

@router.get("/sectors/{sector}/companies")
def get_sector_companies(sector: str):
    """Returns all companies belonging to a specific sector."""
    with get_db() as conn:
        cur = conn.cursor()
        query = """
            SELECT c.id, c.company_name, r.return_on_equity_pct, r.debt_to_equity
            FROM companies c
            JOIN sectors s ON c.id = s.company_id
            JOIN financial_ratios r ON c.id = r.company_id
            WHERE s.broad_sector = ? 
            AND r.year = (SELECT MAX(year) FROM financial_ratios WHERE company_id = c.id AND year != 'TTM')
        """
        cur.execute(query, (sector,))
        rows = cur.fetchall()
        
        if not rows:
            raise HTTPException(status_code=404, detail=f"Unknown sector '{sector}' or no companies found.")
            
        return [dict(row) for row in rows]