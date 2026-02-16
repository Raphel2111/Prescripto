
"""
Public API for PrescriptoAI
Fintech Plan only - OAuth-style API key authentication

"The API is an extension of the platform, not a replacement for the dashboard.
Enables B2B integrations without exposing sensitive data from other users."
"""

import os
import secrets
import hashlib
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from functools import wraps
from fastapi import HTTPException, Header, Request
from backend.app.db.database import SessionLocal
# from backend.app.db.models import (
#     User, APIKey, APILog, UserPlan, Product, CashflowSettings,
#     FinancialHealthSnapshot, Badge, BankAccount
# ) # Moved inside


# ============================================
# CONFIGURATION
# ============================================

API_KEY_PREFIX = "psc_"  # PrescriptoAI prefix
DEFAULT_RATE_LIMIT = 1000  # Requests per hour
RATE_LIMIT_WINDOW = 3600  # 1 hour in seconds

# In-memory rate limiting (use Redis in production)
_rate_limit_cache = {}


# ============================================
# API KEY MANAGEMENT
# ============================================

def generate_api_key() -> tuple:
    """
    Generate a new API key.
    Returns (full_key, prefix, hash).
    """
    random_part = secrets.token_urlsafe(32)
    full_key = f"{API_KEY_PREFIX}{random_part}"
    key_hash = hashlib.sha256(full_key.encode()).hexdigest()
    prefix = full_key[:12]  # Show prefix for identification
    
    return full_key, prefix, key_hash


def create_api_key(user_id: int, name: str, scopes: List[str] = None) -> Dict:
    """
    Create a new API key for a user.
    Only Fintech Plan users can create keys.
    """
    from backend.app.db.models import UserPlan, APIKey
    db = SessionLocal()
    try:
        # Check plan
        plan = db.query(UserPlan).filter(UserPlan.user_id == user_id).first()
        if not plan or plan.plan != "fintech":
            raise HTTPException(
                status_code=403, 
                detail="API access requires Fintech Plan"
            )
        
        # Check existing keys (limit to 5)
        existing = db.query(APIKey).filter(
            APIKey.user_id == user_id,
            APIKey.is_active == True
        ).count()
        
        if existing >= 5:
            raise HTTPException(
                status_code=400, 
                detail="Maximum 5 active API keys allowed"
            )
        
        # Generate key
        full_key, prefix, key_hash = generate_api_key()
        
        # Default scopes
        if not scopes:
            scopes = ["read_inventory", "read_cashflow", "read_health", "read_badges"]
        
        api_key = APIKey(
            user_id=user_id,
            name=name,
            key_prefix=prefix,
            key_hash=key_hash,
            scopes=",".join(scopes),
            rate_limit=DEFAULT_RATE_LIMIT
        )
        
        db.add(api_key)
        db.commit()
        db.refresh(api_key)
        
        return {
            "id": api_key.id,
            "name": api_key.name,
            "key": full_key,  # Only shown once!
            "prefix": prefix,
            "scopes": scopes,
            "rate_limit": api_key.rate_limit,
            "warning": "Save this key securely. It will not be shown again."
        }
        
    finally:
        db.close()


def list_api_keys(user_id: int) -> List[Dict]:
    """List all API keys for a user (without revealing full keys)."""
    from backend.app.db.models import APIKey
    db = SessionLocal()
    try:
        keys = db.query(APIKey).filter(
            APIKey.user_id == user_id,
            APIKey.is_active == True
        ).order_by(APIKey.created_at.desc()).all()
        
        return [{
            "id": k.id,
            "name": k.name,
            "prefix": k.key_prefix,
            "scopes": k.scopes.split(",") if k.scopes else [],
            "rate_limit": k.rate_limit,
            "request_count": k.request_count,
            "last_used_at": k.last_used_at.isoformat() if k.last_used_at else None,
            "created_at": k.created_at.isoformat() if k.created_at else None
        } for k in keys]
        
    finally:
        db.close()


def revoke_api_key(user_id: int, key_id: int) -> Dict:
    """Revoke an API key."""
    from backend.app.db.models import APIKey
    db = SessionLocal()
    try:
        key = db.query(APIKey).filter(
            APIKey.id == key_id,
            APIKey.user_id == user_id
        ).first()
        
        if not key:
            raise HTTPException(status_code=404, detail="API key not found")
        
        key.is_active = False
        key.revoked_at = datetime.utcnow()
        db.commit()
        
        return {"success": True, "message": "API key revoked"}
        
    finally:
        db.close()


def get_api_stats(user_id: int) -> Dict:
    """Get API usage statistics for a user."""
    from backend.app.db.models import APIKey, APILog
    db = SessionLocal()
    try:
        keys = db.query(APIKey).filter(
            APIKey.user_id == user_id
        ).all()
        
        active_keys = [k for k in keys if k.is_active]
        total_requests = sum(k.request_count for k in keys)
        
        # Get recent logs
        recent_logs = db.query(APILog).join(APIKey).filter(
            APIKey.user_id == user_id
        ).order_by(APILog.created_at.desc()).limit(10).all()
        
        return {
            "total_keys": len(keys),
            "active_keys": len(active_keys),
            "total_requests": total_requests,
            "recent_activity": [{
                "endpoint": log.endpoint,
                "status": log.status_code,
                "time_ms": log.response_time_ms,
                "date": log.created_at.isoformat() if log.created_at else None
            } for log in recent_logs]
        }
        
    finally:
        db.close()


# ============================================
# API KEY AUTHENTICATION
# ============================================

def validate_api_key(api_key: str, required_scope: str = None) -> Dict:
    """
    Validate an API key and return user info.
    Checks rate limits and logs the request.
    """
    if not api_key or not api_key.startswith(API_KEY_PREFIX):
        raise HTTPException(status_code=401, detail="Invalid API key format")
    
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    
    from backend.app.db.models import APIKey
    db = SessionLocal()
    try:
        key = db.query(APIKey).filter(
            APIKey.key_hash == key_hash,
            APIKey.is_active == True
        ).first()
        
        if not key:
            raise HTTPException(status_code=401, detail="Invalid or revoked API key")
        
        # Check expiration
        if key.expires_at and key.expires_at < datetime.utcnow():
            raise HTTPException(status_code=401, detail="API key expired")
        
        # Check scope
        if required_scope:
            scopes = key.scopes.split(",") if key.scopes else []
            if required_scope not in scopes:
                raise HTTPException(
                    status_code=403, 
                    detail=f"API key missing required scope: {required_scope}"
                )
        
        # Check rate limit
        cache_key = f"rate:{key.id}"
        current_time = int(time.time())
        window_start = current_time - RATE_LIMIT_WINDOW
        
        if cache_key in _rate_limit_cache:
            requests_in_window = [
                t for t in _rate_limit_cache[cache_key] 
                if t > window_start
            ]
            if len(requests_in_window) >= key.rate_limit:
                raise HTTPException(
                    status_code=429, 
                    detail=f"Rate limit exceeded. Limit: {key.rate_limit}/hour"
                )
            _rate_limit_cache[cache_key] = requests_in_window + [current_time]
        else:
            _rate_limit_cache[cache_key] = [current_time]
        
        # Update usage stats
        key.request_count += 1
        key.last_used_at = datetime.utcnow()
        db.commit()
        
        return {
            "key_id": key.id,
            "user_id": key.user_id,
            "scopes": key.scopes.split(",") if key.scopes else [],
            "rate_limit": key.rate_limit,
            "requests_remaining": key.rate_limit - len(_rate_limit_cache.get(cache_key, []))
        }
        
    finally:
        db.close()


def log_api_request(key_id: int, endpoint: str, method: str, 
                    status_code: int, response_time_ms: int = None,
                    ip_address: str = None, user_agent: str = None):
    """Log an API request for audit trail."""
    from backend.app.db.models import APILog
    db = SessionLocal()
    try:
        log = APILog(
            api_key_id=key_id,
            endpoint=endpoint,
            method=method,
            status_code=status_code,
            response_time_ms=response_time_ms,
            ip_address=ip_address,
            user_agent=user_agent
        )
        db.add(log)
        db.commit()
    finally:
        db.close()


# ============================================
# PUBLIC API ENDPOINTS DATA
# ============================================

def get_public_inventory(user_id: int) -> Dict:
    """Get inventory data for public API."""
    from backend.app.db.models import Product
    db = SessionLocal()
    try:
        products = db.query(Product).filter(Product.user_id == user_id).all()
        
        return {
            "total_skus": len(products),
            "items": [{
                "sku": p.sku,
                "name": p.name,
                "stock": p.stock,
                "price": p.price,
                "cost": p.cost,
                "lead_time_days": getattr(p, 'lead_time', 7),
                "reorder_point": getattr(p, 'reorder_point', 10),
                "status": "low_stock" if p.stock < 10 else "in_stock"
            } for p in products[:100]]  # Limit to 100
        }
    finally:
        db.close()


def get_public_cashflow(user_id: int) -> Dict:
    """Get cashflow data for public API."""
    from backend.app.db.models import CashflowSettings, BankAccount
    db = SessionLocal()
    try:
        settings = db.query(CashflowSettings).filter(
            CashflowSettings.user_id == user_id
        ).first()
        
        if not settings:
            return {"error": "Cashflow not configured"}
        
        # Calculate runway
        daily_cost = settings.monthly_fixed_costs / 30 if settings.monthly_fixed_costs else 0
        runway_days = settings.bank_balance / daily_cost if daily_cost > 0 else 365
        
        # Get bank accounts
        accounts = db.query(BankAccount).filter(
            BankAccount.user_id == user_id,
            BankAccount.is_active == True
        ).all()
        
        return {
            "bank_balance": settings.bank_balance,
            "monthly_fixed_costs": settings.monthly_fixed_costs,
            "monthly_revenue_avg": settings.monthly_revenue_avg,
            "runway_days": round(runway_days, 1),
            "accounts_connected": len(accounts),
            "total_from_accounts": sum(a.balance for a in accounts),
            "last_updated": settings.updated_at.isoformat() if settings.updated_at else None
        }
    finally:
        db.close()


def get_public_health(user_id: int, days: int = 30) -> Dict:
    """Get financial health data for public API."""
    from backend.app.db.models import FinancialHealthSnapshot
    db = SessionLocal()
    try:
        cutoff = datetime.utcnow() - timedelta(days=days)
        snapshots = db.query(FinancialHealthSnapshot).filter(
            FinancialHealthSnapshot.user_id == user_id,
            FinancialHealthSnapshot.date >= cutoff
        ).order_by(FinancialHealthSnapshot.date.desc()).all()
        
        if not snapshots:
            return {"error": "No health data available", "timeline": []}
        
        latest = snapshots[0]
        avg_score = sum(s.health_score for s in snapshots) / len(snapshots)
        
        return {
            "current_score": latest.health_score,
            "average_score": round(avg_score, 1),
            "trend": "up" if len(snapshots) > 1 and snapshots[0].health_score > snapshots[-1].health_score else "down",
            "stability": latest.stability_index,
            "timeline": [{
                "date": s.date.isoformat() if s.date else None,
                "score": s.health_score,
                "runway": s.runway_days,
                "band": s.health_band
            } for s in snapshots[:30]]
        }
    finally:
        db.close()


def get_public_badges(user_id: int) -> Dict:
    """Get badges data for public API."""
    from backend.app.db.models import Badge
    db = SessionLocal()
    try:
        badges = db.query(Badge).filter(Badge.user_id == user_id).all()
        
        return {
            "total_unlocked": len(badges),
            "total_levels": sum(b.level for b in badges),
            "badges": [{
                "type": b.badge_type,
                "level": b.level,
                "unlocked_at": b.unlocked_at.isoformat() if b.unlocked_at else None
            } for b in badges]
        }
    finally:
        db.close()


def simulate_what_if(user_id: int, scenario: Dict) -> Dict:
    """
    Simulate a "what-if" scenario.
    E.g., "What if I order 500 units of SKU-123?"
    """
    from backend.app.db.models import CashflowSettings, Product
    db = SessionLocal()
    try:
        settings = db.query(CashflowSettings).filter(
            CashflowSettings.user_id == user_id
        ).first()
        
        if not settings:
            return {"error": "Cashflow not configured"}
        
        # Parse scenario
        po_amount = scenario.get("po_amount", 0)
        sku = scenario.get("sku")
        quantity = scenario.get("quantity", 0)
        
        # Calculate if using SKU
        if sku and quantity:
            product = db.query(Product).filter(
                Product.user_id == user_id,
                Product.sku == sku
            ).first()
            if product:
                po_amount = product.cost * quantity
        
        # Current state
        current_balance = settings.bank_balance
        daily_cost = settings.monthly_fixed_costs / 30 if settings.monthly_fixed_costs else 0
        current_runway = current_balance / daily_cost if daily_cost > 0 else 365
        
        # After PO
        new_balance = current_balance - po_amount
        new_runway = new_balance / daily_cost if daily_cost > 0 else 365
        
        # Risk assessment
        risk_level = "low"
        if new_runway < 30:
            risk_level = "critical"
        elif new_runway < 60:
            risk_level = "high"
        elif new_runway < 90:
            risk_level = "medium"
        
        return {
            "scenario": {
                "po_amount": po_amount,
                "sku": sku,
                "quantity": quantity
            },
            "current_state": {
                "balance": current_balance,
                "runway_days": round(current_runway, 1)
            },
            "projected_state": {
                "balance": new_balance,
                "runway_days": round(new_runway, 1),
                "balance_change": -po_amount,
                "runway_change": round(new_runway - current_runway, 1)
            },
            "risk_assessment": {
                "level": risk_level,
                "recommendation": "proceed" if risk_level == "low" else 
                                  "caution" if risk_level == "medium" else
                                  "reconsider"
            }
        }
    finally:
        db.close()
