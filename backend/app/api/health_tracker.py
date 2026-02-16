"""
Health Score Historical Tracker for PrescriptoAI
Daily snapshots, trends, and stability metrics

The "cardiac monitor" of business health.
"""

import math
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from sqlalchemy import func, desc
from backend.app.db.database import SessionLocal
# from backend.app.db.models import FinancialHealthSnapshot, User # Moved inside


# ============================================
# SNAPSHOT CREATION
# ============================================

def save_health_snapshot(
    user_id: int, 
    trigger_event: str = "DAILY"
) -> Optional[FinancialHealthSnapshot]:
    """
    Save a snapshot of the current financial health.
    
    Args:
        user_id: User to snapshot
        trigger_event: What triggered this (DAILY, PO_CREATED, PO_REDUCED_SAFE, PO_RISK_ACCEPTED)
    
    Returns:
        Created snapshot or None if failed
    """
    from backend.app.api.intelligence import calculate_risk_score
    from backend.app.api.cashflow import calculate_cashflow_status
    from backend.app.db.models import FinancialHealthSnapshot
    
    db = SessionLocal()
    try:
        # Get current risk score
        risk_data = calculate_risk_score(user_id)
        
        if risk_data.get("score") is None:
            return None  # Not configured
        
        # Get raw cashflow data
        status = calculate_cashflow_status(user_id)
        
        # Create snapshot
        snapshot = FinancialHealthSnapshot(
            user_id=user_id,
            score=risk_data["score"],
            liquidity=int(risk_data["breakdown"]["liquidity"]["score"]),
            runway=int(risk_data["breakdown"]["runway"]["score"]),
            pressure=int(risk_data["breakdown"]["purchase_pressure"]["score"]),
            exposure=int(risk_data["breakdown"]["inventory_exposure"]["score"]),
            bank_balance=status.get("bank_balance"),
            runway_days=status.get("runway_days"),
            trigger_event=trigger_event
        )
        
        db.add(snapshot)
        db.commit()
        db.refresh(snapshot)
        
        return snapshot
        
    except Exception as e:
        db.rollback()
        print(f"Error saving health snapshot: {e}")
        return None
    finally:
        db.close()


def save_snapshot_on_event(user_id: int, event_type: str):
    """Save snapshot when important financial event occurs."""
    valid_events = ["PO_CREATED", "PO_REDUCED_SAFE", "PO_RISK_ACCEPTED"]
    if event_type in valid_events:
        return save_health_snapshot(user_id, trigger_event=event_type)
    return None


# ============================================
# HISTORY RETRIEVAL
# ============================================

def get_health_history(user_id: int, days: int = 90) -> List[Dict]:
    """
    Get health score timeline for the last N days.
    Returns one entry per day (uses first daily snapshot or latest event).
    """
    from backend.app.db.models import FinancialHealthSnapshot
    db = SessionLocal()
    try:
        since = datetime.utcnow() - timedelta(days=days)
        
        snapshots = db.query(FinancialHealthSnapshot).filter(
            FinancialHealthSnapshot.user_id == user_id,
            FinancialHealthSnapshot.created_at >= since
        ).order_by(FinancialHealthSnapshot.created_at.asc()).all()
        
        # Group by date, take latest per day
        daily_scores = {}
        for snap in snapshots:
            date_key = snap.created_at.strftime("%Y-%m-%d")
            daily_scores[date_key] = {
                "date": date_key,
                "score": snap.score,
                "liquidity": snap.liquidity,
                "runway": snap.runway,
                "pressure": snap.pressure,
                "exposure": snap.exposure,
                "bank_balance": snap.bank_balance,
                "runway_days": snap.runway_days,
                "trigger": snap.trigger_event
            }
        
        return list(daily_scores.values())
        
    finally:
        db.close()


def get_health_events(user_id: int, days: int = 30) -> List[Dict]:
    """Get all health events (not just daily) for detailed view."""
    from backend.app.db.models import FinancialHealthSnapshot
    db = SessionLocal()
    try:
        since = datetime.utcnow() - timedelta(days=days)
        
        snapshots = db.query(FinancialHealthSnapshot).filter(
            FinancialHealthSnapshot.user_id == user_id,
            FinancialHealthSnapshot.created_at >= since
        ).order_by(FinancialHealthSnapshot.created_at.desc()).all()
        
        return [
            {
                "id": snap.id,
                "date": snap.created_at.isoformat(),
                "score": snap.score,
                "trigger": snap.trigger_event,
                "bank_balance": snap.bank_balance,
                "runway_days": snap.runway_days
            }
            for snap in snapshots
        ]
        
    finally:
        db.close()


# ============================================
# TREND ANALYSIS
# ============================================

def calculate_trend(user_id: int, days: int = 14) -> Dict:
    """
    Calculate health score trend over last N days.
    
    Returns:
        {
            "direction": "improving" | "stable" | "declining",
            "slope": float,  # change per day
            "confidence": float  # 0-1
        }
    """
    history = get_health_history(user_id, days=days)
    
    if len(history) < 3:
        return {
            "direction": "stable",
            "slope": 0,
            "confidence": 0,
            "message": "Insufficient data"
        }
    
    # Simple linear regression
    scores = [h["score"] for h in history]
    n = len(scores)
    
    # x = day index (0, 1, 2, ...)
    x_mean = (n - 1) / 2
    y_mean = sum(scores) / n
    
    # Calculate slope
    numerator = sum((i - x_mean) * (scores[i] - y_mean) for i in range(n))
    denominator = sum((i - x_mean) ** 2 for i in range(n))
    
    if denominator == 0:
        slope = 0
    else:
        slope = numerator / denominator
    
    # Calculate R-squared for confidence
    y_pred = [y_mean + slope * (i - x_mean) for i in range(n)]
    ss_res = sum((scores[i] - y_pred[i]) ** 2 for i in range(n))
    ss_tot = sum((scores[i] - y_mean) ** 2 for i in range(n))
    
    r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
    confidence = max(0, min(1, r_squared))
    
    # Determine direction
    if slope > 0.2:
        direction = "improving"
        message = f"Score improving by {slope:.1f} points/day"
    elif slope < -0.2:
        direction = "declining"
        message = f"Score declining by {abs(slope):.1f} points/day"
    else:
        direction = "stable"
        message = "Score is stable"
    
    return {
        "direction": direction,
        "slope": round(slope, 2),
        "confidence": round(confidence, 2),
        "message": message,
        "data_points": n
    }


# ============================================
# SUMMARY METRICS
# ============================================

def get_health_summary(user_id: int, days: int = 90) -> Dict:
    """
    Get comprehensive health summary with key metrics.
    """
    history = get_health_history(user_id, days=days)
    
    if not history:
        return {
            "has_data": False,
            "message": "No health data available"
        }
    
    scores = [h["score"] for h in history]
    
    # Basic stats
    min_score = min(scores)
    max_score = max(scores)
    avg_score = sum(scores) / len(scores)
    
    # Find best and worst dates
    best_entry = max(history, key=lambda x: x["score"])
    worst_entry = min(history, key=lambda x: x["score"])
    
    # Stability Index: 100 - std_dev(last_30_days)
    recent_scores = scores[-30:] if len(scores) >= 30 else scores
    if len(recent_scores) >= 2:
        std_dev = statistics.stdev(recent_scores)
        stability = max(0, 100 - std_dev)
    else:
        std_dev = 0
        stability = 100
    
    # Volatility (normalized standard deviation)
    volatility = (std_dev / avg_score * 100) if avg_score > 0 else 0
    
    # 7-day trend
    trend_7d = calculate_trend(user_id, days=7)
    
    # 14-day trend
    trend_14d = calculate_trend(user_id, days=14)
    
    # Current score (latest)
    current_score = scores[-1] if scores else 0
    
    # Score change from start
    score_change = current_score - scores[0] if len(scores) > 1 else 0
    
    return {
        "has_data": True,
        "current_score": current_score,
        "data_points": len(history),
        "period_days": days,
        
        # Stats
        "min_score": min_score,
        "max_score": max_score,
        "avg_score": round(avg_score, 1),
        "std_dev": round(std_dev, 1),
        
        # Best/Worst
        "best_ever": {
            "score": best_entry["score"],
            "date": best_entry["date"]
        },
        "worst_moment": {
            "score": worst_entry["score"],
            "date": worst_entry["date"]
        },
        
        # Stability
        "stability_index": round(stability, 1),
        "volatility_pct": round(volatility, 1),
        
        # Trends
        "trend_7d": trend_7d,
        "trend_14d": trend_14d,
        
        # Change
        "score_change": score_change,
        "score_change_pct": round((score_change / scores[0] * 100), 1) if scores[0] > 0 else 0
    }


# ============================================
# SPARKLINE DATA (for Dashboard)
# ============================================

def get_health_sparkline(user_id: int, days: int = 30) -> Dict:
    """
    Get minimal data for dashboard sparkline widget.
    """
    history = get_health_history(user_id, days=days)
    
    if not history:
        return {
            "scores": [],
            "current": None,
            "trend": "stable"
        }
    
    scores = [h["score"] for h in history]
    trend = calculate_trend(user_id, days=14)
    
    return {
        "scores": scores,
        "current": scores[-1] if scores else None,
        "min": min(scores),
        "max": max(scores),
        "trend": trend["direction"]
    }


# ============================================
# SCHEDULER JOB
# ============================================

def daily_health_snapshot_job():
    """
    Scheduler job: Save daily health snapshot for all active users.
    Should run at midnight (00:00) or configured time.
    """
    from backend.app.db.models import User, FinancialSettings
    
    db = SessionLocal()
    try:
        # Get all users with configured cashflow
        configured_users = db.query(FinancialSettings.user_id).filter(
            FinancialSettings.bank_balance > 0
        ).all()
        
        snapshots_created = 0
        for (user_id,) in configured_users:
            try:
                snapshot = save_health_snapshot(user_id, trigger_event="DAILY")
                if snapshot:
                    snapshots_created += 1
            except Exception as e:
                print(f"Error creating snapshot for user {user_id}: {e}")
        
        print(f"[HEALTH SNAPSHOT] Created {snapshots_created} daily snapshots")
        return {"created": snapshots_created}
        
    finally:
        db.close()
