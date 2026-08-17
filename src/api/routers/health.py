from fastapi import APIRouter
import time
import sqlite3

router = APIRouter()
START_TIME = time.time()

def get_db_connection():
    conn = sqlite3.connect("data/nifty100.db")
    conn.row_factory = sqlite3.Row
    return conn

@router.get("/health")
def health_check():
    uptime = time.time() - START_TIME
    db_row_counts = {}
    
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = cursor.fetchall()
            for table in tables:
                table_name = table['name']
                cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                db_row_counts[table_name] = cursor.fetchone()[0]
    except Exception as e:
        db_row_counts = {"error": str(e)}

    return {
        "status": "ok",
        "uptime_seconds": round(uptime, 2),
        "version": "1.0.0",
        "db_row_counts": db_row_counts
    }