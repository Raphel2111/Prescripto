"""
Anomaly Detection Engine (Sprint 18)
Identifies outliers and irregularities in financial/inventory data.
Uses Z-score statistical method for robust, dependency-free detection.
"""

import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from backend.app.db.database import SessionLocal
# from backend.app.db.models import Anomaly, FinancialSettings, CashflowDecision, User # Moved inside

def detect_anomalies(user_id: int, tenant_id: int = None) -> List[Dict]:
    """
    Run full anomaly detection suite for a user.
    """
    anomalies = []
    
    # 1. Cashflow Anomalies
    cashflow_anomalies = _detect_cashflow_anomalies(user_id, tenant_id)
    anomalies.extend(cashflow_anomalies)
    
    # 2. Inventory/PO Anomalies
    po_anomalies = _detect_po_anomalies(user_id, tenant_id)
    anomalies.extend(po_anomalies)
    
    # Persist detection results
    if anomalies:
        _persist_anomalies(anomalies, user_id, tenant_id)
        
    return anomalies

def _detect_cashflow_anomalies(user_id: int, tenant_id: int) -> List[Dict]:
    """
    Detect statistical outliers in cash balance or burn rate.
    """
    from backend.app.db.models import FinancialSettings
    db = SessionLocal()
    anomalies = []
    
    try:
        settings = db.query(FinancialSettings).filter(
            FinancialSettings.user_id == user_id
        ).first()
        
        if not settings:
            return []
            
        # Mock historical data for now (in real app, query historical snapshots)
        # Assuming we have a way to get history, otherwise basic heuristic
        
        # Heuristic 1: Sudden burn rate spike
        # If monthly costs > 50% of revenue (simplified check)
        roi_threshold = 0.5
        if settings.monthly_costs > (settings.bank_balance * 0.2): # Very high burn relative to cash
             anomalies.append({
                "domain": "cashflow",
                "category": "imbalance",
                "severity": "high",
                "description": "Burn rate is dangerously high relative to cash balance.",
                "metric_name": "burn_ratio",
                "metric_value": settings.monthly_costs / settings.bank_balance,
                "expected_value": 0.1,
                "score": 0.85
             })
             
        return anomalies
    finally:
        db.close()

def _detect_po_anomalies(user_id: int, tenant_id: int) -> List[Dict]:
    """
    Detect outlier Purchase Orders using Z-score.
    (Uses CashflowDecision as proxy for POs in MVP)
    """
    from backend.app.db.models import CashflowDecision
    db = SessionLocal()
    anomalies = []
    
    try:
        # Get last 50 POs
        pos = db.query(CashflowDecision).filter(
            CashflowDecision.user_id == user_id,
            CashflowDecision.decision_type == 'PO_CREATED'
        ).order_by(CashflowDecision.created_at.desc()).limit(50).all()
        
        if len(pos) < 5:
            return [] # Not enough data
            
        # Calculate stats for Total Cost
        amounts = [po.order_cost for po in pos]
        mean = sum(amounts) / len(amounts)
        variance = sum([((x - mean) ** 2) for x in amounts]) / len(amounts)
        std_dev = math.sqrt(variance)
        
        if std_dev == 0:
            return []

        # Check the latest PO for anomaly
        latest_po = pos[0]
        # Skip if already resolved (not really possible here unless we join anomalies, but let's just check raw score)
        
        z_score = (latest_po.order_cost - mean) / std_dev
        
        if abs(z_score) > 3: # 3 Sigma event
            anomalies.append({
                "domain": "procurement",
                "category": "outlier",
                "severity": "critical" if z_score > 4 else "high",
                "description": f"Abnormal PO Amount: ${latest_po.order_cost:,.2f} (Z-Score: {z_score:.2f})",
                "metric_name": "po_amount",
                "metric_value": float(latest_po.order_cost),
                "expected_value": mean,
                "score": float(z_score)
            })
            
        return anomalies
    finally:
        db.close()

def _persist_anomalies(data_list: List[Dict], user_id: int, tenant_id: int):
    """Save detected anomalies to DB, avoiding duplicates."""
    from backend.app.db.models import Anomaly
    db = SessionLocal()
    try:
        for item in data_list:
            # Check for recent duplicate (same day)
            yesterday = datetime.utcnow() - timedelta(days=1)
            exists = db.query(Anomaly).filter(
                Anomaly.user_id == user_id,
                Anomaly.domain == item["domain"],
                Anomaly.metric_name == item["metric_name"],
                Anomaly.created_at > yesterday,
                Anomaly.is_resolved == False
            ).first()
            
            if not exists:
                anomaly = Anomaly(
                    user_id=user_id,
                    tenant_id=tenant_id,
                    **item
                )
                db.add(anomaly)
        db.commit()
    except Exception as e:
        print(f"Anomaly persistence error: {e}")
    finally:
        db.close()

def get_recent_anomalies(user_id: int, limit: int = 10) -> List[Dict]:
    """Fetch active anomalies for UI."""
    from backend.app.db.models import Anomaly
    db = SessionLocal()
    try:
        anomalies = db.query(Anomaly).filter(
            Anomaly.user_id == user_id,
            Anomaly.is_resolved == False
        ).order_by(Anomaly.severity.desc(), Anomaly.created_at.desc()).limit(limit).all()
        
        return [{
            "id": a.id,
            "domain": a.domain,
            "category": a.category,
            "severity": a.severity,
            "description": a.description,
            "score": a.score,
            "created_at": a.created_at.isoformat()
        } for a in anomalies]
    finally:
        db.close()

def resolve_anomaly(anomaly_id: int, resolution_type: str, user_id: int):
    """Mark anomaly as resolved."""
    from backend.app.db.models import Anomaly
    db = SessionLocal()
    try:
        anomaly = db.query(Anomaly).filter(Anomaly.id == anomaly_id).first()
        if anomaly:
            anomaly.is_resolved = True
            anomaly.resolution_type = resolution_type
            anomaly.resolved_at = datetime.utcnow()
            anomaly.resolved_by = user_id
            db.commit()
            return True
        return False
    finally:
        db.close()
