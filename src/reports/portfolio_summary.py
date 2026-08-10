import os
import sqlite3
import pandas as pd
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

def get_trend_indicator(latest_val, prev_val, inverse=False):
    """
    Compares latest to previous. 
    Returns formatted string with color.
    inverse=True means a lower value is better (e.g., Debt/Equity).
    """
    if pd.isna(latest_val) or pd.isna(prev_val) or prev_val == 0:
        return " N/A"
        
    pct_change = ((latest_val - prev_val) / abs(prev_val)) * 100
    
    if abs(pct_change) <= 2.0:
        return "➡️ FLAT"
        
    if pct_change > 2.0:
        # Value went up
        color = "red" if inverse else "green"
        return f"⬆️ UP"
    else:
        # Value went down
        color = "green" if inverse else "red"
        return f"⬇️ DOWN"

def generate_portfolio_summary():
    print("Starting Day 35: Portfolio Summary Generation...")
    db_path = "data/nifty100.db"
    os.makedirs("reports/portfolio", exist_ok=True)
    pdf_path = "reports/portfolio/portfolio_summary.pdf"
    
    # Fetch the last 2 years of data for all companies to compute YoY trends
    query = """
    SELECT r.company_id, r.year, c.company_name, s.broad_sector,
           r.return_on_equity_pct, c.roce_percentage, r.debt_to_equity, r.free_cash_flow_cr,
           p.sales, p.net_profit
    FROM financial_ratios r
    JOIN companies c ON r.company_id = c.id
    LEFT JOIN sectors s ON r.company_id = s.company_id
    LEFT JOIN profitandloss p ON r.company_id = p.company_id AND r.year = p.year
    WHERE r.year != 'TTM'
    ORDER BY c.company_name ASC, r.year DESC
    """
    
    with sqlite3.connect(db_path) as conn:
        df = pd.read_sql_query(query, conn)

    doc = SimpleDocTemplate(pdf_path, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    elements = []
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(name='Title', fontSize=22, textColor=colors.whitesmoke, alignment=1)
    sub_style = ParagraphStyle(name='Sub', fontSize=14, textColor=colors.lightgrey, alignment=1)
    
    # Group by company
    grouped = df.groupby('company_id')
    
    # We process companies in alphabetical order by name
    companies_sorted = df[['company_id', 'company_name']].drop_duplicates().sort_values('company_name')
    
    success_count = 0
    
    for _, row in companies_sorted.iterrows():
        cid = row['company_id']
        c_name = row['company_name']
        
        g = grouped.get_group(cid).reset_index(drop=True)
        if len(g) < 2: continue # Need at least 2 years for trend
        
        latest = g.iloc[0]
        prev = g.iloc[1]
        sector = latest['broad_sector'] if pd.notna(latest['broad_sector']) else "Unknown Sector"
        
        # --- Header ---
        header_data = [
            [Paragraph(f"{c_name} ({cid})", title_style)],
            [Paragraph(f"{sector}", sub_style)]
        ]
        header_table = Table(header_data, colWidths=[6.5 * inch])
        header_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.darkslategray),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('TOPPADDING', (0,0), (-1,-1), 12),
            ('BOTTOMPADDING', (0,0), (-1,-1), 12)
        ]))
        
        elements.append(header_table)
        elements.append(Spacer(1, 0.5 * inch))
        
        # --- KPI Table ---
        # Define the 6 KPIs. Tuple: (Display Name, Column, Inverse Logic)
        kpis = [
            ("Revenue (Cr)", "sales", False),
            ("Net Profit (Cr)", "net_profit", False),
            ("ROE (%)", "return_on_equity_pct", False),
            ("ROCE (%)", "roce_percentage", False),
            ("Debt to Equity", "debt_to_equity", True),
            ("Free Cash Flow (Cr)", "free_cash_flow_cr", False)
        ]
        
        table_data = [["Metric", "Previous Year", "Latest Year", "YoY Trend"]]
        
        for name, col, inverse in kpis:
            val_latest = latest.get(col)
            val_prev = prev.get(col)
            
            trend_html = get_trend_indicator(val_latest, val_prev, inverse)
            
            # Format numbers neatly
            str_prev = f"{val_prev:,.1f}" if pd.notna(val_prev) else "N/A"
            str_latest = f"{val_latest:,.1f}" if pd.notna(val_latest) else "N/A"
            
            table_data.append([
                Paragraph(f"{name}", styles['Normal']),
                str_prev,
                str_latest,
                Paragraph(trend_html, styles['Normal'])
            ])
            
        kpi_table = Table(table_data, colWidths=[2*inch, 1.5*inch, 1.5*inch, 1.5*inch])
        kpi_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0,0), (-1,0), colors.black),
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 10),
            ('TOPPADDING', (0,0), (-1,-1), 10)
        ]))
        
        elements.append(kpi_table)
        elements.append(PageBreak())
        success_count += 1
        
    doc.build(elements)
    print(f"SUCCESS: Generated Portfolio Summary for {success_count} companies.")
    print(f"Saved to: {pdf_path}")

if __name__ == "__main__":
    generate_portfolio_summary()