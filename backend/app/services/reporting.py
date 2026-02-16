from fpdf import FPDF
from datetime import datetime
import os

class PDFReport(FPDF):
    def header(self):
        # Logo could go here
        self.set_font('Arial', 'B', 15)
        self.cell(80)
        self.cell(30, 10, 'PrescriptoAI Executive Report', 0, 0, 'C')
        self.ln(20)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}/{{nb}}', 0, 0, 'C')

class ReportingService:
    def generate_inventory_report(self, stats, abc_data, recs):
        pdf = PDFReport()
        pdf.alias_nb_pages()
        pdf.add_page()
        pdf.set_font('Arial', '', 12)
        
        # Title Data
        pdf.set_font('Arial', 'B', 12)
        pdf.cell(0, 10, f'Date: {datetime.now().strftime("%Y-%m-%d")}', 0, 1)
        pdf.ln(5)
        
        # Section 1: Executive Summary
        pdf.set_font('Arial', 'B', 14)
        pdf.cell(0, 10, '1. Executive Summary', 0, 1)
        pdf.set_font('Arial', '', 12)
        pdf.cell(0, 10, f"Total Revenue: {stats.get('total_revenue', 0):,.2f} EUR", 0, 1)
        pdf.cell(0, 10, f"Total Transactions: {stats.get('total_transactions', 0)}", 0, 1)
        pdf.ln(5)
        
        # Section 2: ABC Analysis
        pdf.set_font('Arial', 'B', 14)
        pdf.cell(0, 10, '2. Portfolio Analysis (ABC Class)', 0, 1)
        pdf.set_font('Arial', '', 10)
        
        # Table Header
        pdf.set_fill_color(200, 220, 255)
        pdf.cell(80, 10, 'Product', 1, 0, 'L', 1)
        pdf.cell(60, 10, 'Revenue', 1, 0, 'R', 1)
        pdf.cell(30, 10, 'Class', 1, 1, 'C', 1)
        
        # Table Body (Top 10 only for brevity)
        for item in abc_data[:15]:
            pdf.cell(80, 10, str(item['product_name'])[:35], 1)
            pdf.cell(60, 10, f"{item['total_revenue']:,.2f}", 1, 0, 'R')
            
            # Highlight A items
            if item['abc_class'] == 'A':
                pdf.set_text_color(0, 100, 0)
                pdf.set_font('Arial', 'B', 10)
            else:
                pdf.set_text_color(0, 0, 0)
                pdf.set_font('Arial', '', 10)
                
            pdf.cell(30, 10, item['abc_class'], 1, 1, 'C')
            
            # Reset
            pdf.set_text_color(0, 0, 0)
            pdf.set_font('Arial', '', 10)
            
        pdf.ln(10)
        
        # Section 3: Recommendations
        pdf.set_font('Arial', 'B', 14)
        pdf.cell(0, 10, '3. AI Recommendations', 0, 1)
        pdf.set_font('Arial', '', 10)
        
        for rec in recs[:5]:
             pdf.multi_cell(0, 10, f"- [{rec['action']}] {rec.get('product_name', 'Product')}: {rec['reason']}")
             
        # Output
        filename = f"report_{datetime.now().strftime('%Y%m%d%H%M%S')}.pdf"
        output_path = os.path.join("/app", filename) # Save in container temp
        pdf.output(output_path)
        return output_path

reporting_service = ReportingService()
