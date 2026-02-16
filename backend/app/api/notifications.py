
"""
Cashflow Notifications & Decision Tracking Module
Handles alerts, email notifications, and decision history.
"""

from datetime import datetime, timedelta
from typing import List, Optional
from backend.app.db.database import SessionLocal
# from backend.app.db.models import CashflowDecision, AlertConfig, FinancialSettings, User # Moved inside
from backend.app.api.cashflow import calculate_cashflow_status

# ============================================
# DECISION TRACKING
# ============================================

def record_decision(
    user_id: int,
    decision_type: str,
    order_cost: float = 0,
    balance_before: float = 0,
    balance_after: float = 0,
    runway_before: float = 0,
    runway_after: float = 0,
    risk_level: str = "LOW",
    sku_count: int = 0,
    original_qty: int = 0,
    final_qty: int = 0,
    alert_type: str = None
):
    """Record a financial decision for tracking and analytics."""
    from backend.app.db.models import CashflowDecision
    db = SessionLocal()
    try:
        decision = CashflowDecision(
            user_id=user_id,
            decision_type=decision_type,
            order_cost=order_cost,
            balance_before=balance_before,
            balance_after=balance_after,
            runway_before=runway_before,
            runway_after=runway_after,
            risk_level=risk_level,
            sku_count=sku_count,
            original_qty=original_qty,
            final_qty=final_qty,
            alert_type=alert_type
        )
        db.add(decision)
        db.commit()
        return {"success": True, "decision_id": decision.id}
    except Exception as e:
        db.rollback()
        return {"success": False, "error": str(e)}
    finally:
        db.close()


def get_decision_history(user_id: int, limit: int = 50, decision_type: str = None):
    """Get user's decision history with optional filtering."""
    from backend.app.db.models import CashflowDecision
    db = SessionLocal()
    try:
        query = db.query(CashflowDecision).filter(
            CashflowDecision.user_id == user_id
        )
        
        if decision_type:
            query = query.filter(CashflowDecision.decision_type == decision_type)
        
        decisions = query.order_by(
            CashflowDecision.created_at.desc()
        ).limit(limit).all()
        
        return [
            {
                "id": d.id,
                "type": d.decision_type,
                "order_cost": d.order_cost,
                "balance_before": d.balance_before,
                "balance_after": d.balance_after,
                "runway_before": d.runway_before,
                "runway_after": d.runway_after,
                "risk_level": d.risk_level,
                "sku_count": d.sku_count,
                "original_qty": d.original_qty,
                "final_qty": d.final_qty,
                "alert_type": d.alert_type,
                "created_at": d.created_at.isoformat() if d.created_at else None
            }
            for d in decisions
        ]
    finally:
        db.close()


# ============================================
# VALIDATION METRICS
# ============================================

def get_decision_metrics(user_id: int, days: int = 30):
    """Calculate validation metrics for user's decisions."""
    from backend.app.db.models import CashflowDecision
    db = SessionLocal()
    try:
        since = datetime.utcnow() - timedelta(days=days)
        
        decisions = db.query(CashflowDecision).filter(
            CashflowDecision.user_id == user_id,
            CashflowDecision.created_at >= since
        ).all()
        
        # Count by type
        po_created = len([d for d in decisions if d.decision_type == "PO_CREATED"])
        po_reduced = len([d for d in decisions if d.decision_type == "PO_REDUCED_SAFE"])
        po_risk = len([d for d in decisions if d.decision_type == "PO_RISK_ACCEPTED"])
        alerts_viewed = len([d for d in decisions if d.decision_type == "ALERT_VIEWED"])
        alerts_dismissed = len([d for d in decisions if d.decision_type == "ALERT_DISMISSED"])
        
        # Calculate adjustment rate
        total_pos = po_created + po_reduced + po_risk
        adjustment_rate = (po_reduced / total_pos * 100) if total_pos > 0 else 0
        risk_acceptance_rate = (po_risk / total_pos * 100) if total_pos > 0 else 0
        
        # Alert engagement
        total_alerts = alerts_viewed + alerts_dismissed
        alert_engagement = (alerts_viewed / total_alerts * 100) if total_alerts > 0 else 100
        
        # Money saved by reducing orders
        money_saved = sum([
            d.order_cost * (1 - d.final_qty / d.original_qty) 
            for d in decisions 
            if d.decision_type == "PO_REDUCED_SAFE" and d.original_qty > 0
        ])
        
        # Average reaction time (time between alert and decision)
        # For MVP, we'll calculate average time between decisions
        if len(decisions) > 1:
            sorted_decisions = sorted(decisions, key=lambda x: x.created_at)
            time_diffs = []
            for i in range(1, len(sorted_decisions)):
                diff = (sorted_decisions[i].created_at - sorted_decisions[i-1].created_at).total_seconds() / 60
                if diff < 1440:  # Only count if within 24 hours
                    time_diffs.append(diff)
            avg_reaction_minutes = sum(time_diffs) / len(time_diffs) if time_diffs else 0
        else:
            avg_reaction_minutes = 0
        
        return {
            "period_days": days,
            "total_decisions": len(decisions),
            "po_created": po_created,
            "po_reduced_to_safe": po_reduced,
            "po_risk_accepted": po_risk,
            "alerts_viewed": alerts_viewed,
            "alerts_dismissed": alerts_dismissed,
            "adjustment_rate_pct": round(adjustment_rate, 1),
            "risk_acceptance_rate_pct": round(risk_acceptance_rate, 1),
            "alert_engagement_pct": round(alert_engagement, 1),
            "money_saved_by_adjustments": round(money_saved, 2),
            "avg_reaction_time_minutes": round(avg_reaction_minutes, 1)
        }
    finally:
        db.close()


# ============================================
# ALERT CONFIGURATION
# ============================================

def get_alert_config(user_id: int):
    """Get user's alert configuration."""
    from backend.app.db.models import AlertConfig
    db = SessionLocal()
    try:
        config = db.query(AlertConfig).filter(AlertConfig.user_id == user_id).first()
        
        if not config:
            return {
                "is_configured": False,
                "email_enabled": True,
                "critical_runway_days": 14,
                "warning_runway_days": 30,
                "daily_digest": False,
                "weekly_summary": True,
                "instant_critical": True
            }
        
        return {
            "is_configured": True,
            "email_enabled": config.email_enabled,
            "email_address": config.email_address,
            "critical_runway_days": config.critical_runway_days,
            "warning_runway_days": config.warning_runway_days,
            "daily_digest": config.daily_digest,
            "weekly_summary": config.weekly_summary,
            "instant_critical": config.instant_critical
        }
    finally:
        db.close()


def save_alert_config(user_id: int, config_data: dict):
    """Save user's alert configuration."""
    from backend.app.db.models import AlertConfig
    db = SessionLocal()
    try:
        config = db.query(AlertConfig).filter(AlertConfig.user_id == user_id).first()
        
        if not config:
            config = AlertConfig(user_id=user_id)
            db.add(config)
        
        # Update fields
        for key in ['email_enabled', 'email_address', 'critical_runway_days', 
                    'warning_runway_days', 'daily_digest', 'weekly_summary', 'instant_critical']:
            if key in config_data:
                setattr(config, key, config_data[key])
        
        config.updated_at = datetime.utcnow()
        db.commit()
        
        return {"success": True}
    except Exception as e:
        db.rollback()
        return {"success": False, "error": str(e)}
    finally:
        db.close()


# ============================================
# EMAIL NOTIFICATIONS (MVP - Logging only)
# ============================================

def check_and_send_alerts(user_id: int):
    """
    Check if user needs any alerts and queue them.
    MVP: Returns alerts that would be sent (no actual email sending).
    """
    alerts_to_send = []
    
    # Get user's cashflow status
    status = calculate_cashflow_status(user_id)
    if not status.get("is_configured"):
        return {"alerts": [], "message": "Cashflow not configured"}
    
    # Get alert config
    config = get_alert_config(user_id)
    
    # Check critical runway
    if status["runway_days"] < config["critical_runway_days"]:
        alerts_to_send.append({
            "type": "CRITICAL_RUNWAY",
            "severity": "CRITICAL",
            "title": "Critical Cash Runway",
            "message": f"Only {status['runway_days']} days of runway remaining.",
            "action": "Review cashflow immediately",
            "should_email": config["instant_critical"]
        })
    elif status["runway_days"] < config["warning_runway_days"]:
        alerts_to_send.append({
            "type": "LOW_RUNWAY",
            "severity": "WARNING",
            "title": "Low Cash Runway",
            "message": f"{status['runway_days']} days of runway remaining.",
            "action": "Consider reducing expenses",
            "should_email": config["daily_digest"]
        })
    
    # Check risk level
    if status["risk_level"] in ["HIGH", "CRITICAL"]:
        alerts_to_send.append({
            "type": "HIGH_RISK",
            "severity": status["risk_level"],
            "title": f"{status['risk_level']} Financial Risk",
            "message": f"Current risk level is {status['risk_level']}.",
            "action": "Review financial position",
            "should_email": config["instant_critical"] if status["risk_level"] == "CRITICAL" else False
        })
    
    return {
        "alerts": alerts_to_send,
        "email_enabled": config.get("email_enabled", False),
        "email_address": config.get("email_address")
    }


def generate_weekly_summary(user_id: int):
    """Generate weekly summary data for email digest."""
    status = calculate_cashflow_status(user_id)
    metrics = get_decision_metrics(user_id, days=7)
    
    return {
        "period": "Last 7 days",
        "current_balance": status.get("bank_balance", 0) if status.get("is_configured") else 0,
        "current_runway": status.get("runway_days", 0) if status.get("is_configured") else 0,
        "risk_level": status.get("risk_level", "N/A") if status.get("is_configured") else "N/A",
        "total_decisions": metrics["total_decisions"],
        "pos_created": metrics["po_created"],
        "pos_adjusted": metrics["po_reduced_to_safe"],
        "money_saved": metrics["money_saved_by_adjustments"],
        "alerts_received": metrics["alerts_viewed"] + metrics["alerts_dismissed"],
        "generated_at": datetime.utcnow().isoformat()
    }
