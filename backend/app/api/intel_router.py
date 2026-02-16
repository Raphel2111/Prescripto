from fastapi import APIRouter, Depends, HTTPException, Header
from backend.app.auth.router import get_current_user

router = APIRouter()

# ============================================
# INTELLIGENCE & DECISIONS
# ============================================

@router.get("/risk-score")
def get_risk_score(current_user = Depends(get_current_user)):
    try:
        from backend.app.api.intelligence import calculate_risk_score
        return calculate_risk_score(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/history")
def get_health_history(days: int = 90, current_user = Depends(get_current_user)):
    try:
        from backend.app.api.health_tracker import get_health_history as fetch_history
        return {"history": fetch_history(current_user.id, days)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/track")
def track_decision(request: dict, current_user = Depends(get_current_user)):
    try:
        from backend.app.api.notifications import record_decision
        return record_decision(user_id=current_user.id, **request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
