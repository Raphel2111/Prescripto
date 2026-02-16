from backend.app.analysis.abc import perform_abc_analysis
from backend.app.services.reporting import reporting_service
from backend.app.analysis.stats import get_kpis
from backend.app.engine.engine import get_recommendations
import os

print("--- VERIFYING ABC ANALYSIS ---")
abc = perform_abc_analysis()
print(f"✅ ABC Data Length: {len(abc)}")
if abc:
    print(f"   Top Item: {abc[0]['product_name']} ({abc[0]['abc_class']})")

print("\n--- VERIFYING PDF GENERATION ---")
stats = get_kpis()
recs = get_recommendations()
pdf_path = reporting_service.generate_inventory_report(stats, abc, recs)

if os.path.exists(pdf_path):
    print(f"✅ PDF Generated at: {pdf_path}")
    print(f"   Size: {os.path.getsize(pdf_path)} bytes")
else:
    print("❌ PDF Generation Failed")
