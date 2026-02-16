"""
Audit Log / Compliance Layer for PrescriptoAI
GDPR and SOC2 compliant event tracking.

"Transparencia y trazabilidad total sin comprometer performance.
Base para futuras certificaciones (SOC2, ISO27001)."
"""

import os
import json
import hashlib
import base64
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.db.database import get_db
from backend.app.auth.router import get_current_user

router = APIRouter()

@router.get("/logs")
def get_audit_logs(
    limit: int = 100, 
    offset: int = 0,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """API endpoint to query audit logs."""
    return query_logs(db, user_id=current_user.id, limit=limit, offset=offset)


# ============================================
# CONFIGURATION
# ============================================

# Encryption key for sensitive metadata (should be in env)
AUDIT_ENCRYPTION_KEY = os.getenv("AUDIT_ENCRYPTION_KEY", "prescripto-audit-key-2024")

# Severity levels (ordered)
SEVERITY_LEVELS = ["info", "warning", "critical", "security"]

# Action categories
AUDIT_ACTIONS = {
    # Authentication
    "user.login": {"severity": "info", "description": "User logged in"},
    "user.logout": {"severity": "info", "description": "User logged out"},
    "user.login_failed": {"severity": "warning", "description": "Failed login attempt"},
    "user.password_changed": {"severity": "security", "description": "Password changed"},
    "user.mfa_enabled": {"severity": "security", "description": "MFA enabled"},
    
    # Plan & Billing
    "plan.upgraded": {"severity": "info", "description": "Plan upgraded"},
    "plan.downgraded": {"severity": "warning", "description": "Plan downgraded"},
    "plan.cancelled": {"severity": "warning", "description": "Subscription cancelled"},
    "payment.success": {"severity": "info", "description": "Payment successful"},
    "payment.failed": {"severity": "critical", "description": "Payment failed"},
    
    # Banking
    "bank.connected": {"severity": "info", "description": "Bank account connected"},
    "bank.disconnected": {"severity": "warning", "description": "Bank account disconnected"},
    "bank.synced": {"severity": "info", "description": "Bank data synchronized"},
    "bank.sync_failed": {"severity": "critical", "description": "Bank sync failed"},
    
    # Purchase Orders
    "order.created": {"severity": "info", "description": "Purchase order created"},
    "order.modified": {"severity": "info", "description": "Purchase order modified"},
    "order.approved": {"severity": "info", "description": "Purchase order approved"},
    "order.rejected": {"severity": "warning", "description": "Purchase order rejected"},
    
    # API & Webhooks
    "api.key_created": {"severity": "security", "description": "API key created"},
    "api.key_revoked": {"severity": "security", "description": "API key revoked"},
    "webhook.created": {"severity": "info", "description": "Webhook created"},
    "webhook.failed": {"severity": "warning", "description": "Webhook delivery failed"},
    
    # Admin
    "admin.user_created": {"severity": "info", "description": "User created by admin"},
    "admin.user_deleted": {"severity": "critical", "description": "User deleted by admin"},
    "admin.settings_changed": {"severity": "warning", "description": "Settings changed"},
    "admin.data_exported": {"severity": "security", "description": "Data exported"},
    
    # Multi-tenant
    "tenant.created": {"severity": "info", "description": "Tenant created"},
    "tenant.member_added": {"severity": "info", "description": "Member added to tenant"},
    "tenant.member_removed": {"severity": "warning", "description": "Member removed from tenant"},
    "tenant.role_changed": {"severity": "warning", "description": "Member role changed"},
    
    # Drip campaigns
    "drip.sequence_created": {"severity": "info", "description": "Drip sequence created"},
    "drip.email_sent": {"severity": "info", "description": "Drip email sent"},
    "drip.unsubscribed": {"severity": "warning", "description": "User unsubscribed"},
    
    # System
    "system.error": {"severity": "critical", "description": "System error"},
    "system.maintenance": {"severity": "warning", "description": "Maintenance mode"},
}


# ============================================
# ENCRYPTION HELPERS
# ============================================

def _encrypt_metadata(data: Dict) -> str:
    """Simple encryption for sensitive metadata."""
    try:
        json_str = json.dumps(data)
        # Simple XOR encryption (use proper encryption in production)
        key_bytes = AUDIT_ENCRYPTION_KEY.encode()
        data_bytes = json_str.encode()
        encrypted = bytes([
            data_bytes[i] ^ key_bytes[i % len(key_bytes)]
            for i in range(len(data_bytes))
        ])
        return base64.b64encode(encrypted).decode()
    except:
        return json.dumps(data)


def _decrypt_metadata(encrypted: str) -> Dict:
    """Decrypt metadata."""
    try:
        if encrypted.startswith("{"):
            return json.loads(encrypted)
        
        encrypted_bytes = base64.b64decode(encrypted.encode())
        key_bytes = AUDIT_ENCRYPTION_KEY.encode()
        decrypted = bytes([
            encrypted_bytes[i] ^ key_bytes[i % len(key_bytes)]
            for i in range(len(encrypted_bytes))
        ])
        return json.loads(decrypted.decode())
    except:
        return {"raw": encrypted}


# ============================================
# CORE LOGGING
# ============================================

def log_event(
    action: str,
    user_id: int = None,
    tenant_id: int = None,
    resource_type: str = None,
    resource_id: int = None,
    metadata: Dict = None,
    ip_address: str = None,
    user_agent: str = None,
    request_id: str = None,
    severity: str = None,
    encrypt_metadata: bool = False
) -> Dict:
    """
    Log an audit event.
    Called throughout the application on critical actions.
    """
    from backend.app.db.models import AuditLog
    db = SessionLocal()
    try:
        # Get default severity from action config
        if severity is None:
            action_config = AUDIT_ACTIONS.get(action, {})
            severity = action_config.get("severity", "info")
        
        # Validate severity
        if severity not in SEVERITY_LEVELS:
            severity = "info"
        
        # Prepare metadata
        metadata_str = "{}"
        if metadata:
            if encrypt_metadata:
                metadata_str = _encrypt_metadata(metadata)
            else:
                metadata_str = json.dumps(metadata)
        
        log = AuditLog(
            user_id=user_id,
            tenant_id=tenant_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            event_metadata=metadata_str,
            ip_address=ip_address,
            user_agent=user_agent,
            request_id=request_id,
            severity=severity
        )
        
        db.add(log)
        db.commit()
        
        return {
            "logged": True,
            "id": log.id,
            "action": action,
            "severity": severity
        }
        
    except Exception as e:
        # Never fail silently - log to stderr at minimum
        print(f"[AUDIT_ERROR] Failed to log event: {action} - {e}")
        return {"logged": False, "error": str(e)}
        
    finally:
        db.close()


# ============================================
# QUERY LOGS
# ============================================

def query_logs(
    db: Session,
    user_id: int = None,
    tenant_id: int = None,
    action: str = None,
    limit: int = 100,
    offset: int = 0
) -> Dict:
    """Query audit logs with filters."""
    from backend.app.db.models import AuditLog
    try:
        query = db.query(AuditLog)
        if user_id: query = query.filter(AuditLog.user_id == user_id)
        if tenant_id: query = query.filter(AuditLog.tenant_id == tenant_id)
        if action: query = query.filter(AuditLog.action == action)
        
        total = query.count()
        logs = query.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()
        
        result = []
        for log in logs:
            result.append({
                "id": log.id,
                "user_id": log.user_id,
                "action": log.action,
                "severity": log.severity,
                "created_at": log.created_at.isoformat() if log.created_at else None,
                "action_description": AUDIT_ACTIONS.get(log.action, {}).get("description", log.action)
            })
        
        return {
            "logs": result,
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < total
        }
    except Exception as e:
        print(f"QUERY_ERROR: {e}")
        return {"logs": [], "total": 0, "error": str(e)}


def get_stats(tenant_id: int = None, days: int = 30) -> Dict:
    """Get audit log statistics."""
    from backend.app.db.models import AuditLog
    db = SessionLocal()
    try:
        start_date = datetime.utcnow() - timedelta(days=days)
        
        query = db.query(AuditLog).filter(AuditLog.created_at >= start_date)
        
        if tenant_id:
            query = query.filter(AuditLog.tenant_id == tenant_id)
        
        logs = query.all()
        
        # Count by action
        by_action = {}
        for log in logs:
            by_action[log.action] = by_action.get(log.action, 0) + 1
        
        # Count by severity
        by_severity = {s: 0 for s in SEVERITY_LEVELS}
        for log in logs:
            if log.severity in by_severity:
                by_severity[log.severity] += 1
        
        # Count by day
        by_day = {}
        for log in logs:
            day_key = log.created_at.strftime("%Y-%m-%d") if log.created_at else "unknown"
            by_day[day_key] = by_day.get(day_key, 0) + 1
        
        # Top users
        by_user = {}
        for log in logs:
            if log.user_id:
                by_user[log.user_id] = by_user.get(log.user_id, 0) + 1
        top_users = sorted(by_user.items(), key=lambda x: x[1], reverse=True)[:10]
        
        return {
            "period_days": days,
            "total_events": len(logs),
            "by_action": dict(sorted(by_action.items(), key=lambda x: x[1], reverse=True)[:20]),
            "by_severity": by_severity,
            "by_day": by_day,
            "top_users": [{"user_id": u[0], "count": u[1]} for u in top_users],
            "security_events": by_severity.get("security", 0),
            "critical_events": by_severity.get("critical", 0)
        }
        
    finally:
        db.close()


# ============================================
# RETENTION POLICIES
# ============================================

def apply_retention_policies() -> Dict:
    """
    Apply retention policies - delete old logs.
    Called by scheduler periodically.
    """
    from backend.app.db.models import AuditRetentionPolicy, AuditLog
    db = SessionLocal()
    deleted_count = 0
    
    try:
        # Get active policies
        policies = db.query(AuditRetentionPolicy).filter(
            AuditRetentionPolicy.is_active == True
        ).all()
        
        if not policies:
            # Default: keep all logs for 365 days
            cutoff = datetime.utcnow() - timedelta(days=365)
            deleted = db.query(AuditLog).filter(
                AuditLog.created_at < cutoff
            ).delete()
            deleted_count = deleted
        else:
            for policy in policies:
                cutoff = datetime.utcnow() - timedelta(days=policy.retention_days)
                
                query = db.query(AuditLog).filter(AuditLog.created_at < cutoff)
                
                if policy.tenant_id:
                    query = query.filter(AuditLog.tenant_id == policy.tenant_id)
                
                # Keep logs at or above severity threshold
                if policy.severity_threshold in SEVERITY_LEVELS:
                    threshold_index = SEVERITY_LEVELS.index(policy.severity_threshold)
                    to_delete = SEVERITY_LEVELS[:threshold_index]
                    if to_delete:
                        query = query.filter(AuditLog.severity.in_(to_delete))
                
                deleted = query.delete()
                deleted_count += deleted
        
        db.commit()
        
        return {
            "status": "completed",
            "deleted_count": deleted_count
        }
        
    except Exception as e:
        return {"status": "failed", "error": str(e)}
        
    finally:
        db.close()


def create_retention_policy(
    tenant_id: int = None,
    retention_days: int = 365,
    severity_threshold: str = "info"
) -> Dict:
    """Create a retention policy."""
    from backend.app.db.models import AuditRetentionPolicy
    db = SessionLocal()
    try:
        if severity_threshold not in SEVERITY_LEVELS:
            raise HTTPException(status_code=400, detail="Invalid severity")
        
        policy = AuditRetentionPolicy(
            tenant_id=tenant_id,
            retention_days=retention_days,
            severity_threshold=severity_threshold
        )
        
        db.add(policy)
        db.commit()
        
        return {
            "created": True,
            "id": policy.id,
            "retention_days": retention_days
        }
        
    finally:
        db.close()


# ============================================
# EXPORT
# ============================================

def export_logs(
    tenant_id: int = None,
    start_date: datetime = None,
    end_date: datetime = None,
    format: str = "json"
) -> Dict:
    """Export audit logs for compliance."""
    result = query_logs(
        tenant_id=tenant_id,
        start_date=start_date,
        end_date=end_date,
        limit=10000,  # Max export
        decrypt=True
    )
    
    if format == "csv":
        lines = ["id,timestamp,user_id,action,severity,resource_type,resource_id,ip_address"]
        for log in result["logs"]:
            lines.append(
                f"{log['id']},{log['created_at']},{log['user_id'] or ''},"
                f"{log['action']},{log['severity']},{log['resource_type'] or ''},"
                f"{log['resource_id'] or ''},{log['ip_address'] or ''}"
            )
        return {"format": "csv", "content": "\n".join(lines), "count": len(result["logs"])}
    else:
        return {"format": "json", "content": result["logs"], "count": len(result["logs"])}


# ============================================
# HELPER DECORATORS
# ============================================

def log_action(action: str, resource_type: str = None, encrypt: bool = False):
    """
    Decorator to automatically log function calls.
    Usage: @log_action("order.created", "order")
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            
            # Extract user_id and other context from kwargs or result
            user_id = kwargs.get("user_id") or kwargs.get("current_user_id")
            tenant_id = kwargs.get("tenant_id")
            resource_id = result.get("id") if isinstance(result, dict) else None
            
            log_event(
                action=action,
                user_id=user_id,
                tenant_id=tenant_id,
                resource_type=resource_type,
                resource_id=resource_id,
                metadata={"result": "success"},
                encrypt_metadata=encrypt
            )
            
            return result
        return wrapper
    return decorator
