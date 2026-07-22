-- Day 14 Screener Preview: High ROE, Low Debt
-- Target Result: Between 15 and 50 companies

WITH LatestYear AS (
    SELECT company_id, MAX(year) as max_year
    FROM financial_ratios
    GROUP BY company_id
)
SELECT 
    c.company_name,
    r.year,
    ROUND(r.return_on_equity_pct, 2) as roe,
    ROUND(r.debt_to_equity, 2) as de_ratio
FROM financial_ratios r
JOIN companies c ON r.company_id = c.id
JOIN LatestYear ly ON r.company_id = ly.company_id AND r.year = ly.max_year
WHERE r.return_on_equity_pct > 15.0 
  AND r.debt_to_equity < 1.0
ORDER BY r.return_on_equity_pct DESC;