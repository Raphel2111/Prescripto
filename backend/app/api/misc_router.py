from fastapi import APIRouter, Depends, HTTPException, Header
from backend.app.auth.router import get_current_user

router = APIRouter()

# ============================================
# ADMIN ANALYTICS
# ============================================

@router.get("/admin/users")
def admin_user_metrics(days: int = 30, current_user = Depends(get_current_user)):
    try:
        from backend.app.api.admin_analytics import verify_admin, get_user_metrics
        if not verify_admin(current_user.id):
            raise HTTPException(status_code=403, detail="Admin access required")
        return get_user_metrics(days=days)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================
# MOBILE SDK
# ============================================

@router.get("/mobile/alerts")
def mobile_get_alerts(include_read: bool = False, current_user = Depends(get_current_user)):
    try:
        from backend.app.api.mobile_sdk import get_user_alerts
        return get_user_alerts(current_user.id, include_read)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================
# WEBHOOKS
# ============================================

@router.get("/webhooks")
def webhooks_list(current_user = Depends(get_current_user)):
    try:
        from backend.app.api.webhooks import list_webhooks
        return list_webhooks(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================
# PUBLIC API
# ============================================

@router.get("/keys")
def list_api_keys_endpoint(current_user = Depends(get_current_user)):
    try:
        from backend.app.api.public_api import list_api_keys
        return list_api_keys(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
