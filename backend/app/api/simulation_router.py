from fastapi import APIRouter, Depends, HTTPException
from backend.app.auth.router import get_current_user

router = APIRouter()

@router.post("/what-if")
def simulation_what_if(request: dict, current_user = Depends(get_current_user)):
    """
    Private simulation endpoint for the dashboard.
    """
    try:
        from backend.app.api.simulation import run_what_if_scenario
        
        sku = request.get("sku")
        current_stock = request.get("current_stock")
        daily_sales = request.get("daily_sales")
        incoming_stock = request.get("incoming_stock", 500)
        lead_time = request.get("lead_time", 20)
        delay_days = request.get("delay_days", 0)
        surge_pct = request.get("surge_pct", 0)
        
        result = run_what_if_scenario(
            sku=sku,
            current_stock=current_stock,
            daily_sales=daily_sales,
            incoming_stock=incoming_stock,
            lead_time=lead_time,
            delay_days=delay_days,
            surge_pct=surge_pct
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
