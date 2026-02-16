
"""
Subscription Management for PrescriptoAI SaaS
Plans: Free, Pro (€49/mo), Fintech (€149/mo)

Feature gating and plan enforcement.
"""

from datetime import datetime, timedelta
from functools import wraps
from typing import Dict, Optional, List
from fastapi import HTTPException
from sqlalchemy import func
from backend.app.db.database import SessionLocal
# from backend.app.db.models import UserPlan, OnboardingProgress, User # Moved inside


# ============================================
# PLAN DEFINITIONS
# ============================================

PLAN_LIMITS = {
    "free": {
        "name": "Free",
        "price": 0,
        "sku_limit": 50,
        "forecast_days": 7,
        "features": {
            "risk_score": True,
            "health_history": False,
            "decision_value": False,
            "email_alerts": False,
            "banking_sync": False,
            "api_access": False,
            "priority_processing": False
        },
        "description": "Get started with basic inventory insights"
    },
    "pro": {
        "name": "Pro",
        "price": 49,
        "sku_limit": 500,
        "forecast_days": 30,
        "features": {
            "risk_score": True,
            "health_history": True,
            "decision_value": True,
            "email_alerts": True,
            "banking_sync": False,
            "api_access": False,
            "priority_processing": False
        },
        "description": "Protect your cash with full financial intelligence"
    },
    "fintech": {
        "name": "Fintech",
        "price": 149,
        "sku_limit": -1,  # Unlimited
        "forecast_days": -1,  # Unlimited
        "features": {
            "risk_score": True,
            "health_history": True,
            "decision_value": True,
            "email_alerts": True,
            "banking_sync": True,
            "api_access": True,
            "priority_processing": True
        },
        "description": "Full financial control with bank integration"
    }
}

# Feature to plan mapping for upgrade messages
FEATURE_REQUIREMENTS = {
    "health_history": {
        "min_plan": "pro",
        "title": "Health History",
        "benefit": "Track your financial health over time",
        "value": "See trends and predict problems before they happen"
    },
    "decision_value": {
        "min_plan": "pro",
        "title": "Decision Value Tracking",
        "benefit": "See exactly how much money you're saving",
        "value": "Quantify the ROI of every smart decision"
    },
    "email_alerts": {
        "min_plan": "pro",
        "title": "Email Alerts",
        "benefit": "Get notified before cash problems hit",
        "value": "Never miss a critical financial warning"
    },
    "banking_sync": {
        "min_plan": "fintech",
        "title": "Banking Sync",
        "benefit": "Connect your bank for real-time cash visibility",
        "value": "Live data instead of manual updates"
    },
    "api_access": {
        "min_plan": "fintech",
        "title": "API Access",
        "benefit": "Integrate with your existing tools",
        "value": "Automate workflows and connect systems"
    }
}


# ============================================
# PLAN HELPERS
# ============================================

def get_user_plan(user_id: int) -> Dict:
    """Get user's current plan and limits."""
    from backend.app.db.models import UserPlan
    db = SessionLocal()
    try:
        plan_record = db.query(UserPlan).filter(UserPlan.user_id == user_id).first()
        
        if not plan_record:
            # Create default free plan
            plan_record = UserPlan(user_id=user_id, plan="free", status="active")
            db.add(plan_record)
            db.commit()
            db.refresh(plan_record)
        
        plan_name = plan_record.plan
        plan_config = PLAN_LIMITS.get(plan_name, PLAN_LIMITS["free"])
        
        return {
            "plan": plan_name,
            "status": plan_record.status,
            "limits": plan_config,
            "started_at": plan_record.started_at.isoformat() if plan_record.started_at else None,
            "expires_at": plan_record.expires_at.isoformat() if plan_record.expires_at else None,
            "trial_ends_at": plan_record.trial_ends_at.isoformat() if plan_record.trial_ends_at else None,
            "sku_usage": plan_record.sku_count,
            "is_trial": plan_record.status == "trial"
        }
        
    finally:
        db.close()


def can_access_feature(user_id: int, feature: str) -> Dict:
    """
    Check if user can access a specific feature.
    
    Returns:
        {
            "allowed": True/False,
            "reason": "...",
            "upgrade_to": "pro" (if blocked)
        }
    """
    plan_data = get_user_plan(user_id)
    plan_name = plan_data["plan"]
    plan_config = plan_data["limits"]
    
    # Check if feature exists in plan
    if feature not in plan_config["features"]:
        return {"allowed": False, "reason": "Unknown feature"}
    
    if plan_config["features"][feature]:
        return {"allowed": True, "reason": "Feature available"}
    
    # Feature is blocked - get upgrade info
    req = FEATURE_REQUIREMENTS.get(feature, {})
    return {
        "allowed": False,
        "reason": "Plan upgrade required",
        "upgrade_to": req.get("min_plan", "pro"),
        "feature_info": req
    }


def check_sku_limit(user_id: int, new_sku_count: int = 0) -> Dict:
    """Check if user is within SKU limits."""
    plan_data = get_user_plan(user_id)
    limit = plan_data["limits"]["sku_limit"]
    
    if limit == -1:  # Unlimited
        return {"allowed": True, "limit": "unlimited", "current": plan_data["sku_usage"]}
    
    current = plan_data["sku_usage"] + new_sku_count
    allowed = current <= limit
    
    return {
        "allowed": allowed,
        "limit": limit,
        "current": current,
        "remaining": max(0, limit - current),
        "upgrade_for_more": not allowed
    }


def update_sku_count(user_id: int, count: int):
    """Update user's SKU count for limit tracking."""
    from backend.app.db.models import UserPlan
    db = SessionLocal()
    try:
        plan = db.query(UserPlan).filter(UserPlan.user_id == user_id).first()
        if plan:
            plan.sku_count = count
            db.commit()
    finally:
        db.close()


# ============================================
# PLAN DECORATOR FOR ROUTES
# ============================================

def require_plan(min_plan: str, feature: str = None):
    """
    Decorator to require minimum plan level for an endpoint.
    
    Usage:
        @require_plan("pro", feature="email_alerts")
        def my_route(current_user):
            ...
    
    Returns 403 with upgrade info if blocked.
    """
    plan_hierarchy = {"free": 0, "pro": 1, "fintech": 2}
    
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Get current_user from kwargs (FastAPI dependency injection)
            current_user = kwargs.get("current_user")
            if not current_user:
                raise HTTPException(status_code=401, detail="Not authenticated")
            
            plan_data = get_user_plan(current_user.id)
            user_plan_level = plan_hierarchy.get(plan_data["plan"], 0)
            required_level = plan_hierarchy.get(min_plan, 1)
            
            if user_plan_level < required_level:
                # Blocked - return upgrade info
                feature_info = FEATURE_REQUIREMENTS.get(feature, {})
                raise HTTPException(
                    status_code=403,
                    detail={
                        "error": "Plan upgrade required",
                        "current_plan": plan_data["plan"],
                        "required_plan": min_plan,
                        "feature": feature,
                        "feature_title": feature_info.get("title", "This feature"),
                        "feature_benefit": feature_info.get("benefit", ""),
                        "upgrade_cta": f"Upgrade to {PLAN_LIMITS[min_plan]['name']} for €{PLAN_LIMITS[min_plan]['price']}/mo",
                        "upgrade_url": "/upgrade"
                    }
                )
            
            return func(*args, **kwargs)
        return wrapper
    return decorator


# ============================================
# SUBSCRIPTION MANAGEMENT
# ============================================

def upgrade_plan(user_id: int, new_plan: str, stripe_subscription_id: str = None) -> Dict:
    """Upgrade user to a new plan."""
    from backend.app.db.models import UserPlan
    if new_plan not in PLAN_LIMITS:
        return {"success": False, "error": "Invalid plan"}
    
    db = SessionLocal()
    try:
        plan = db.query(UserPlan).filter(UserPlan.user_id == user_id).first()
        
        if not plan:
            plan = UserPlan(user_id=user_id)
            db.add(plan)
        
        old_plan = plan.plan
        plan.plan = new_plan
        plan.status = "active"
        plan.started_at = datetime.utcnow()
        plan.price_monthly = PLAN_LIMITS[new_plan]["price"]
        plan.stripe_subscription_id = stripe_subscription_id
        plan.expires_at = None
        plan.cancelled_at = None
        
        db.commit()
        
        return {
            "success": True,
            "old_plan": old_plan,
            "new_plan": new_plan,
            "features_unlocked": [
                k for k, v in PLAN_LIMITS[new_plan]["features"].items()
                if v and not PLAN_LIMITS.get(old_plan, PLAN_LIMITS["free"])["features"].get(k)
            ]
        }
        
    finally:
        db.close()


def start_trial(user_id: int, plan: str = "pro", days: int = 14) -> Dict:
    """Start a free trial for a plan."""
    from backend.app.db.models import UserPlan
    db = SessionLocal()
    try:
        plan_record = db.query(UserPlan).filter(UserPlan.user_id == user_id).first()
        
        if not plan_record:
            plan_record = UserPlan(user_id=user_id)
            db.add(plan_record)
        
        if plan_record.status == "trial":
            return {"success": False, "error": "Already on trial"}
        
        plan_record.plan = plan
        plan_record.status = "trial"
        plan_record.started_at = datetime.utcnow()
        plan_record.trial_ends_at = datetime.utcnow() + timedelta(days=days)
        
        db.commit()
        
        return {
            "success": True,
            "plan": plan,
            "trial_ends": plan_record.trial_ends_at.isoformat(),
            "days": days
        }
        
    finally:
        db.close()


def cancel_subscription(user_id: int) -> Dict:
    """Cancel subscription (reverts to free at period end)."""
    from backend.app.db.models import UserPlan
    db = SessionLocal()
    try:
        plan = db.query(UserPlan).filter(UserPlan.user_id == user_id).first()
        
        if not plan or plan.plan == "free":
            return {"success": False, "error": "No active subscription"}
        
        plan.cancelled_at = datetime.utcnow()
        plan.status = "cancelled"
        # Keep features until expires_at
        
        db.commit()
        
        return {
            "success": True,
            "access_until": plan.expires_at.isoformat() if plan.expires_at else None
        }
        
    finally:
        db.close()


# ============================================
# ONBOARDING
# ============================================

def get_onboarding_status(user_id: int) -> Dict:
    """Get user's onboarding progress."""
    from backend.app.db.models import OnboardingProgress
    db = SessionLocal()
    try:
        progress = db.query(OnboardingProgress).filter(
            OnboardingProgress.user_id == user_id
        ).first()
        
        if not progress:
            progress = OnboardingProgress(user_id=user_id)
            db.add(progress)
            db.commit()
            db.refresh(progress)
        
        steps = [
            {"key": "data_upload", "done": progress.step_data_upload, "title": "Upload Data"},
            {"key": "cashflow_config", "done": progress.step_cashflow_config, "title": "Configure Cashflow"},
            {"key": "alerts_config", "done": progress.step_alerts_config, "title": "Set Up Alerts"}
        ]
        
        completed_count = sum(1 for s in steps if s["done"])
        is_complete = completed_count == 3 or progress.skipped
        
        return {
            "steps": steps,
            "completed": completed_count,
            "total": 3,
            "is_complete": is_complete,
            "skipped": progress.skipped,
            "completed_at": progress.completed_at.isoformat() if progress.completed_at else None
        }
        
    finally:
        db.close()


def update_onboarding_step(user_id: int, step: str, done: bool = True) -> Dict:
    """Mark an onboarding step as complete."""
    from backend.app.db.models import OnboardingProgress
    db = SessionLocal()
    try:
        progress = db.query(OnboardingProgress).filter(
            OnboardingProgress.user_id == user_id
        ).first()
        
        if not progress:
            progress = OnboardingProgress(user_id=user_id)
            db.add(progress)
        
        if step == "data_upload":
            progress.step_data_upload = done
        elif step == "cashflow_config":
            progress.step_cashflow_config = done
        elif step == "alerts_config":
            progress.step_alerts_config = done
        
        # Check if all complete
        if progress.step_data_upload and progress.step_cashflow_config and progress.step_alerts_config:
            progress.completed_at = datetime.utcnow()
        
        db.commit()
        
        return get_onboarding_status(user_id)
        
    finally:
        db.close()


def skip_onboarding(user_id: int) -> Dict:
    """Skip onboarding for user."""
    from backend.app.db.models import OnboardingProgress
    db = SessionLocal()
    try:
        progress = db.query(OnboardingProgress).filter(
            OnboardingProgress.user_id == user_id
        ).first()
        
        if not progress:
            progress = OnboardingProgress(user_id=user_id)
            db.add(progress)
        
        progress.skipped = True
        db.commit()
        
        return {"success": True}
        
    finally:
        db.close()


# ============================================
# PRICING DISPLAY
# ============================================

def get_pricing_table() -> List[Dict]:
    """Get formatted pricing table for UI."""
    return [
        {
            "plan": "free",
            "name": "Free",
            "price": "€0",
            "period": "forever",
            "features": [
                "50 SKUs",
                "7-day forecast",
                "Risk Score",
                "Basic analytics"
            ],
            "cta": "Current Plan",
            "highlighted": False
        },
        {
            "plan": "pro",
            "name": "Pro",
            "price": "€49",
            "period": "/month",
            "features": [
                "500 SKUs",
                "30-day forecast",
                "Email Alerts",
                "Health History",
                "Decision Value Tracking",
                "Priority support"
            ],
            "cta": "Start Free Trial",
            "highlighted": True,
            "badge": "Most Popular"
        },
        {
            "plan": "fintech",
            "name": "Fintech",
            "price": "€149",
            "period": "/month",
            "features": [
                "Unlimited SKUs",
                "Unlimited forecast",
                "Banking Sync",
                "API Access",
                "Priority processing",
                "Dedicated support"
            ],
            "cta": "Contact Sales",
            "highlighted": False
        }
    ]

