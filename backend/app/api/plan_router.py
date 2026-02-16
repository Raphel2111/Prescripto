from fastapi import APIRouter, Depends, HTTPException
from backend.app.auth.router import get_current_user

router = APIRouter()

# ============================================
# SUBSCRIPTION & PLAN ENDPOINTS
# ============================================

@router.get("/plan")
def get_my_plan(current_user = Depends(get_current_user)):
    """Get current user's plan and limits."""
    try:
        from backend.app.api.subscription import get_user_plan as fetch_plan
        return fetch_plan(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/pricing")
def get_pricing(current_user = Depends(get_current_user)):
    """Get pricing table for upgrade page."""
    try:
        from backend.app.api.subscription import get_pricing_table, get_user_plan
        return {
            "plans": get_pricing_table(),
            "current": get_user_plan(current_user.id)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/trial")
def start_free_trial(current_user = Depends(get_current_user)):
    """Start a 14-day free trial of Pro plan."""
    try:
        from backend.app.api.subscription import start_trial
        return start_trial(current_user.id, plan="pro", days=14)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/feature-check")
def check_feature_access(feature: str, current_user = Depends(get_current_user)):
    """Check if user can access a specific feature."""
    try:
        from backend.app.api.subscription import can_access_feature
        return can_access_feature(current_user.id, feature)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# ONBOARDING ENDPOINTS
# ============================================

@router.get("/onboarding/status")
def get_onboarding(current_user = Depends(get_current_user)):
    """Get user's onboarding progress."""
    try:
        from backend.app.api.subscription import get_onboarding_status
        return get_onboarding_status(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/onboarding/step")
def complete_onboarding_step(request: dict, current_user = Depends(get_current_user)):
    """Mark an onboarding step as complete."""
    try:
        from backend.app.api.subscription import update_onboarding_step
        return update_onboarding_step(current_user.id, request.get("step"), True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/onboarding/skip")
def skip_user_onboarding(current_user = Depends(get_current_user)):
    """Skip onboarding for user."""
    try:
        from backend.app.api.subscription import skip_onboarding
        return skip_onboarding(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
