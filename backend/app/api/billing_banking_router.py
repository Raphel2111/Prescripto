from fastapi import APIRouter, Depends, HTTPException, Request
from backend.app.auth.router import get_current_user

router = APIRouter()

# ============================================
# BILLING ENDPOINTS (Stripe)
# ============================================

@router.post("/create-checkout")
def create_billing_checkout(request: dict, current_user = Depends(get_current_user)):
    """Create Stripe Checkout session for subscription."""
    try:
        from backend.app.api.billing import create_checkout_session
        return create_checkout_session(current_user.id, request.get("plan", "pro"))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/portal")
def create_billing_portal(current_user = Depends(get_current_user)):
    """Create Stripe Customer Portal session."""
    try:
        from backend.app.api.billing import create_portal_session
        return create_portal_session(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status")
def get_billing_status_endpoint(current_user = Depends(get_current_user)):
    """Get current billing status."""
    try:
        from backend.app.api.billing import get_billing_status
        return get_billing_status(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/cancel")
def cancel_billing_subscription(current_user = Depends(get_current_user)):
    """Cancel subscription at period end."""
    try:
        from backend.app.api.billing import cancel_subscription
        return cancel_subscription(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/reactivate")
def reactivate_billing_subscription(current_user = Depends(get_current_user)):
    """Reactivate cancelled subscription."""
    try:
        from backend.app.api.billing import reactivate_subscription
        return reactivate_subscription(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/webhook")
async def stripe_webhook(request: Request):
    """Handle Stripe webhooks."""
    try:
        from backend.app.api.billing import handle_webhook_event, STRIPE_WEBHOOK_SECRET
        import stripe
        payload = await request.body()
        signature = request.headers.get("stripe-signature")
        event = stripe.Webhook.construct_event(payload, signature, STRIPE_WEBHOOK_SECRET)
        return handle_webhook_event(event)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================
# BANKING ENDPOINTS (Fintech Plan)
# ============================================

@router.get("/accounts")
def get_bank_accounts(current_user = Depends(get_current_user)):
    try:
        from backend.app.api.banking import get_user_accounts
        return get_user_accounts(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/balance")
def get_total_bank_balance(current_user = Depends(get_current_user)):
    try:
        from backend.app.api.banking import get_total_balance
        return get_total_balance(current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
