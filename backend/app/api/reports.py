from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from backend.app.auth.router import get_current_user
from backend.app.analysis.abc import perform_abc_analysis
from backend.app.services.reporting import reporting_service
from backend.app.analysis.stats import get_kpis
from backend.app.engine.engine import get_recommendations

router = APIRouter()

@router.get("/abc")
def get_abc_analysis(current_user: dict = Depends(get_current_user)):
    """
    Returns products classified by ABC methodology (Pareto).
    """
    try:
        return perform_abc_analysis()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/inventory-pdf")
def get_inventory_pdf(current_user: dict = Depends(get_current_user)):
    """
    Generates and returns an Executive PDF Report.
    """
    try:
        # Gather data
        stats = get_kpis()
        abc = perform_abc_analysis()
        recs = get_recommendations()
        
        # Generate PDF
        pdf_path = reporting_service.generate_inventory_report(stats, abc, recs)
        
        return FileResponse(pdf_path, media_type='application/pdf', filename='Prescripto_Executive_Report.pdf')
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
