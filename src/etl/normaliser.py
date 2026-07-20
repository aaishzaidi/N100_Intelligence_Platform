import re

def normalize_ticker(ticker: str) -> str:
    """
    Standardises the NSE ticker symbol.
    Strips whitespace and converts to uppercase.
    Preserves valid special characters like hyphens and ampersands.
    """
    if not isinstance(ticker, str) or not ticker.strip():
        raise ValueError("MISSING: Invalid ticker format.")
    
    return ticker.strip().upper()

def normalize_year(year_val) -> str:
    """
    Converts varied financial year formats to YYYY-MM.
    Handles: 'Mar-23', 'Mar 23', 'March-2023', '2023', '2024.0', '2024.5', 'FY23', 'TTM'.
    Raises ValueError for unparseable garbage.
    """
    year_str = str(year_val).strip()

    # Pass-through for Trailing Twelve Months (TTM)
    if year_str.upper() == "TTM":
        return "TTM"

    # Pass-through if it is already perfectly formatted (YYYY-MM)
    if re.match(r'^\d{4}-\d{2}$', year_str):
        return year_str

    # 1. BULLETPROOF NUMERIC HANDLING
    try:
        num = float(year_str)
        if 1900 <= num <= 2100:
            return f"{int(num)}-03"
    except ValueError:
        pass # It's not a pure number, move on to text parsing

    # Handle FY format (e.g., FY23 -> 2023-03)
    if year_str.upper().startswith("FY"):
        val = year_str[2:].strip()
        if len(val) == 2:
            return f"20{val}-03"
        elif len(val) == 4:
            return f"{val}-03"

    # Map month strings to their numeric equivalents
    month_map = {
        "jan": "01", "feb": "02", "mar": "03", "apr": "04",
        "may": "05", "jun": "06", "jul": "07", "aug": "08",
        "sep": "09", "oct": "10", "nov": "11", "dec": "12"
    }

    # Regex to catch formats like (Month)-(Year) or (Month) (Year)
    match = re.search(r'([A-Za-z]+)[\s\-]*(\d+)', year_str)
    if match:
        month_str, yr = match.groups()
        month_key = month_str.lower()
        
        # Resolve the month string to a 2-digit number
        month_num = None
        for key in month_map:
            if month_key.startswith(key):
                month_num = month_map[key]
                break
        
        if month_num:
            # Resolve year to 4 digits (e.g., '23' -> '2023')
            if len(yr) == 2:
                yr = f"20{yr}"
            return f"{yr}-{month_num}"

    # If it reaches here, it's unparseable garbage
    raise ValueError(f"PARSE ERROR: Could not normalize year value '{year_val}'")