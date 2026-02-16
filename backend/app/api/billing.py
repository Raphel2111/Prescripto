"""
Stripe Billing Integration for PrescriptoAI
Handles: Subscriptions, Trials, Upgrades, Cancellations, Webhooks

"Stripe is your circulatory system - when it works, the product lives autonomously."
"""

import os
import stripe
import hmac
import hashlib
from datetime import datetime, timedelta
from typing import Dict, Optional
from fastapi import HTTPException, Request
from backend.app.db.database import SessionLocal
# from backend.app.db.models import User, UserPlan # Moved inside


# ============================================
# STRIPE CONFIGURATION
# ============================================

# Set your Stripe API keys (use env vars in production)
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY", "sk_test_...")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "whsec_...")
STRIPE_PUBLISHABLE_KEY = os.getenv("STRIPE_PUBLISHABLE_KEY", "pk_test_...")

stripe.api_key = STRIPE_SECRET_KEY

# Product/Price IDs (create these in Stripe Dashboard)
STRIPE_PRICES = {
    "pro": os.getenv("STRIPE_PRICE_PRO", "price_pro_monthly"),
    "fintech": os.getenv("STRIPE_PRICE_FINTECH", "price_fintech_monthly")
}

# Plan mapping
STRIPE_PLAN_MAP = {
    "price_pro_monthly": "pro",
    "price_fintech_monthly": "fintech"
}

# URLs
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
SUCCESS_URL = f"{FRONTEND_URL}/settings?billing=success"
CANCEL_URL = f"{FRONTEND_URL}/upgrade?cancelled=true"


# ============================================
# CUSTOMER MANAGEMENT
# ============================================

def get_or_create_stripe_customer(user_id: int) -> str:
    """
    Get existing Stripe customer ID or create new one.
    Returns: stripe_customer_id
    """
    from backend.app.db.models import User
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Check if already has Stripe customer ID
        if user.stripe_customer_id:
            return user.stripe_customer_id
        
        # Create new Stripe customer
        customer = stripe.Customer.create(
            email=user.email,
            name=user.full_name or user.email,
            metadata={"user_id": str(user_id)}
        )
        
        # Save to user
        user.stripe_customer_id = customer.id
        db.commit()
        
        return customer.id
        
    finally:
        db.close()


def sync_subscription_to_db(
    user_id: int,
    plan: str,
    status: str,
    subscription_id: str = None,
    current_period_end: datetime = None
):
    """
    Sync Stripe subscription state to local database.
    Called by webhooks after payment events.
    """
    from backend.app.db.models import UserPlan
    db = SessionLocal()
    try:
        user_plan = db.query(UserPlan).filter(UserPlan.user_id == user_id).first()
        
        if not user_plan:
            user_plan = UserPlan(user_id=user_id)
            db.add(user_plan)
        
        user_plan.plan = plan
        user_plan.status = status
        user_plan.stripe_subscription_id = subscription_id
        user_plan.expires_at = current_period_end
        user_plan.updated_at = datetime.utcnow()
        
        # Set price
        prices = {"free": 0, "pro": 49, "fintech": 149}
        user_plan.price_monthly = prices.get(plan, 0)
        
        db.commit()
        
        print(f"[BILLING] Synced user {user_id}: plan={plan}, status={status}")
        
    finally:
        db.close()


# ============================================
# CHECKOUT SESSION
# ============================================

def create_checkout_session(user_id: int, plan: str) -> Dict:
    """
    Create Stripe Checkout session for subscription.
    Returns: { session_id, checkout_url }
    """
    if plan not in STRIPE_PRICES:
        raise HTTPException(status_code=400, detail=f"Invalid plan: {plan}")
    
    customer_id = get_or_create_stripe_customer(user_id)
    price_id = STRIPE_PRICES[plan]
    
    try:
        session = stripe.checkout.Session.create(
            customer=customer_id,
            mode="subscription",
            payment_method_types=["card"],
            line_items=[{
                "price": price_id,
                "quantity": 1
            }],
            success_url=SUCCESS_URL,
            cancel_url=CANCEL_URL,
            metadata={
                "user_id": str(user_id),
                "plan": plan
            },
            subscription_data={
                "metadata": {
                    "user_id": str(user_id),
                    "plan": plan
                }
            },
            allow_promotion_codes=True
        )
        
        return {
            "session_id": session.id,
            "checkout_url": session.url
        }
        
    except stripe.error.StripeError as e:
        print(f"[BILLING ERROR] Checkout failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# CUSTOMER PORTAL
# ============================================

def create_portal_session(user_id: int) -> Dict:
    """
    Create Stripe Customer Portal session.
    Allows users to manage subscription, payment methods, invoices.
    """
    customer_id = get_or_create_stripe_customer(user_id)
    
    try:
        session = stripe.billing_portal.Session.create(
            customer=customer_id,
            return_url=f"{FRONTEND_URL}/settings"
        )
        
        return {
            "portal_url": session.url
        }
        
    except stripe.error.StripeError as e:
        print(f"[BILLING ERROR] Portal failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# BILLING STATUS
# ============================================

def get_billing_status(user_id: int) -> Dict:
    """
    Get current billing status for user.
    Returns plan, status, next billing date, etc.
    """
    from backend.app.db.models import User, UserPlan
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        user_plan = db.query(UserPlan).filter(UserPlan.user_id == user_id).first()
        
        if not user_plan:
            return {
                "plan": "free",
                "status": "active",
                "price": 0,
                "has_subscription": False
            }
        
        result = {
            "plan": user_plan.plan,
            "status": user_plan.status,
            "price": user_plan.price_monthly,
            "has_subscription": user_plan.stripe_subscription_id is not None,
            "started_at": user_plan.started_at.isoformat() if user_plan.started_at else None,
            "expires_at": user_plan.expires_at.isoformat() if user_plan.expires_at else None,
            "is_trial": user_plan.status == "trial",
            "trial_ends_at": user_plan.trial_ends_at.isoformat() if user_plan.trial_ends_at else None
        }
        
        # Get more details from Stripe if subscription exists
        if user_plan.stripe_subscription_id:
            try:
                sub = stripe.Subscription.retrieve(user_plan.stripe_subscription_id)
                result["next_billing"] = datetime.fromtimestamp(sub.current_period_end).isoformat()
                result["cancel_at_period_end"] = sub.cancel_at_period_end
            except:
                pass
        
        return result
        
    finally:
        db.close()


# ============================================
# WEBHOOK HANDLERS
# ============================================

def verify_webhook_signature(payload: bytes, signature: str) -> bool:
    """Verify Stripe webhook signature for security."""
    try:
        stripe.Webhook.construct_event(
            payload, signature, STRIPE_WEBHOOK_SECRET
        )
        return True
    except Exception as e:
        print(f"[WEBHOOK ERROR] Signature verification failed: {e}")
        return False


def handle_webhook_event(event: dict) -> Dict:
    """
    Process Stripe webhook events.
    
    Events handled:
    - checkout.session.completed: New subscription
    - customer.subscription.updated: Plan change
    - customer.subscription.deleted: Cancellation
    - invoice.payment_succeeded: Payment OK
    - invoice.payment_failed: Payment failed
    """
    event_type = event.get("type")
    data = event.get("data", {}).get("object", {})
    
    print(f"[WEBHOOK] Processing: {event_type}")
    
    # Extract user_id from metadata
    user_id = None
    metadata = data.get("metadata", {})
    if "user_id" in metadata:
        user_id = int(metadata["user_id"])
    elif data.get("customer"):
        # Try to find user by Stripe customer ID
        from backend.app.db.models import User
        db = SessionLocal()
        try:
            user = db.query(User).filter(
                User.stripe_customer_id == data["customer"]
            ).first()
            if user:
                user_id = user.id
        finally:
            db.close()
    
    if not user_id:
        return {"processed": False, "reason": "No user_id found"}
    
    # Handle each event type
    if event_type == "checkout.session.completed":
        # New subscription created
        plan = metadata.get("plan", "pro")
        subscription_id = data.get("subscription")
        
        # Get subscription details
        if subscription_id:
            sub = stripe.Subscription.retrieve(subscription_id)
            period_end = datetime.fromtimestamp(sub.current_period_end)
            
            sync_subscription_to_db(
                user_id=user_id,
                plan=plan,
                status="active",
                subscription_id=subscription_id,
                current_period_end=period_end
            )
        
        return {"processed": True, "action": "subscription_created"}
    
    elif event_type == "customer.subscription.updated":
        # Subscription changed (upgrade/downgrade/renewal)
        subscription_id = data.get("id")
        status = data.get("status")
        cancel_at_period_end = data.get("cancel_at_period_end")
        
        # Determine plan from price
        items = data.get("items", {}).get("data", [])
        plan = "pro"  # default
        if items:
            price_id = items[0].get("price", {}).get("id")
            plan = STRIPE_PLAN_MAP.get(price_id, "pro")
        
        # Map Stripe status to our status
        if cancel_at_period_end:
            db_status = "cancelled"
        elif status == "active":
            db_status = "active"
        elif status == "past_due":
            db_status = "past_due"
        elif status == "canceled":
            db_status = "cancelled"
        else:
            db_status = status
        
        period_end = datetime.fromtimestamp(data.get("current_period_end", 0))
        
        sync_subscription_to_db(
            user_id=user_id,
            plan=plan,
            status=db_status,
            subscription_id=subscription_id,
            current_period_end=period_end
        )
        
        return {"processed": True, "action": "subscription_updated"}
    
    elif event_type == "customer.subscription.deleted":
        # Subscription cancelled and period ended
        sync_subscription_to_db(
            user_id=user_id,
            plan="free",
            status="expired",
            subscription_id=None,
            current_period_end=None
        )
        
        return {"processed": True, "action": "subscription_cancelled"}
    
    elif event_type == "invoice.payment_succeeded":
        # Payment successful - subscription continues
        subscription_id = data.get("subscription")
        if subscription_id:
            sub = stripe.Subscription.retrieve(subscription_id)
            items = sub.get("items", {}).get("data", [])
            plan = "pro"
            if items:
                price_id = items[0].get("price", {}).get("id")
                plan = STRIPE_PLAN_MAP.get(price_id, "pro")
            
            period_end = datetime.fromtimestamp(sub.current_period_end)
            
            sync_subscription_to_db(
                user_id=user_id,
                plan=plan,
                status="active",
                subscription_id=subscription_id,
                current_period_end=period_end
            )
        
        return {"processed": True, "action": "payment_succeeded"}
    
    elif event_type == "invoice.payment_failed":
        # Payment failed - mark as past_due
        from backend.app.db.models import UserPlan
        db = SessionLocal()
        try:
            user_plan = db.query(UserPlan).filter(UserPlan.user_id == user_id).first()
            if user_plan:
                user_plan.status = "past_due"
                db.commit()
        finally:
            db.close()
        
        return {"processed": True, "action": "payment_failed"}
    
    return {"processed": False, "reason": f"Unhandled event: {event_type}"}


# ============================================
# CANCELLATION
# ============================================

def cancel_subscription(user_id: int) -> Dict:
    """
    Cancel user's subscription at period end.
    User keeps access until billing period ends.
    """
    from backend.app.db.models import UserPlan
    db = SessionLocal()
    try:
        user_plan = db.query(UserPlan).filter(UserPlan.user_id == user_id).first()
        
        if not user_plan or not user_plan.stripe_subscription_id:
            raise HTTPException(status_code=400, detail="No active subscription")
        
        # Cancel at period end (not immediately)
        sub = stripe.Subscription.modify(
            user_plan.stripe_subscription_id,
            cancel_at_period_end=True
        )
        
        user_plan.status = "cancelled"
        user_plan.cancelled_at = datetime.utcnow()
        db.commit()
        
        return {
            "success": True,
            "message": "Subscription will cancel at period end",
            "access_until": datetime.fromtimestamp(sub.current_period_end).isoformat()
        }
        
    except stripe.error.StripeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


def reactivate_subscription(user_id: int) -> Dict:
    """
    Reactivate a cancelled subscription before period ends.
    """
    from backend.app.db.models import UserPlan
    db = SessionLocal()
    try:
        user_plan = db.query(UserPlan).filter(UserPlan.user_id == user_id).first()
        
        if not user_plan or not user_plan.stripe_subscription_id:
            raise HTTPException(status_code=400, detail="No subscription found")
        
        # Remove cancel_at_period_end
        sub = stripe.Subscription.modify(
            user_plan.stripe_subscription_id,
            cancel_at_period_end=False
        )
        
        user_plan.status = "active"
        user_plan.cancelled_at = None
        db.commit()
        
        return {
            "success": True,
            "message": "Subscription reactivated"
        }
        
    except stripe.error.StripeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()
