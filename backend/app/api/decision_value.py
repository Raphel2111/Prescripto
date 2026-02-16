"""
Decision Value Tracking for PrescriptoAI
"This Decision Saved You €X" - Contabilidad emocional positiva

Quantifies the financial value of every protective decision.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
from sqlalchemy import func, desc
from backend.app.db.database import SessionLocal
# from backend.app.db.models import DecisionValueLog, FinancialSettings # Moved inside


# ============================================
# VALUE LOGGING
# ============================================

def log_decision_value(
    user_id: int,
    decision_type: str,
    original_po_amount: float,
    final_po_amount: float,
    decision_id: int = None,
    risk_before: int = None,
    risk_after: int = None,
    sku_count: int = 0,
    supplier_name: str = None
) -> Optional[DecisionValueLog]:
    """
    Log the financial value of a protective decision.
    Only logs if cash_saved > 0.
    
    Args:
        user_id: User making the decision
        decision_type: PO_REDUCED_SAFE, PO_CANCELLED, etc.
        original_po_amount: What they were about to spend
        final_po_amount: What they actually spent
        decision_id: Link to CashflowDecision if exists
        risk_before: Risk Score before decision
        risk_after: Risk Score after decision
        sku_count: Number of SKUs affected
        supplier_name: Supplier if applicable
    
    Returns:
        Created log or None if no value saved
    """
    cash_saved = original_po_amount - final_po_amount
    
    # Only log if there's actual value saved
    if cash_saved <= 0:
        return None
    
    from backend.app.db.models import DecisionValueLog, FinancialSettings
    db = SessionLocal()
    try:
        # Calculate runway saved
        settings = db.query(FinancialSettings).filter(
            FinancialSettings.user_id == user_id
        ).first()
        
        runway_saved_days = 0
        if settings and settings.monthly_fixed_costs > 0:
            daily_cost = settings.monthly_fixed_costs / 30
            runway_saved_days = cash_saved / daily_cost
        
        # Calculate risk reduction
        risk_reduction = None
        if risk_before is not None and risk_after is not None:
            risk_reduction = risk_before - risk_after
        
        # Create log entry
        log = DecisionValueLog(
            user_id=user_id,
            decision_type=decision_type,
            decision_id=decision_id,
            original_po_amount=original_po_amount,
            final_po_amount=final_po_amount,
            cash_saved=cash_saved,
            runway_saved_days=round(runway_saved_days, 1),
            risk_before=risk_before,
            risk_after=risk_after,
            risk_reduction=risk_reduction,
            sku_count=sku_count,
            supplier_name=supplier_name
        )
        
        db.add(log)
        db.commit()
        db.refresh(log)
        
        return log
        
    except Exception as e:
        db.rollback()
        print(f"Error logging decision value: {e}")
        return None
    finally:
        db.close()


def calculate_protection_preview(
    user_id: int,
    original_amount: float,
    final_amount: float
) -> Dict:
    """
    Calculate what a decision WOULD save before confirming.
    Used in POModal to show preview.
    
    Returns:
        {
            "cash_saved": 3240,
            "runway_saved_days": 4.2,
            "risk_reduction": 12,
            "message": "This decision protects €3,240"
        }
    """
    from backend.app.api.intelligence import calculate_decision_impact
    
    cash_saved = original_amount - final_amount
    
    if cash_saved <= 0:
        return {
            "cash_saved": 0,
            "runway_saved_days": 0,
            "risk_reduction": 0,
            "message": "No additional protection from this change"
        }
    
    from backend.app.db.models import FinancialSettings
    db = SessionLocal()
    try:
        # Calculate runway impact
        settings = db.query(FinancialSettings).filter(
            FinancialSettings.user_id == user_id
        ).first()
        
        runway_saved_days = 0
        if settings and settings.monthly_fixed_costs > 0:
            daily_cost = settings.monthly_fixed_costs / 30
            runway_saved_days = cash_saved / daily_cost
        
        # Get risk impact
        impact = calculate_decision_impact(user_id, original_amount)
        impact_reduced = calculate_decision_impact(user_id, final_amount)
        
        risk_reduction = 0
        if impact.get("after") and impact_reduced.get("after"):
            risk_reduction = impact_reduced["after"]["score"] - impact["after"]["score"]
        
        return {
            "cash_saved": round(cash_saved, 2),
            "runway_saved_days": round(runway_saved_days, 1),
            "risk_reduction": risk_reduction,
            "message": f"This decision protects €{cash_saved:,.0f}"
        }
        
    finally:
        db.close()


# ============================================
# HISTORY & SUMMARY
# ============================================

def get_value_history(user_id: int, days: int = 90) -> List[Dict]:
    """Get all value-saving decisions for a user."""
    from backend.app.db.models import DecisionValueLog
    db = SessionLocal()
    try:
        since = datetime.utcnow() - timedelta(days=days)
        
        logs = db.query(DecisionValueLog).filter(
            DecisionValueLog.user_id == user_id,
            DecisionValueLog.created_at >= since
        ).order_by(desc(DecisionValueLog.created_at)).all()
        
        return [
            {
                "id": log.id,
                "date": log.created_at.isoformat(),
                "decision_type": log.decision_type,
                "original_amount": log.original_po_amount,
                "final_amount": log.final_po_amount,
                "cash_saved": log.cash_saved,
                "runway_saved_days": log.runway_saved_days,
                "risk_reduction": log.risk_reduction,
                "sku_count": log.sku_count,
                "supplier": log.supplier_name
            }
            for log in logs
        ]
        
    finally:
        db.close()


def get_value_summary(user_id: int, days: int = 90) -> Dict:
    """
    Get aggregated value metrics.
    
    Returns:
        {
            "total_cash_protected": 12450,
            "total_runway_protected": 42.3,
            "decision_count": 15,
            "avg_per_decision": 830,
            "this_week": 1200,
            "best_decision": {...}
        }
    """
    from backend.app.db.models import DecisionValueLog
    db = SessionLocal()
    try:
        since = datetime.utcnow() - timedelta(days=days)
        week_ago = datetime.utcnow() - timedelta(days=7)
        
        # All-time stats
        logs = db.query(DecisionValueLog).filter(
            DecisionValueLog.user_id == user_id,
            DecisionValueLog.created_at >= since
        ).all()
        
        if not logs:
            return {
                "has_data": False,
                "total_cash_protected": 0,
                "total_runway_protected": 0,
                "decision_count": 0,
                "avg_per_decision": 0,
                "this_week": 0,
                "best_decision": None
            }
        
        total_cash = sum(log.cash_saved for log in logs)
        total_runway = sum(log.runway_saved_days or 0 for log in logs)
        count = len(logs)
        
        # This week's savings
        week_logs = [log for log in logs if log.created_at >= week_ago]
        week_cash = sum(log.cash_saved for log in week_logs)
        
        # Best single decision
        best_log = max(logs, key=lambda x: x.cash_saved)
        
        # By decision type
        by_type = {}
        for log in logs:
            if log.decision_type not in by_type:
                by_type[log.decision_type] = {"count": 0, "saved": 0}
            by_type[log.decision_type]["count"] += 1
            by_type[log.decision_type]["saved"] += log.cash_saved
        
        return {
            "has_data": True,
            "total_cash_protected": round(total_cash, 2),
            "total_runway_protected": round(total_runway, 1),
            "decision_count": count,
            "avg_per_decision": round(total_cash / count, 2) if count > 0 else 0,
            "this_week": round(week_cash, 2),
            "best_decision": {
                "cash_saved": best_log.cash_saved,
                "date": best_log.created_at.isoformat(),
                "type": best_log.decision_type
            },
            "by_type": by_type
        }
        
    finally:
        db.close()


def get_recent_value(user_id: int) -> Dict:
    """
    Get the most recent value-saving decision.
    Used for toast notifications after decisions.
    """
    from backend.app.db.models import DecisionValueLog
    db = SessionLocal()
    try:
        log = db.query(DecisionValueLog).filter(
            DecisionValueLog.user_id == user_id
        ).order_by(desc(DecisionValueLog.created_at)).first()
        
        if not log:
            return None
        
        return {
            "cash_saved": log.cash_saved,
            "runway_saved_days": log.runway_saved_days,
            "risk_reduction": log.risk_reduction,
            "decision_type": log.decision_type,
            "created_at": log.created_at.isoformat()
        }
        
    finally:
        db.close()


# ============================================
# HOOK FOR DECISION TRACKING
# ============================================

def hook_on_decision(
    user_id: int,
    decision_type: str,
    original_amount: float,
    final_amount: float,
    **kwargs
) -> Optional[Dict]:
    """
    Hook to be called when a financial decision is made.
    Automatically logs value if applicable.
    
    Returns the saved value info or None if no value saved.
    """
    valid_types = ["PO_REDUCED_SAFE", "PO_CANCELLED", "PO_DEFERRED"]
    
    if decision_type not in valid_types:
        return None
    
    # Get risk scores for before/after
    from backend.app.api.intelligence import calculate_risk_score
    
    # Estimate risk before (with original amount)
    # Note: We use the current score as "before" since decision already happened
    risk_data = calculate_risk_score(user_id, pending_po_cost=0)
    risk_after = risk_data.get("score")
    
    # Estimate what risk would have been
    risk_original = calculate_risk_score(user_id, pending_po_cost=original_amount)
    risk_before = risk_original.get("score")
    
    log = log_decision_value(
        user_id=user_id,
        decision_type=decision_type,
        original_po_amount=original_amount,
        final_po_amount=final_amount,
        risk_before=risk_before,
        risk_after=risk_after,
        **kwargs
    )
    
    if log:
        return {
            "logged": True,
            "cash_saved": log.cash_saved,
            "runway_saved_days": log.runway_saved_days,
            "risk_reduction": log.risk_reduction,
            "message": f"💰 This decision protected €{log.cash_saved:,.0f}"
        }
    
    return None
