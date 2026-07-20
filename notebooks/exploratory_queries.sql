-- Nifty 100 Intelligence Platform
-- Sprint 1: Exploratory Queries (Day 7)

-- 1. Total number of companies loaded (Should be 92)
SELECT COUNT(*) AS total_companies 
FROM companies;

-- 2. Companies with the highest face value
SELECT company_name, id AS ticker, face_value 
FROM companies 
ORDER BY face_value DESC 
LIMIT 5;

-- 3. Number of companies missing a sector assignment
SELECT COUNT(*) AS missing_sector 
FROM sectors 
WHERE sector IS NULL OR sector = '';

-- 4. Top 5 companies by latest trailing twelve months (TTM) sales
SELECT company_id, sales, operating_profit 
FROM profitandloss 
WHERE year = 'TTM' 
ORDER BY sales DESC 
LIMIT 5;

-- 5. Average Operating Profit Margin (OPM) across the index for TTM
SELECT ROUND(AVG(opm_percentage), 2) AS avg_ttm_opm 
FROM profitandloss 
WHERE year = 'TTM' AND opm_percentage != 0;

-- 6. Check for orphaned records (Foreign Key Integrity Check)
-- Are there any P&L records for companies not in our master table?
SELECT p.company_id, COUNT(p.year) AS record_count
FROM profitandloss p
LEFT JOIN companies c ON p.company_id = c.id
WHERE c.id IS NULL
GROUP BY p.company_id;

-- 7. Companies with the highest current market capitalization
SELECT company_id, market_cap_cr 
FROM market_cap 
ORDER BY market_cap_cr DESC 
LIMIT 5;

-- 8. The 5 most consistently growing companies (by 5-year sales growth)
SELECT company_id, sales_growth_5yr 
FROM analysis 
ORDER BY sales_growth_5yr DESC 
LIMIT 5;

-- 9. Latest Cash Flow summary for a specific company (e.g., Reliance)
SELECT year, cash_from_operating_activity, net_cash_flow 
FROM cashflow 
WHERE company_id = 'RELIANCE' 
ORDER BY year DESC 
LIMIT 5;

-- 10. Balance sheet check: Companies with the highest borrowing in their latest reported year
SELECT company_id, year, borrowings 
FROM balancesheet 
WHERE year != 'TTM' 
ORDER BY borrowings DESC 
LIMIT 5;