# Performance & Integration Notes

- **Load Test Result**: 10 concurrent API calls to Screener completed in 0.0596s (Target < 10s).
- **Average Latency**: 0.0470s per request.
- **Database Optimization**: Applied SQLite indexes on `company_id` and `year` across all 4 time-series tables, improving read speeds.
- **End-to-End Integration**: Streamlit (Port 8501) and FastAPI (Port 8000) executed concurrently with zero port conflicts.
- **Dashboard Performance**: Company Profile screen load times observed consistently under 3 seconds per ticker during testing.
