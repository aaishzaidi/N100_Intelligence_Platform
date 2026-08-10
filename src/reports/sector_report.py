import os
import sqlite3
import pandas as pd
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

def generate_sector_reports():
    print("Starting Day 34: Batch Sector Report Generation...")
    db_path = "data/nifty100.db"
    os.makedirs("reports/sector", exist_ok=True)
    
    # FIX: Changed r.roce_percentage to c.roce_percentage
    query = """
    WITH LatestYear AS (SELECT company_id, MAX(year) as max_year FROM financial_ratios GROUP BY company_id)
    SELECT r.company_id, c.company_name, s.broad_sector, 
           r.return_on_equity_pct, c.roce_percentage, r.net_profit_margin_pct,
           r.debt_to_equity, r.free_cash_flow_cr, r.pat_cagr_5yr, r.revenue_cagr_5yr,
           p.sales
    FROM financial_ratios r
    JOIN LatestYear ly ON r.company_id = ly.company_id AND r.year = ly.max_year
    JOIN companies c ON r.company_id = c.id
    LEFT JOIN sectors s ON r.company_id = s.company_id
    LEFT JOIN profitandloss p ON r.company_id = p.company_id AND r.year = p.year
    WHERE s.broad_sector IS NOT NULL
    """
    
    with sqlite3.connect(db_path) as conn:
        df = pd.read_sql_query(query, conn)
        
    sectors = df['broad_sector'].unique()
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(name='TitleStyle', fontSize=18, textColor=colors.whitesmoke, alignment=1)
    
    success_count = 0
    for sector in sectors:
        sector_df = df[df['broad_sector'] == sector].copy()
        if sector_df.empty: continue
        
        # Clean string for filename to avoid slash errors (e.g. IT/Software)
        safe_sector_name = str(sector).replace(' ', '_').replace('/', '_')
        pdf_path = f"reports/sector/{safe_sector_name}_report.pdf"
        
        # Use landscape layout for wide tables
        doc = SimpleDocTemplate(pdf_path, pagesize=landscape(letter), rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
        elements = []
        
        # --- Page 1: Sector Summary ---
        header_data = [[Paragraph(f"{sector} Sector - Quantitative Summary", title_style)]]
        header_table = Table(header_data, colWidths=[10 * inch])
        header_table.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), colors.navy),
                                          ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                                          ('TOPPADDING', (0,0), (-1,-1), 10),
                                          ('BOTTOMPADDING', (0,0), (-1,-1), 10)]))
        elements.append(header_table)
        elements.append(Spacer(1, 0.3 * inch))
        
        # Medians
        medians = sector_df[['return_on_equity_pct', 'roce_percentage', 'debt_to_equity', 
                             'free_cash_flow_cr', 'pat_cagr_5yr', 'revenue_cagr_5yr']].median()
                             
        elements.append(Paragraph("Sector Medians", styles['Heading2']))
        median_data = [
            ["ROE", "ROCE", "Debt/Equity", "FCF (Cr)", "PAT CAGR 5Y", "Rev CAGR 5Y"],
            [f"{medians['return_on_equity_pct']:.1f}%", f"{medians['roce_percentage']:.1f}%", 
             f"{medians['debt_to_equity']:.2f}", f"₹{medians['free_cash_flow_cr']:.0f}", 
             f"{medians['pat_cagr_5yr']:.1f}%", f"{medians['revenue_cagr_5yr']:.1f}%"]
        ]
        
        median_table = Table(median_data, colWidths=[1.6*inch]*6)
        median_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold')
        ]))
        elements.append(median_table)
        elements.append(PageBreak())
        
        # --- Page 2: Companies Table ---
        elements.append(header_table)
        elements.append(Spacer(1, 0.2 * inch))
        elements.append(Paragraph(f"All Companies in {sector}", styles['Heading2']))
        
        table_data = [["Company", "Sales", "ROE", "ROCE", "NPM", "D/E", "FCF", "PAT CAGR", "Rev CAGR"]]
        
        for _, row in sector_df.sort_values(by='sales', ascending=False).iterrows():
            table_data.append([
                Paragraph(row['company_name'], styles['Normal']),
                f"₹{row['sales']:.0f}" if pd.notna(row['sales']) else "N/A",
                f"{row['return_on_equity_pct']:.1f}%" if pd.notna(row['return_on_equity_pct']) else "N/A",
                f"{row['roce_percentage']:.1f}%" if pd.notna(row['roce_percentage']) else "N/A",
                f"{row['net_profit_margin_pct']:.1f}%" if pd.notna(row['net_profit_margin_pct']) else "N/A",
                f"{row['debt_to_equity']:.2f}" if pd.notna(row['debt_to_equity']) else "N/A",
                f"₹{row['free_cash_flow_cr']:.0f}" if pd.notna(row['free_cash_flow_cr']) else "N/A",
                f"{row['pat_cagr_5yr']:.1f}%" if pd.notna(row['pat_cagr_5yr']) else "N/A",
                f"{row['revenue_cagr_5yr']:.1f}%" if pd.notna(row['revenue_cagr_5yr']) else "N/A"
            ])
            
        comp_table = Table(table_data, colWidths=[2*inch, 1*inch, 1*inch, 1*inch, 1*inch, 1*inch, 1*inch, 1*inch, 1*inch])
        comp_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold')
        ]))
        
        elements.append(comp_table)
        doc.build(elements)
        success_count += 1
        
    print(f"SUCCESS: Generated {success_count} Sector Reports in reports/sector/")

if __name__ == "__main__":
    generate_sector_reports()