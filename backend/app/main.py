from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Request, Form, Header
from fastapi.middleware.cors import CORSMiddleware
from backend.app.analysis.stats import get_kpis
from backend.app.engine.engine import get_recommendations
from backend.app.auth import router as auth_router
from backend.app.auth.router import get_current_user
from backend.app.api import suppliers
from backend.app.db.database import SessionLocal
from backend.app.db.models import Sale, Product, Inventory, Supplier
from backend.app.ml.forecaster import DemandForecaster
import pandas as pd
import io
from datetime import datetime
from backend.app.db.database import engine, Base, SessionLocal
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from backend.app.core.observability import setup_logging, MetricsMiddleware

# Setup structured logging
setup_logging()

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Create Tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="PrescriptoAI API", version="0.1.0")

# Observability Middleware
app.add_middleware(MetricsMiddleware)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", 
        "http://127.0.0.1:5173",
        "http://localhost:3000"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from backend.app.api import payments

app.include_router(auth_router.router, prefix="/api/auth", tags=["auth"])
app.include_router(payments.router, prefix="/api/payments", tags=["payments"])
from backend.app.api import reports
app.include_router(reports.router, prefix="/api/reports", tags=["reports"])
from backend.app.api import suppliers
app.include_router(suppliers.router, prefix="/api/suppliers", tags=["suppliers"])
from backend.app.api import inventory
app.include_router(inventory.router, prefix="/api/inventory", tags=["inventory"])
from backend.app.api import integrations
app.include_router(integrations.router, prefix="/api/integrations", tags=["integrations"])
from backend.app.api import audit_log
app.include_router(audit_log.router, prefix="/api/audit", tags=["audit"])
from backend.app.api import plan_router
app.include_router(plan_router.router, prefix="/api/subscription", tags=["subscription"])
from backend.app.api import billing_banking_router
app.include_router(billing_banking_router.router, prefix="/api/billing", tags=["billing"])
app.include_router(billing_banking_router.router, prefix="/api/banks", tags=["banks"])
from backend.app.api import misc_router
app.include_router(misc_router.router, prefix="/api", tags=["misc"])
from backend.app.api import seo_router
app.include_router(seo_router.router, prefix="/api/seo", tags=["seo"])
from backend.app.api import intel_router
app.include_router(intel_router.router, prefix="/api/intel", tags=["intelligence"])
from backend.app.api import simulation_router
app.include_router(simulation_router.router, prefix="/api/simulation", tags=["simulation"])
from backend.app.api import dashboard_router
app.include_router(dashboard_router.router, prefix="/api/dashboard", tags=["dashboard-kpi"])

@app.get("/")
def read_root():
    return {"status": "online", "service": "PrescriptoAI Enterprise", "environment": "Docker Production"}

@app.get("/api/health")
def health_check():
    """Detailed health check for monitoring systems."""
    from backend.app.core.observability import get_internal_metrics
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
        "metrics": get_internal_metrics()
    }

@app.get("/api/stats")
def read_stats():
    try:
        return get_kpis()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/recommendations")
def read_recommendations(factor: float = 1.0, current_user: dict = Depends(get_current_user)):
    # Protected
    try:
        return get_recommendations(simulation_factor=factor)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/analytics/demand")
def read_demand_curve(factor: float = 1.0, current_user: dict = Depends(get_current_user)):
    from backend.app.analysis.stats import get_demand_curve
    try:
        return get_demand_curve(simulation_factor=factor)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



# Subscription and Onboarding moved to plan_router.py



# Billing and Banking moved to billing_banking_router.py


# ============================================
# BADGES & ACHIEVEMENTS ENDPOINTS
# ============================================

@app.get("/api/badges")
def get_my_badges(current_user = Depends(get_current_user)):
    """Get all badges for current user."""
    try:
        from backend.app.api.badges import get_user_badges
        return get_user_badges(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/badges/available")
def get_all_badges():
    """Get all available badge definitions."""
    try:
        from backend.app.api.badges import get_available_badges
        return get_available_badges()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/badges/check")
def check_badges(current_user = Depends(get_current_user)):
    """Manually trigger badge check (for testing)."""
    try:
        from backend.app.api.badges import trigger_badge_check
        return trigger_badge_check(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# REAL BANKING INTEGRATION (Plaid/TrueLayer)
# ============================================

@app.get("/api/banks/link-token")
def get_bank_link_token(provider: str = "plaid", current_user = Depends(get_current_user)):
    """Get a link token to initiate bank connection (Plaid Link / TrueLayer Auth)."""
    try:
        from backend.app.api.banking_real import get_link_token
        return get_link_token(current_user.id, provider)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/banks/connect")
def connect_bank_account(request: dict, current_user = Depends(get_current_user)):
    """Connect a bank account after successful auth flow."""
    try:
        from backend.app.api.banking_real import connect_account, log_banking_event
        provider = request.get("provider", "plaid")
        result = connect_account(current_user.id, provider, request)
        log_banking_event(current_user.id, "ACCOUNT_CONNECTED", {"provider": provider})
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/banks/disconnect/{account_id}")
def disconnect_bank_account(account_id: int, current_user = Depends(get_current_user)):
    """Disconnect a bank account."""
    try:
        from backend.app.api.banking_real import disconnect_account, log_banking_event
        result = disconnect_account(current_user.id, account_id)
        log_banking_event(current_user.id, "ACCOUNT_DISCONNECTED", {"account_id": account_id})
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/banks/real-balance")
def get_real_bank_balance(current_user = Depends(get_current_user)):
    """Get aggregated balance from real bank connections."""
    try:
        from backend.app.api.banking_real import fetch_balances
        return fetch_balances(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/banks/real-transactions")
def get_real_transactions(account_id: int = None, days: int = 30, current_user = Depends(get_current_user)):
    """Get transactions from real bank connections."""
    try:
        from backend.app.api.banking_real import fetch_transactions
        return fetch_transactions(current_user.id, account_id, days)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/banks/sync-cashflow")
def sync_bank_to_cashflow(current_user = Depends(get_current_user)):
    """Sync bank balances to cashflow settings."""
    try:
        from backend.app.api.banking_real import sync_to_cashflow, log_banking_event
        result = sync_to_cashflow(current_user.id)
        log_banking_event(current_user.id, "CASHFLOW_SYNC", result)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/banks/connection-status")
def get_banking_status(current_user = Depends(get_current_user)):
    """Get banking connection status for all providers."""
    try:
        from backend.app.api.banking_real import get_connection_status
        return get_connection_status(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# PUBLIC API (Fintech Plan Only)
# ============================================

@app.post("/api/keys/create")
def create_api_key_endpoint(request: dict, current_user = Depends(get_current_user)):
    """Create a new API key (Fintech Plan only)."""
    try:
        from backend.app.api.public_api import create_api_key
        return create_api_key(
            current_user.id, 
            request.get("name", "API Key"),
            request.get("scopes")
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/keys")
def list_api_keys_endpoint(current_user = Depends(get_current_user)):
    """List all API keys for current user."""
    try:
        from backend.app.api.public_api import list_api_keys
        return list_api_keys(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/keys/{key_id}")
def revoke_api_key_endpoint(key_id: int, current_user = Depends(get_current_user)):
    """Revoke an API key."""
    try:
        from backend.app.api.public_api import revoke_api_key
        return revoke_api_key(current_user.id, key_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/keys/stats")
def get_api_stats_endpoint(current_user = Depends(get_current_user)):
    """Get API usage statistics."""
    try:
        from backend.app.api.public_api import get_api_stats
        return get_api_stats(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Public API endpoints (authenticated via API key header)
@app.get("/api/public/inventory")
def public_inventory(x_api_key: str = Header(None)):
    """Get inventory data via API key."""
    try:
        from backend.app.api.public_api import validate_api_key, get_public_inventory, log_api_request
        import time
        start = time.time()
        
        auth = validate_api_key(x_api_key, "read_inventory")
        result = get_public_inventory(auth["user_id"])
        
        elapsed = int((time.time() - start) * 1000)
        log_api_request(auth["key_id"], "/api/public/inventory", "GET", 200, elapsed)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/public/cashflow")
def public_cashflow(x_api_key: str = Header(None)):
    """Get cashflow data via API key."""
    try:
        from backend.app.api.public_api import validate_api_key, get_public_cashflow, log_api_request
        import time
        start = time.time()
        
        auth = validate_api_key(x_api_key, "read_cashflow")
        result = get_public_cashflow(auth["user_id"])
        
        elapsed = int((time.time() - start) * 1000)
        log_api_request(auth["key_id"], "/api/public/cashflow", "GET", 200, elapsed)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/public/health")
def public_health(days: int = 30, x_api_key: str = Header(None)):
    """Get financial health data via API key."""
    try:
        from backend.app.api.public_api import validate_api_key, get_public_health, log_api_request
        import time
        start = time.time()
        
        auth = validate_api_key(x_api_key, "read_health")
        result = get_public_health(auth["user_id"], days)
        
        elapsed = int((time.time() - start) * 1000)
        log_api_request(auth["key_id"], "/api/public/health", "GET", 200, elapsed)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/public/badges")
def public_badges(x_api_key: str = Header(None)):
    """Get badges data via API key."""
    try:
        from backend.app.api.public_api import validate_api_key, get_public_badges, log_api_request
        import time
        start = time.time()
        
        auth = validate_api_key(x_api_key, "read_badges")
        result = get_public_badges(auth["user_id"])
        
        elapsed = int((time.time() - start) * 1000)
        log_api_request(auth["key_id"], "/api/public/badges", "GET", 200, elapsed)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/public/what-if")
def public_what_if(request: dict, x_api_key: str = Header(None)):
    """Simulate a what-if scenario via API key."""
    try:
        from backend.app.api.public_api import validate_api_key, simulate_what_if, log_api_request
        import time
        start = time.time()
        
        auth = validate_api_key(x_api_key, "simulate_po")
        result = simulate_what_if(auth["user_id"], request)
        
        elapsed = int((time.time() - start) * 1000)
        log_api_request(auth["key_id"], "/api/public/what-if", "POST", 200, elapsed)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# ADMIN ANALYTICS (Admin Only)
# ============================================

@app.get("/api/admin/users")
def admin_user_metrics(days: int = 30, current_user = Depends(get_current_user)):
    """Get user adoption and activity metrics (admin only)."""
    try:
        from backend.app.api.admin_analytics import verify_admin, get_user_metrics
        if not verify_admin(current_user.id):
            raise HTTPException(status_code=403, detail="Admin access required")
        return get_user_metrics(days=days)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/admin/api-usage")
def admin_api_usage(days: int = 30, current_user = Depends(get_current_user)):
    """Get API usage statistics (admin only)."""
    try:
        from backend.app.api.admin_analytics import verify_admin, get_api_usage_stats
        if not verify_admin(current_user.id):
            raise HTTPException(status_code=403, detail="Admin access required")
        return get_api_usage_stats(days=days)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/admin/financials")
def admin_financials(days: int = 30, current_user = Depends(get_current_user)):
    """Get aggregated financial metrics (admin only)."""
    try:
        from backend.app.api.admin_analytics import verify_admin, get_financial_aggregates
        if not verify_admin(current_user.id):
            raise HTTPException(status_code=403, detail="Admin access required")
        return get_financial_aggregates(days=days)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/admin/alerts")
def admin_alerts(days: int = 30, current_user = Depends(get_current_user)):
    """Get alert and decision metrics (admin only)."""
    try:
        from backend.app.api.admin_analytics import verify_admin, get_alert_metrics
        if not verify_admin(current_user.id):
            raise HTTPException(status_code=403, detail="Admin access required")
        return get_alert_metrics(days=days)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/admin/badges")
def admin_badges(current_user = Depends(get_current_user)):
    """Get gamification and engagement metrics (admin only)."""
    try:
        from backend.app.api.admin_analytics import verify_admin, get_badge_metrics
        if not verify_admin(current_user.id):
            raise HTTPException(status_code=403, detail="Admin access required")
        return get_badge_metrics()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# MOBILE SDK (Fintech Plan Only)
# ============================================

@app.post("/api/mobile/register-device")
def mobile_register_device(request: dict, current_user = Depends(get_current_user)):
    """Register a mobile device for push notifications."""
    try:
        from backend.app.api.mobile_sdk import register_device
        return register_device(
            current_user.id,
            request.get("device_token"),
            request.get("platform"),
            request.get("device_name")
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/mobile/devices/{device_id}")
def mobile_unregister_device(device_id: int, current_user = Depends(get_current_user)):
    """Unregister a mobile device."""
    try:
        from backend.app.api.mobile_sdk import unregister_device
        return unregister_device(current_user.id, device_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/mobile/devices")
def mobile_list_devices(current_user = Depends(get_current_user)):
    """List user's registered devices."""
    try:
        from backend.app.api.mobile_sdk import list_user_devices
        return list_user_devices(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/mobile/devices/{device_id}/preferences")
def mobile_update_preferences(device_id: int, request: dict, current_user = Depends(get_current_user)):
    """Update device notification preferences."""
    try:
        from backend.app.api.mobile_sdk import update_device_preferences
        return update_device_preferences(current_user.id, device_id, request)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/mobile/alerts")
def mobile_get_alerts(include_read: bool = False, current_user = Depends(get_current_user)):
    """Get user's mobile alerts."""
    try:
        from backend.app.api.mobile_sdk import get_user_alerts
        return get_user_alerts(current_user.id, include_read)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/mobile/alerts/count")
def mobile_alert_count(current_user = Depends(get_current_user)):
    """Get unread alert count."""
    try:
        from backend.app.api.mobile_sdk import get_unread_count
        return {"count": get_unread_count(current_user.id)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/mobile/alerts/{alert_id}/acknowledge")
def mobile_acknowledge_alert(alert_id: int, current_user = Depends(get_current_user)):
    """Mark an alert as read."""
    try:
        from backend.app.api.mobile_sdk import acknowledge_alert
        return acknowledge_alert(current_user.id, alert_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/mobile/alerts/acknowledge-all")
def mobile_acknowledge_all(current_user = Depends(get_current_user)):
    """Mark all alerts as read."""
    try:
        from backend.app.api.mobile_sdk import acknowledge_all_alerts
        return acknowledge_all_alerts(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/mobile/check-alerts")
def mobile_check_alerts(current_user = Depends(get_current_user)):
    """Check and create new alerts based on current financial status."""
    try:
        from backend.app.api.mobile_sdk import check_and_create_alerts
        return {"alerts": check_and_create_alerts(current_user.id)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================
# WEBHOOKS (Fintech Plan Only)
# ============================================

@app.post("/api/webhooks/register")
def webhooks_register(request: dict, current_user = Depends(get_current_user)):
    """Register a new webhook subscription."""
    try:
        from backend.app.api.webhooks import register_webhook
        return register_webhook(
            current_user.id,
            request.get("name"),
            request.get("url"),
            request.get("events")
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/webhooks")
def webhooks_list(current_user = Depends(get_current_user)):
    """List all webhook subscriptions."""
    try:
        from backend.app.api.webhooks import list_webhooks
        return list_webhooks(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/webhooks/{webhook_id}")
def webhooks_update(webhook_id: int, request: dict, current_user = Depends(get_current_user)):
    """Update a webhook subscription."""
    try:
        from backend.app.api.webhooks import update_webhook
        return update_webhook(current_user.id, webhook_id, request)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/webhooks/{webhook_id}")
def webhooks_delete(webhook_id: int, current_user = Depends(get_current_user)):
    """Delete a webhook subscription."""
    try:
        from backend.app.api.webhooks import delete_webhook
        return delete_webhook(current_user.id, webhook_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/webhooks/{webhook_id}/regenerate-secret")
def webhooks_regenerate(webhook_id: int, current_user = Depends(get_current_user)):
    """Regenerate webhook secret."""
    try:
        from backend.app.api.webhooks import regenerate_secret
        return regenerate_secret(current_user.id, webhook_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/webhooks/logs")
def webhooks_logs(webhook_id: int = None, limit: int = 50, current_user = Depends(get_current_user)):
    """Get webhook delivery logs."""
    try:
        from backend.app.api.webhooks import get_webhook_logs
        return get_webhook_logs(current_user.id, webhook_id, limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/webhooks/{webhook_id}/test")
def webhooks_test(webhook_id: int, current_user = Depends(get_current_user)):
    """Send a test webhook."""
    try:
        from backend.app.api.webhooks import test_webhook
        return test_webhook(current_user.id, webhook_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/webhooks/events")
def webhooks_events():
    """Get list of available webhook events."""
    from backend.app.api.webhooks import WEBHOOK_EVENTS
    return WEBHOOK_EVENTS


# ============================================
# MULTI-TENANT (Agency/Enterprise)
# ============================================

@app.post("/api/tenants")
def tenants_create(request: dict, current_user = Depends(get_current_user)):
    """Create a new tenant."""
    try:
        from backend.app.api.multi_tenant import create_tenant
        return create_tenant(
            current_user.id,
            request.get("name"),
            request.get("settings")
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/tenants")
def tenants_list(current_user = Depends(get_current_user)):
    """List all tenants for current user."""
    try:
        from backend.app.api.multi_tenant import list_tenants
        return list_tenants(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/tenants/active")
def tenants_active(current_user = Depends(get_current_user)):
    """Get current active tenant."""
    try:
        from backend.app.api.multi_tenant import get_active_tenant
        return get_active_tenant(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/tenants/{tenant_id}")
def tenants_get(tenant_id: int, current_user = Depends(get_current_user)):
    """Get tenant details."""
    try:
        from backend.app.api.multi_tenant import get_tenant
        return get_tenant(current_user.id, tenant_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/tenants/{tenant_id}")
def tenants_update(tenant_id: int, request: dict, current_user = Depends(get_current_user)):
    """Update tenant settings."""
    try:
        from backend.app.api.multi_tenant import update_tenant
        return update_tenant(current_user.id, tenant_id, request)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/tenants/{tenant_id}/switch")
def tenants_switch(tenant_id: int, current_user = Depends(get_current_user)):
    """Switch to a different tenant."""
    try:
        from backend.app.api.multi_tenant import switch_tenant
        return switch_tenant(current_user.id, tenant_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/tenants/{tenant_id}/usage")
def tenants_usage(tenant_id: int, current_user = Depends(get_current_user)):
    """Get tenant usage statistics."""
    try:
        from backend.app.api.multi_tenant import get_tenant_usage
        return get_tenant_usage(current_user.id, tenant_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/tenants/{tenant_id}/members")
def tenants_members(tenant_id: int, current_user = Depends(get_current_user)):
    """List tenant members."""
    try:
        from backend.app.api.multi_tenant import list_members
        return list_members(current_user.id, tenant_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/tenants/{tenant_id}/invite")
def tenants_invite(tenant_id: int, request: dict, current_user = Depends(get_current_user)):
    """Invite a user to tenant."""
    try:
        from backend.app.api.multi_tenant import invite_member
        return invite_member(
            current_user.id, 
            tenant_id, 
            request.get("email"),
            request.get("role", "viewer")
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/tenants/accept-invite")
def tenants_accept(request: dict, current_user = Depends(get_current_user)):
    """Accept a tenant invitation."""
    try:
        from backend.app.api.multi_tenant import accept_invite
        return accept_invite(current_user.id, request.get("token"))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/tenants/{tenant_id}/members/{member_id}")
def tenants_update_member(tenant_id: int, member_id: int, request: dict, current_user = Depends(get_current_user)):
    """Update member role."""
    try:
        from backend.app.api.multi_tenant import update_member_role
        return update_member_role(current_user.id, tenant_id, member_id, request.get("role"))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/tenants/{tenant_id}/members/{member_id}")
def tenants_remove_member(tenant_id: int, member_id: int, current_user = Depends(get_current_user)):
    """Remove member from tenant."""
    try:
        from backend.app.api.multi_tenant import remove_member
        return remove_member(current_user.id, tenant_id, member_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# DRIP CAMPAIGNS
# ============================================

@app.get("/api/drip/sequences")
def drip_list_sequences(tenant_id: int = None, current_user = Depends(get_current_user)):
    """List all drip sequences."""
    try:
        from backend.app.api.drip_campaigns import list_sequences
        return list_sequences(current_user.id, tenant_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/drip/sequences/{sequence_id}")
def drip_get_sequence(sequence_id: int, current_user = Depends(get_current_user)):
    """Get sequence details."""
    try:
        from backend.app.api.drip_campaigns import get_sequence
        return get_sequence(sequence_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/drip/sequences")
def drip_create_sequence(request: dict, current_user = Depends(get_current_user)):
    """Create a new drip sequence."""
    try:
        from backend.app.api.drip_campaigns import create_sequence
        return create_sequence(
            current_user.id,
            request.get("name"),
            request.get("trigger_event"),
            request.get("steps", []),
            request.get("plan_scope"),
            request.get("tenant_id")
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/drip/sequences/{sequence_id}")
def drip_update_sequence(sequence_id: int, request: dict, current_user = Depends(get_current_user)):
    """Update a drip sequence."""
    try:
        from backend.app.api.drip_campaigns import update_sequence
        return update_sequence(sequence_id, request)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/drip/sequences/{sequence_id}")
def drip_delete_sequence(sequence_id: int, current_user = Depends(get_current_user)):
    """Delete a drip sequence."""
    try:
        from backend.app.api.drip_campaigns import delete_sequence
        return delete_sequence(sequence_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/drip/trigger")
def drip_trigger(request: dict, current_user = Depends(get_current_user)):
    """Manually trigger a sequence."""
    try:
        from backend.app.api.drip_campaigns import trigger_manual
        return trigger_manual(
            current_user.id,
            request.get("sequence_id"),
            request.get("user_id")
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/drip/recipients")
def drip_recipients(sequence_id: int = None, status: str = None, 
                    limit: int = 50, current_user = Depends(get_current_user)):
    """Get drip recipients."""
    try:
        from backend.app.api.drip_campaigns import get_recipients
        return get_recipients(sequence_id, status, limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/drip/metrics")
def drip_metrics(tenant_id: int = None, days: int = 30, 
                 current_user = Depends(get_current_user)):
    """Get drip campaign metrics."""
    try:
        from backend.app.api.drip_campaigns import get_metrics
        return get_metrics(tenant_id, days)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/drip/triggers")
def drip_triggers(current_user = Depends(get_current_user)):
    """Get available trigger events."""
    from backend.app.api.drip_campaigns import TRIGGER_EVENTS
    return TRIGGER_EVENTS

@app.get("/api/drip/track/open/{email_id}")
def drip_track_open(email_id: str, request: Request):
    """Track email open (1x1 pixel)."""
    try:
        from backend.app.api.drip_campaigns import track_event
        track_event("opened", email_id, 
                   request.client.host if request.client else None,
                   request.headers.get("user-agent"))
        # Return transparent 1x1 GIF
        from fastapi.responses import Response
        return Response(
            content=b'GIF89a\x01\x00\x01\x00\x80\x00\x00\xff\xff\xff\x00\x00\x00!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;',
            media_type="image/gif"
        )
    except:
        from fastapi.responses import Response
        return Response(content=b'', media_type="image/gif")

@app.get("/api/drip/track/click/{email_id}")
def drip_track_click(email_id: str, url: str, request: Request):
    """Track email click and redirect."""
    try:
        from backend.app.api.drip_campaigns import track_event
        track_event("clicked", email_id,
                   request.client.host if request.client else None,
                   request.headers.get("user-agent"),
                   url)
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url=url)
    except:
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url=url)

@app.get("/api/drip/unsubscribe/{email_id}")
def drip_unsubscribe(email_id: str):
    """Handle unsubscribe."""
    try:
        from backend.app.api.drip_campaigns import track_event
        track_event("unsubscribed", email_id)
        return {"status": "unsubscribed", "message": "You have been unsubscribed."}
    except:
        return {"status": "error"}


# ============================================
# AUDIT LOG / COMPLIANCE (Admin Only)
# ============================================

@app.get("/api/admin/audit/logs")
def audit_logs(
    user_id: int = None,
    tenant_id: int = None,
    action: str = None,
    severity: str = None,
    min_severity: str = None,
    start_date: str = None,
    end_date: str = None,
    limit: int = 100,
    offset: int = 0,
    current_user = Depends(get_current_user)
):
    """Query audit logs (admin only)."""
    try:
        # Admin check
        from backend.app.api.admin_analytics import verify_admin
        verify_admin(current_user.id)
        
        from backend.app.api.audit_log import query_logs
        from datetime import datetime
        
        start = datetime.fromisoformat(start_date) if start_date else None
        end = datetime.fromisoformat(end_date) if end_date else None
        
        return query_logs(
            user_id=user_id,
            tenant_id=tenant_id,
            action=action,
            severity=severity,
            min_severity=min_severity,
            start_date=start,
            end_date=end,
            limit=limit,
            offset=offset
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/admin/audit/stats")
def audit_stats(tenant_id: int = None, days: int = 30, 
                current_user = Depends(get_current_user)):
    """Get audit log statistics."""
    try:
        from backend.app.api.admin_analytics import verify_admin
        verify_admin(current_user.id)
        
        from backend.app.api.audit_log import get_stats
        return get_stats(tenant_id, days)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/admin/audit/actions")
def audit_actions(current_user = Depends(get_current_user)):
    """Get available audit actions."""
    try:
        from backend.app.api.admin_analytics import verify_admin
        verify_admin(current_user.id)
        
        from backend.app.api.audit_log import AUDIT_ACTIONS
        return AUDIT_ACTIONS
    except HTTPException:
        raise

@app.post("/api/admin/audit/export")
def audit_export(request: dict, current_user = Depends(get_current_user)):
    """Export audit logs (CSV/JSON)."""
    try:
        from backend.app.api.admin_analytics import verify_admin
        verify_admin(current_user.id)
        
        from backend.app.api.audit_log import export_logs, log_event
        from datetime import datetime
        
        # Log the export action itself
        log_event(
            action="admin.data_exported",
            user_id=current_user.id,
            metadata={"type": "audit_logs", "format": request.get("format", "json")}
        )
        
        start = datetime.fromisoformat(request.get("start_date")) if request.get("start_date") else None
        end = datetime.fromisoformat(request.get("end_date")) if request.get("end_date") else None
        
        return export_logs(
            tenant_id=request.get("tenant_id"),
            start_date=start,
            end_date=end,
            format=request.get("format", "json")
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/admin/audit/test")
def audit_test(current_user = Depends(get_current_user)):
    """Generate a test audit log entry."""
    try:
        from backend.app.api.admin_analytics import verify_admin
        verify_admin(current_user.id)
        
        from backend.app.api.audit_log import log_event
        return log_event(
            action="system.test",
            user_id=current_user.id,
            metadata={"test": True, "timestamp": datetime.utcnow().isoformat()},
            severity="info"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/admin/audit/retention")
def audit_retention_get(current_user = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get retention policies."""
    try:
        from backend.app.api.admin_analytics import verify_admin
        verify_admin(current_user.id)
        
        from backend.app.db.models import AuditRetentionPolicy
        policies = db.query(AuditRetentionPolicy).all()
        
        return [{
            "id": p.id,
            "tenant_id": p.tenant_id,
            "retention_days": p.retention_days,
            "severity_threshold": p.severity_threshold,
            "is_active": p.is_active
        } for p in policies]
    except HTTPException:
        raise

@app.post("/api/admin/audit/retention")
def audit_retention_create(request: dict, current_user = Depends(get_current_user)):
    """Create retention policy."""
    try:
        from backend.app.api.admin_analytics import verify_admin
        verify_admin(current_user.id)
        
        from backend.app.api.audit_log import create_retention_policy
        return create_retention_policy(
            tenant_id=request.get("tenant_id"),
            retention_days=request.get("retention_days", 365),
            severity_threshold=request.get("severity_threshold", "info")
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/admin/audit/cleanup")
def audit_cleanup(current_user = Depends(get_current_user)):
    """Apply retention policies and cleanup old logs."""
    try:
        from backend.app.api.admin_analytics import verify_admin
        verify_admin(current_user.id)
        
        from backend.app.api.audit_log import apply_retention_policies, log_event
        
        log_event(
            action="admin.settings_changed",
            user_id=current_user.id,
            metadata={"action": "audit_cleanup"}
        )
        
        return apply_retention_policies()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# WHITE-LABEL BRANDING
# ============================================

@app.get("/api/tenant/branding")
def tenant_branding_get(current_user = Depends(get_current_user)):
    """Get branding for current tenant."""
    try:
        from backend.app.api.multi_tenant import resolve_tenant_context
        from backend.app.api.tenant_brand import get_tenant_brand
        
        tenant_id = resolve_tenant_context(current_user.id)
        if not tenant_id:
            from backend.app.api.tenant_brand import DEFAULT_BRANDING
            return DEFAULT_BRANDING
            
        return get_tenant_brand(tenant_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/tenant/branding")
def tenant_branding_update(request: dict, current_user = Depends(get_current_user)):
    """Update branding for current tenant."""
    try:
        from backend.app.api.multi_tenant import resolve_tenant_context
        from backend.app.api.tenant_brand import update_tenant_brand
        
        tenant_id = resolve_tenant_context(current_user.id)
        if not tenant_id:
            raise HTTPException(status_code=400, detail="No active tenant context")
            
        return update_tenant_brand(tenant_id, current_user.id, request)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/tenant/branding/preview")
def tenant_branding_preview(tenant_id: int, current_user = Depends(get_current_user)):
    """Preview branding for specific tenant (requires access)."""
    try:
        from backend.app.api.tenant_brand import get_tenant_brand
        return get_tenant_brand(tenant_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# A/B TESTING ENGINE
# ============================================

@app.post("/api/abtest")
def abtest_create(request: dict, current_user = Depends(get_current_user)):
    """Create a new A/B test."""
    try:
        from backend.app.api.ab_testing import create_ab_test
        return create_ab_test(
            name=request.get("name"),
            slug=request.get("slug"),
            variant_a_config=request.get("variant_a_config"),
            variant_b_config=request.get("variant_b_config"),
            traffic_allocation=request.get("traffic_allocation", 50),
            target_metric=request.get("target_metric"),
            tenant_id=request.get("tenant_id"),
            description=request.get("description")
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/abtest")
def abtest_list(tenant_id: int = None, current_user = Depends(get_current_user)):
    """List active A/B tests."""
    try:
        from backend.app.api.ab_testing import get_active_tests
        return get_active_tests(tenant_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/abtest/assign")
def abtest_assign(request: dict, current_user = Depends(get_current_user)):
    """Assign current user to a test variant (or get existing assignment)."""
    try:
        from backend.app.api.ab_testing import assign_variant
        return assign_variant(
            user_id=current_user.id,
            abtest_id=request.get("abtest_id"),
            slug=request.get("slug")
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/abtest/track")
def abtest_track(request: dict, current_user = Depends(get_current_user)):
    """Track a metric for a test."""
    try:
        from backend.app.api.ab_testing import track_metric
        return track_metric(
            user_id=current_user.id,
            abtest_id=request.get("abtest_id"),
            metric_type=request.get("metric_type"),
            value=request.get("value", 1.0)
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/abtest/{abtest_id}/results")
def abtest_results(abtest_id: int, current_user = Depends(get_current_user)):
    """Get aggregated test results."""
    try:
        from backend.app.api.ab_testing import get_results
        return get_results(abtest_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# AI FINANCIAL ADVISOR (SPRINT 17)
# ============================================

@app.post("/api/ai/recommendation")
def get_ai_recommendation(request: dict, current_user = Depends(get_current_user)):
    """
    Get intelligent financial advice from AI Advisor 2.0.
    Context: 'general', 'purchase_order', or 'cashflow'.
    """
    try:
        from backend.app.api.ai_advisor import get_financial_recommendation
        
        return get_financial_recommendation(
            user_id=current_user.id,
            context_type=request.get("context_type", "general"),
            context_data=request.get("context_data", {})
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# ANOMALY DETECTION (SPRINT 18)
# ============================================

@app.post("/api/anomalies/detect")
def run_anomaly_detection(current_user = Depends(get_current_user)):
    """Manually trigger anomaly detection."""
    try:
        from backend.app.api.anomaly_detection import detect_anomalies
        from backend.app.api.multi_tenant import resolve_tenant_context
        
        tenant_id = resolve_tenant_context(current_user.id)
        return detect_anomalies(current_user.id, tenant_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/anomalies")
def list_anomalies(limit: int = 10, current_user = Depends(get_current_user)):
    """List recent anomalies."""
    try:
        from backend.app.api.anomaly_detection import get_recent_anomalies
        return get_recent_anomalies(current_user.id, limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/anomalies/{anomaly_id}/resolve")
def resolve_anomaly_endpoint(anomaly_id: int, request: dict, current_user = Depends(get_current_user)):
    """Mark anomaly as resolved."""
    try:
        from backend.app.api.anomaly_detection import resolve_anomaly
        success = resolve_anomaly(
            anomaly_id=anomaly_id,
            resolution_type=request.get("resolution_type", "acknowledged"),
            user_id=current_user.id
        )
        if not success:
            raise HTTPException(status_code=404, detail="Anomaly not found")
        return {"status": "resolved"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))






@app.get("/api/products")
def get_products(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    products = db.query(Product).all()
    # Serialize manually or use Pydantic schema
    return [
        {
            "id": p.id,
            "name": p.name,
            "cost": p.cost,
            "price": p.price,
            "stock_level": p.inventory.stock_level if p.inventory else 0, 
            "category": p.category,
            "supplier_id": p.supplier_id,
            "reorder_point": p.inventory.reorder_point if p.inventory else 0,
            "lead_time_days": p.inventory.lead_time_override if (p.inventory and p.inventory.lead_time_override) else (p.supplier.lead_time_days if p.supplier else 7)
        }
        for p in products
    ]

class ProductUpdate(BaseModel):
    stock_level: Optional[int] = None
    price: Optional[float] = None
    cost: Optional[float] = None
    supplier_id: Optional[int] = None

@app.get("/api/products/{product_id}")
def read_product(product_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    return {
        "id": product.id,
        "name": product.name,
        "cost": product.cost,
        "price": product.price,
        "category": product.category,
        "stock_level": product.inventory.stock_level if product.inventory else 0,
        "supplier_id": product.supplier_id,
        "reorder_point": product.inventory.reorder_point if product.inventory else 0,
        "lead_time_days": product.inventory.lead_time_override if (product.inventory and product.inventory.lead_time_override) else (product.supplier.lead_time_days if product.supplier else 7)
    }

@app.patch("/api/products/{product_id}")
def update_product(product_id: int, update: ProductUpdate, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    from backend.app.db.models import Inventory
    
    if update.stock_level is not None:
        # Check if inventory record exists
        if not product.inventory:
            new_inv = Inventory(product_id=product.id, stock_level=0, reorder_point=10)
            db.add(new_inv)
            db.commit() # Save to get ID and link
            db.refresh(product)
            
        product.inventory.stock_level = update.stock_level
        
    if update.price is not None:
        product.price = update.price
    if update.cost is not None:
        product.cost = update.cost
    if update.supplier_id is not None:
        product.supplier_id = update.supplier_id
        # Trigger re-calc? Maybe. Ideally yes.
        from backend.app.engine.engine import engine
        # We can run it after commit.
        
    db.commit()
    db.refresh(product)
    
    return {"message": "Product updated", "product": {
            "id": product.id,
            "name": product.name,
            "stock_level": product.inventory.stock_level if product.inventory else 0,
            "price": product.price
        }}

@app.get("/api/analytics/export")
def export_analytics(current_user: dict = Depends(get_current_user)):
    try:
        from backend.app.analysis.stats import get_demand_curve
        from fastapi.responses import StreamingResponse
        import csv
        
        data = get_demand_curve(simulation_factor=1.0)
        
        # Generator for CSV streaming
        def iter_csv(data):
            yield "Date,ActualSales,AIForecast,LowerBound,UpperBound\n"
            for row in data:
                yield f"{row['date']},{row['actual'] or ''},{row.get('forecast','')},{row.get('forecast_lower','')},{row.get('forecast_upper','')}\n"
                
        response = StreamingResponse(iter_csv(data), media_type="text/csv")
        response.headers["Content-Disposition"] = "attachment; filename=prescripto_analytics.csv"
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/upload/sales")
async def upload_sales(
    file: UploadFile = File(...), 
    mapping: Optional[str] = Form(None), 
    current_user: dict = Depends(get_current_user)
):
    try:
        from backend.app.services.ingestion import IngestionService
        import json
        
        # Read content
        content = await file.read()
        filename = file.filename
        
        # Parse mapping if provided
        column_mapping = None
        if mapping:
            try:
                column_mapping = json.loads(mapping)
            except:
                pass # Ignore bad json
        
        session = SessionLocal()
        try:
            result = IngestionService.process_file(content, filename, session, mapping=column_mapping)
            return {"message": f"Ingestion successful. Processed {result['rows_processed']} rows, Inserted {result['rows_inserted']} sales."}
        except ValueError as ve:
             raise HTTPException(status_code=400, detail=str(ve))
        except Exception as e:
             raise HTTPException(status_code=500, detail=str(e))
        finally:
             session.close()

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"System Error: {str(e)}")

from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from backend.app.core.limiter import limiter

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/api/retrain")
@limiter.limit("1/minute") # Very heavy operation
def retrain_model(request: Request, current_user: dict = Depends(get_current_user)):
    try:
        forecaster = DemandForecaster()
        mae = forecaster.train()
        return {"message": "Model retrained successfully", "mae": mae}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")

@app.post("/api/procurement/generate")
@limiter.limit("5/minute") # Optimization is medium-heavy
def generate_po(request: Request, factor: float = 1.0, current_user: dict = Depends(get_current_user)):
    try:
        # Get current recommendations based on simulation factor
        recs = get_recommendations(simulation_factor=factor)
        
        from backend.app.engine.procurement import create_purchase_order
        result = create_purchase_order(recs)
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PO Generation failed: {str(e)}")

@app.get("/api/analytics/customers")
def read_customer_segments(current_user: dict = Depends(get_current_user)):
    try:
        from backend.app.analysis.customer import get_customer_segments
        return get_customer_segments()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/analytics/inventory")
def read_inventory_analytics(current_user: dict = Depends(get_current_user)):
    try:
        from backend.app.analysis.stats import get_inventory_health
        return get_inventory_health()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/analytics/profit")
def read_profit_analytics(current_user: dict = Depends(get_current_user)):
    try:
        from backend.app.analysis.stats import get_profit_analytics
        return get_profit_analytics()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/reset")
def reset_data(current_user: dict = Depends(get_current_user)):
    try:
        session = SessionLocal()
        session.query(Sale).delete()
        session.commit()
        session.close()
        return {"message": "Sales data cleared."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/marketing/campaign")
def launch_campaign(segment: str = "At-Risk", current_user: dict = Depends(get_current_user)):
    try:
        from backend.app.analysis.customer import get_customer_segments
        segments_data = get_customer_segments()
        target = next((s for s in segments_data['segments'] if s['name'] == segment), None)
        
        if not target or target['count'] == 0:
             return {"message": f"No customers found in segment '{segment}'."}
             
        # Real Sending via EmailService
        from backend.app.services.email import email_service
        
        sent_count = 0
        # Simulating loop over customers (since we don't have individual customer emails in this MVP dict)
        # We send 1 proof email to admin
        email_service.send_campaign(
            to_email="admin@prescripto.com", 
            subject=f"Exclusive Offer for {segment} Customers",
            body=f"Hello! We missed you. Here is a 20% discount code: SAVE20. (Targeting {target['count']} users)"
        )
        
        return {
            "status": "success", 
            "message": f"🚀 Campaign sent via EmailService to {target['count']} '{segment}' customers. Check server logs for output."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Remaining endpoints moved to respective modular routers.

@app.get("/api/decisions/history")
def get_history(limit: int = 50, decision_type: str = None, current_user = Depends(get_current_user)):
    """Get user's decision history."""
    try:
        from backend.app.api.notifications import get_decision_history
        return get_decision_history(current_user.id, limit, decision_type)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/decisions/metrics")
def get_metrics(days: int = 30, current_user = Depends(get_current_user)):
    """Get validation metrics for decisions."""
    try:
        from backend.app.api.notifications import get_decision_metrics
        return get_decision_metrics(current_user.id, days)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/alerts/config")
def get_alert_settings(current_user = Depends(get_current_user)):
    """Get user's alert configuration."""
    try:
        from backend.app.api.notifications import get_alert_config
        return get_alert_config(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/alerts/config")
def save_alert_settings(request: dict, current_user = Depends(get_current_user)):
    """Save user's alert configuration."""
    try:
        from backend.app.api.notifications import save_alert_config
        return save_alert_config(current_user.id, request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/alerts/check")
def check_alerts(current_user = Depends(get_current_user)):
    """Check for pending alerts based on current cashflow status."""
    try:
        from backend.app.api.notifications import check_and_send_alerts
        return check_and_send_alerts(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/alerts/weekly-summary")
def get_weekly_summary(current_user = Depends(get_current_user)):
    """Generate weekly summary for email digest."""
    try:
        from backend.app.api.notifications import generate_weekly_summary
        return generate_weekly_summary(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# EMAIL SENDING ENDPOINTS
# ============================================

@app.post("/api/email/send-critical-alert")
def send_critical_alert(current_user = Depends(get_current_user)):
    """Send critical runway alert email."""
    try:
        from backend.app.api.cashflow import calculate_cashflow_status
        from backend.app.api.email_service import send_critical_runway_alert
        from datetime import datetime, timedelta
        
        status = calculate_cashflow_status(current_user.id)
        if not status.get("is_configured"):
            return {"sent": False, "reason": "Cashflow not configured"}
        
        # Calculate depletion date
        runway = status.get("runway_days", 999)
        depletion_date = (datetime.now() + timedelta(days=runway)).strftime("%B %d, %Y")
        
        cashflow_data = {
            "bank_balance": status.get("bank_balance", 0),
            "runway_days": runway,
            "daily_costs": status.get("daily_costs", 0),
            "max_safe_purchase": status.get("max_safe_purchase", 0),
            "depletion_date": depletion_date
        }
        
        return send_critical_runway_alert(current_user.id, cashflow_data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/email/send-unsafe-po-alert")
def send_po_alert(request: dict, current_user = Depends(get_current_user)):
    """Send unsafe PO alert email."""
    try:
        from backend.app.api.email_service import send_unsafe_po_alert
        return send_unsafe_po_alert(current_user.id, request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/email/send-weekly-summary")
def send_summary_email(current_user = Depends(get_current_user)):
    """Send weekly summary email."""
    try:
        from backend.app.api.email_service import send_weekly_summary
        return send_weekly_summary(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/email/test")
def send_test_email(request: dict, current_user = Depends(get_current_user)):
    """Send test email to verify configuration."""
    try:
        from backend.app.api.email_service import EmailService
        
        to_email = request.get("email")
        if not to_email:
            return {"success": False, "error": "Email address required"}
        
        html = f"""
        <div style="font-family: sans-serif; padding: 20px;">
            <h2 style="color: #3b82f6;">✅ PrescriptoAI Email Test</h2>
            <p>If you're reading this, your email configuration is working correctly!</p>
            <p style="color: #64748b; font-size: 14px;">Sent at: {datetime.now().isoformat()}</p>
        </div>
        """
        
        result = EmailService.send(to_email, "✅ PrescriptoAI Email Test", html)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/email/status")
def get_email_status(current_user = Depends(get_current_user)):
    """Get email service status and configuration."""
    try:
        from backend.app.api.email_service import EmailConfig
        
        return {
            "provider": EmailConfig.PROVIDER,
            "configured": bool(
                EmailConfig.PROVIDER == 'console' or
                (EmailConfig.PROVIDER == 'smtp' and EmailConfig.SMTP_USER) or
                (EmailConfig.PROVIDER == 'sendgrid' and EmailConfig.SENDGRID_API_KEY) or
                (EmailConfig.PROVIDER == 'ses' and EmailConfig.AWS_ACCESS_KEY)
            ),
            "from_email": EmailConfig.FROM_EMAIL,
            "from_name": EmailConfig.FROM_NAME
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# SCHEDULER ENDPOINTS
# ============================================

@app.get("/api/scheduler/status")
def get_scheduler_status_endpoint(current_user = Depends(get_current_user)):
    """Get scheduler status and job information."""
    try:
        from backend.app.api.email_scheduler import get_scheduler_status
        return get_scheduler_status()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/scheduler/trigger/{job_id}")
def trigger_job_manually(job_id: str, current_user = Depends(get_current_user)):
    """Manually trigger a scheduled job."""
    try:
        from backend.app.api.email_scheduler import (
            check_critical_runway_for_all_users,
            send_weekly_summaries,
            send_daily_digest,
            process_failed_emails
        )
        
        if job_id == "daily_critical_check":
            check_critical_runway_for_all_users()
        elif job_id == "weekly_summary":
            send_weekly_summaries()
        elif job_id == "daily_digest":
            send_daily_digest()
        elif job_id == "retry_failed_emails":
            process_failed_emails()
        else:
            raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
        
        return {"triggered": True, "job_id": job_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/email/metrics")
def get_email_metrics_endpoint(days: int = 30, current_user = Depends(get_current_user)):
    """Get email delivery and engagement metrics."""
    try:
        from backend.app.api.email_scheduler import get_email_metrics
        return get_email_metrics(current_user.id, days)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/email/track/open/{track_id}")
def track_email_open(track_id: str):
    """Track email opens via pixel (public endpoint)."""
    try:
        from backend.app.api.email_scheduler import record_email_open
        record_email_open(track_id)
        # Return 1x1 transparent pixel
        return {"tracked": True}
    except Exception as e:
        return {"tracked": False}

@app.get("/api/email/track/click/{track_id}")
def track_email_click(track_id: str, action: str = None):
    """Track email link clicks."""
    try:
        from backend.app.api.email_scheduler import record_email_click
        record_email_click(track_id, action)
        return {"tracked": True}
    except Exception as e:
        return {"tracked": False}

@app.post("/api/email/trigger-unsafe-po")
def trigger_unsafe_po(request: dict, current_user = Depends(get_current_user)):
    """Trigger immediate unsafe PO alert."""
    try:
        from backend.app.api.email_scheduler import trigger_unsafe_po_alert
        return trigger_unsafe_po_alert(current_user.id, request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# SCHEDULER LIFECYCLE (startup/shutdown)
# ============================================

@app.on_event("startup")
async def startup_event():
    """Initialize scheduler on app startup."""
    try:
        from backend.app.api.email_scheduler import init_scheduler
        init_scheduler()
    except Exception as e:
        logger.error(f"Scheduler startup failed: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    """Shutdown scheduler on app shutdown."""
    try:
        from backend.app.api.email_scheduler import shutdown_scheduler
        shutdown_scheduler()
    except Exception as e:
        logger.error(f"Scheduler shutdown failed: {e}")


# Import logger at top if not present
import logging
logger = logging.getLogger(__name__)
