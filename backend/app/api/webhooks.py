"""
Webhooks System for PrescriptoAI
Real-time event notifications with HMAC signing and retry logic.

"Conectar la plataforma con ecosistema B2B.
Asegurar delivery confiable sin comprometer performance del core SaaS."
"""


import os
import json
import hmac
import hashlib
import secrets
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from queue import Queue
from fastapi import HTTPException
from backend.app.db.database import SessionLocal
# from backend.app.db.models import (
#     User, UserPlan, WebhookSubscription, WebhookLog
# ) # Moved inside

# ============================================
# CONFIGURATION
# ============================================

# Supported webhook events
WEBHOOK_EVENTS = {
    "po_created": "Purchase order created",
    "po_reduced_safe": "Purchase order reduced to safe amount",
    "po_risk_accepted": "Risky purchase order accepted",
    "runway_critical": "Cash runway critically low (<30 days)",
    "risk_high": "Financial risk is high",
    "risk_critical": "Financial risk is critical",
    "badge_unlocked": "Achievement badge unlocked",
    "health_improved": "Financial health score improved",
    "bank_synced": "Bank account synchronized"
}

# Delivery settings
MAX_RETRIES = 3
RETRY_DELAYS = [60, 300, 900]  # 1 min, 5 min, 15 min
DELIVERY_TIMEOUT = 10  # seconds
MAX_PAYLOAD_SIZE = 65536  # 64KB

# Async delivery queue
_webhook_queue = Queue()
_delivery_thread = None


# ============================================
# SUBSCRIPTION MANAGEMENT
# ============================================

def generate_secret() -> str:
    """Generate a secure webhook secret for HMAC signing."""
    return f"whsec_{secrets.token_urlsafe(32)}"


def register_webhook(user_id: int, name: str, url: str, 
                     events: List[str] = None) -> Dict:
    """
    Register a new webhook subscription.
    Fintech Plan only.
    """
    from backend.app.db.models import UserPlan, WebhookSubscription
    db = SessionLocal()
    try:
        # Check plan
        plan = db.query(UserPlan).filter(UserPlan.user_id == user_id).first()
        if not plan or plan.plan != "fintech":
            raise HTTPException(
                status_code=403,
                detail="Webhooks require Fintech Plan"
            )
        
        # Validate URL
        if not url.startswith("https://"):
            raise HTTPException(
                status_code=400,
                detail="Webhook URL must use HTTPS"
            )
        
        # Validate events
        if events:
            invalid = [e for e in events if e not in WEBHOOK_EVENTS]
            if invalid:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid events: {invalid}"
                )
        else:
            events = ["po_created", "runway_critical", "risk_critical", "badge_unlocked"]
        
        # Check existing subscriptions (max 5)
        existing = db.query(WebhookSubscription).filter(
            WebhookSubscription.user_id == user_id,
            WebhookSubscription.is_active == True
        ).count()
        
        if existing >= 5:
            raise HTTPException(
                status_code=400,
                detail="Maximum 5 active webhooks allowed"
            )
        
        # Generate secret
        secret = generate_secret()
        
        subscription = WebhookSubscription(
            user_id=user_id,
            name=name,
            url=url,
            secret=secret,
            events=",".join(events)
        )
        
        db.add(subscription)
        db.commit()
        db.refresh(subscription)
        
        return {
            "id": subscription.id,
            "name": subscription.name,
            "url": subscription.url,
            "secret": secret,  # Only shown once!
            "events": events,
            "warning": "Save this secret securely. It will not be shown again."
        }
        
    finally:
        db.close()


def list_webhooks(user_id: int) -> List[Dict]:
    """List all webhook subscriptions for a user."""
    from backend.app.db.models import WebhookSubscription
    db = SessionLocal()
    try:
        subs = db.query(WebhookSubscription).filter(
            WebhookSubscription.user_id == user_id
        ).order_by(WebhookSubscription.created_at.desc()).all()
        
        return [{
            "id": s.id,
            "name": s.name,
            "url": s.url,
            "events": s.events.split(",") if s.events else [],
            "is_active": s.is_active,
            "total_sent": s.total_sent,
            "total_failed": s.total_failed,
            "last_triggered": s.last_triggered.isoformat() if s.last_triggered else None,
            "last_success": s.last_success.isoformat() if s.last_success else None,
            "created_at": s.created_at.isoformat() if s.created_at else None
        } for s in subs]
        
    finally:
        db.close()


def update_webhook(user_id: int, webhook_id: int, updates: Dict) -> Dict:
    """Update a webhook subscription."""
    from backend.app.db.models import WebhookSubscription
    db = SessionLocal()
    try:
        sub = db.query(WebhookSubscription).filter(
            WebhookSubscription.id == webhook_id,
            WebhookSubscription.user_id == user_id
        ).first()
        
        if not sub:
            raise HTTPException(status_code=404, detail="Webhook not found")
        
        if "name" in updates:
            sub.name = updates["name"]
        if "url" in updates:
            if not updates["url"].startswith("https://"):
                raise HTTPException(status_code=400, detail="URL must use HTTPS")
            sub.url = updates["url"]
        if "events" in updates:
            sub.events = ",".join(updates["events"])
        if "is_active" in updates:
            sub.is_active = updates["is_active"]
        
        db.commit()
        
        return {"status": "updated", "id": webhook_id}
        
    finally:
        db.close()


def delete_webhook(user_id: int, webhook_id: int) -> Dict:
    """Delete/deactivate a webhook subscription."""
    from backend.app.db.models import WebhookSubscription
    db = SessionLocal()
    try:
        sub = db.query(WebhookSubscription).filter(
            WebhookSubscription.id == webhook_id,
            WebhookSubscription.user_id == user_id
        ).first()
        
        if not sub:
            raise HTTPException(status_code=404, detail="Webhook not found")
        
        sub.is_active = False
        db.commit()
        
        return {"status": "deleted", "id": webhook_id}
        
    finally:
        db.close()


def regenerate_secret(user_id: int, webhook_id: int) -> Dict:
    """Regenerate the secret for a webhook."""
    from backend.app.db.models import WebhookSubscription
    db = SessionLocal()
    try:
        sub = db.query(WebhookSubscription).filter(
            WebhookSubscription.id == webhook_id,
            WebhookSubscription.user_id == user_id
        ).first()
        
        if not sub:
            raise HTTPException(status_code=404, detail="Webhook not found")
        
        new_secret = generate_secret()
        sub.secret = new_secret
        db.commit()
        
        return {
            "status": "regenerated",
            "secret": new_secret,
            "warning": "Save this secret securely. It will not be shown again."
        }
        
    finally:
        db.close()


# ============================================
# WEBHOOK DELIVERY
# ============================================

def sign_payload(payload: str, secret: str) -> str:
    """
    Sign payload using HMAC-SHA256.
    Clients verify: hmac.compare_digest(signature, computed)
    """
    return hmac.new(
        secret.encode('utf-8'),
        payload.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()


def build_payload(event_type: str, data: Dict, user_id: int) -> Dict:
    """Build webhook payload with metadata."""
    return {
        "event": event_type,
        "timestamp": datetime.utcnow().isoformat(),
        "user_id": user_id,
        "data": data
    }


def deliver_webhook(log_id: int) -> Dict:
    """
    Deliver a webhook and update log status.
    Uses requests library for HTTP POST.
    """
    import requests
    from backend.app.db.models import WebhookSubscription, WebhookLog
    
    db = SessionLocal()
    try:
        log = db.query(WebhookLog).filter(WebhookLog.id == log_id).first()
        if not log:
            return {"status": "error", "message": "Log not found"}
        
        sub = db.query(WebhookSubscription).filter(
            WebhookSubscription.id == log.subscription_id
        ).first()
        
        if not sub or not sub.is_active:
            log.status = "cancelled"
            db.commit()
            return {"status": "cancelled", "message": "Subscription inactive"}
        
        # Sign payload
        signature = sign_payload(log.payload, sub.secret)
        
        # Prepare headers
        headers = {
            "Content-Type": "application/json",
            "X-Prescripto-Signature": f"sha256={signature}",
            "X-Prescripto-Event": log.event_type,
            "X-Prescripto-Timestamp": datetime.utcnow().isoformat(),
            "User-Agent": "PrescriptoAI-Webhook/1.0"
        }
        
        # Deliver
        start_time = time.time()
        try:
            response = requests.post(
                sub.url,
                data=log.payload,
                headers=headers,
                timeout=DELIVERY_TIMEOUT
            )
            duration_ms = int((time.time() - start_time) * 1000)
            
            log.response_code = response.status_code
            log.response_body = response.text[:1000]  # Truncate
            log.duration_ms = duration_ms
            log.sent_at = datetime.utcnow()
            
            if 200 <= response.status_code < 300:
                log.status = "sent"
                sub.total_sent += 1
                sub.last_success = datetime.utcnow()
            else:
                # Schedule retry
                if log.attempt < MAX_RETRIES:
                    log.status = "retrying"
                    log.attempt += 1
                    delay = RETRY_DELAYS[min(log.attempt - 1, len(RETRY_DELAYS) - 1)]
                    log.next_retry = datetime.utcnow() + timedelta(seconds=delay)
                else:
                    log.status = "failed"
                    sub.total_failed += 1
                    sub.last_failure = datetime.utcnow()
            
            sub.last_triggered = datetime.utcnow()
            db.commit()
            
            return {
                "status": log.status,
                "response_code": response.status_code,
                "duration_ms": duration_ms
            }
            
        except requests.exceptions.Timeout:
            log.status = "retrying" if log.attempt < MAX_RETRIES else "failed"
            log.response_body = "Timeout"
            if log.attempt < MAX_RETRIES:
                log.attempt += 1
                delay = RETRY_DELAYS[min(log.attempt - 1, len(RETRY_DELAYS) - 1)]
                log.next_retry = datetime.utcnow() + timedelta(seconds=delay)
            else:
                sub.total_failed += 1
            db.commit()
            return {"status": "timeout"}
            
        except Exception as e:
            log.status = "failed"
            log.response_body = str(e)[:500]
            sub.total_failed += 1
            db.commit()
            return {"status": "error", "message": str(e)}
        
    finally:
        db.close()


def trigger_event(user_id: int, event_type: str, data: Dict) -> List[Dict]:
    """
    Trigger a webhook event for all matching subscriptions.
    Called by other parts of the system when events occur.
    """
    if event_type not in WEBHOOK_EVENTS:
        return []
        
    from backend.app.db.models import WebhookSubscription, WebhookLog
    
    db = SessionLocal()
    results = []
    
    try:
        # Find matching subscriptions
        subs = db.query(WebhookSubscription).filter(
            WebhookSubscription.user_id == user_id,
            WebhookSubscription.is_active == True
        ).all()
        
        for sub in subs:
            # Check if subscribed to this event
            subscribed_events = sub.events.split(",") if sub.events else []
            if event_type not in subscribed_events:
                continue
            
            # Build payload
            payload = build_payload(event_type, data, user_id)
            payload_json = json.dumps(payload)
            
            # Create log entry
            log = WebhookLog(
                subscription_id=sub.id,
                event_type=event_type,
                payload=payload_json
            )
            db.add(log)
            db.flush()
            
            # Queue for async delivery
            _webhook_queue.put(log.id)
            
            results.append({
                "subscription_id": sub.id,
                "log_id": log.id,
                "queued": True
            })
        
        db.commit()
        
        # Ensure delivery thread is running
        start_delivery_worker()
        
        return results
        
    finally:
        db.close()


# ============================================
# ASYNC DELIVERY WORKER
# ============================================

def delivery_worker():
    """Background worker to process webhook queue."""
    while True:
        try:
            log_id = _webhook_queue.get(timeout=5)
            if log_id is None:
                break
            deliver_webhook(log_id)
        except:
            pass  # Queue timeout, continue


def start_delivery_worker():
    """Start the delivery worker thread if not running."""
    global _delivery_thread
    if _delivery_thread is None or not _delivery_thread.is_alive():
        _delivery_thread = threading.Thread(target=delivery_worker, daemon=True)
        _delivery_thread.start()


def process_retries():
    """Process pending retries (called by scheduler)."""
    from backend.app.db.models import WebhookLog
    db = SessionLocal()
    try:
        pending = db.query(WebhookLog).filter(
            WebhookLog.status == "retrying",
            WebhookLog.next_retry <= datetime.utcnow()
        ).all()
        
        for log in pending:
            _webhook_queue.put(log.id)
        
        return len(pending)
        
    finally:
        db.close()


# ============================================
# LOGS & TESTING
# ============================================

def get_webhook_logs(user_id: int, webhook_id: int = None, 
                     limit: int = 50) -> List[Dict]:
    """Get webhook delivery logs."""
    from backend.app.db.models import WebhookSubscription, WebhookLog
    db = SessionLocal()
    try:
        query = db.query(WebhookLog).join(WebhookSubscription).filter(
            WebhookSubscription.user_id == user_id
        )
        
        if webhook_id:
            query = query.filter(WebhookLog.subscription_id == webhook_id)
        
        logs = query.order_by(WebhookLog.created_at.desc()).limit(limit).all()
        
        return [{
            "id": l.id,
            "subscription_id": l.subscription_id,
            "event_type": l.event_type,
            "status": l.status,
            "response_code": l.response_code,
            "attempt": l.attempt,
            "duration_ms": l.duration_ms,
            "sent_at": l.sent_at.isoformat() if l.sent_at else None,
            "created_at": l.created_at.isoformat() if l.created_at else None
        } for l in logs]
        
    finally:
        db.close()


def test_webhook(user_id: int, webhook_id: int) -> Dict:
    """Send a test event to a webhook."""
    from backend.app.db.models import WebhookSubscription, WebhookLog
    db = SessionLocal()
    try:
        sub = db.query(WebhookSubscription).filter(
            WebhookSubscription.id == webhook_id,
            WebhookSubscription.user_id == user_id
        ).first()
        
        if not sub:
            raise HTTPException(status_code=404, detail="Webhook not found")
        
        # Create test payload
        payload = build_payload("test", {
            "message": "This is a test webhook from PrescriptoAI",
            "timestamp": datetime.utcnow().isoformat()
        }, user_id)
        payload_json = json.dumps(payload)
        
        # Create log
        log = WebhookLog(
            subscription_id=sub.id,
            event_type="test",
            payload=payload_json
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        
        # Deliver synchronously for testing
        result = deliver_webhook(log.id)
        
        return {
            "log_id": log.id,
            **result
        }
        
    finally:
        db.close()


# ============================================
# EVENT INTEGRATIONS (Called from other modules)
# ============================================

def notify_po_created(user_id: int, sku: str, quantity: int, 
                      amount: float, is_safe: bool) -> List[Dict]:
    """Notify when a purchase order is created."""
    return trigger_event(user_id, "po_created", {
        "sku": sku,
        "quantity": quantity,
        "amount": amount,
        "is_safe": is_safe
    })


def notify_runway_critical(user_id: int, runway_days: float, 
                           balance: float) -> List[Dict]:
    """Notify when runway becomes critical."""
    return trigger_event(user_id, "runway_critical", {
        "runway_days": runway_days,
        "balance": balance
    })


def notify_badge_unlocked(user_id: int, badge_type: str, 
                          level: int) -> List[Dict]:
    """Notify when a badge is unlocked."""
    return trigger_event(user_id, "badge_unlocked", {
        "badge_type": badge_type,
        "level": level
    })


def notify_risk_change(user_id: int, health_score: float, 
                       band: str) -> List[Dict]:
    """Notify when risk level changes."""
    event = "risk_critical" if health_score < 20 else "risk_high"
    return trigger_event(user_id, event, {
        "health_score": health_score,
        "band": band
    })

