"""
Badges & Achievements System for PrescriptoAI
Positive reinforcement based on real financial decisions.

"Not empty gamification - reinforcement of correct financial decisions."
"""

from datetime import datetime, timedelta
from typing import List, Dict, Optional
from backend.app.db.database import SessionLocal
# from backend.app.db.models import (
#     User, Badge, DecisionValueLog, FinancialHealthSnapshot, 
#     UserPlan, CashflowSettings
# ) # Moved inside


# ============================================
# BADGE DEFINITIONS
# ============================================

BADGE_DEFINITIONS = {
    "safe_starter": {
        "name": "Safe Starter",
        "icon": "🟢",
        "description": "Use 'Reduce to Safe' on your first PO",
        "levels": [
            {"min": 1, "name": "Starter", "description": "First safe reduction"},
            {"min": 5, "name": "Cautious", "description": "5 safe reductions"},
            {"min": 20, "name": "Protector", "description": "20 safe reductions"},
            {"min": 50, "name": "Guardian", "description": "50 safe reductions"},
            {"min": 100, "name": "Safety Master", "description": "100 safe reductions"}
        ],
        "metric": "safe_reductions"
    },
    "smart_saver": {
        "name": "Smart Saver",
        "icon": "💰",
        "description": "Protect cash through smart decisions",
        "levels": [
            {"min": 1000, "name": "Saver", "description": "€1,000 protected"},
            {"min": 5000, "name": "Smart Saver", "description": "€5,000 protected"},
            {"min": 20000, "name": "Cash Guardian", "description": "€20,000 protected"},
            {"min": 50000, "name": "Treasury Pro", "description": "€50,000 protected"},
            {"min": 100000, "name": "Cash King", "description": "€100,000 protected"}
        ],
        "metric": "total_cash_saved"
    },
    "risk_dodger": {
        "name": "Risk Dodger",
        "icon": "🛡️",
        "description": "Avoid high-risk decisions",
        "levels": [
            {"min": 7, "name": "Cautious", "description": "7 days without high risk"},
            {"min": 30, "name": "Risk Aware", "description": "30 days without high risk"},
            {"min": 90, "name": "Risk Master", "description": "90 days without high risk"},
            {"min": 180, "name": "Risk Legend", "description": "180 days without high risk"},
            {"min": 365, "name": "Untouchable", "description": "1 year without high risk"}
        ],
        "metric": "days_without_high_risk"
    },
    "cash_king": {
        "name": "Cash King",
        "icon": "👑",
        "description": "Maintain healthy runway",
        "levels": [
            {"min": 30, "name": "Stable", "description": "30+ days runway"},
            {"min": 60, "name": "Comfortable", "description": "60+ days runway"},
            {"min": 90, "name": "Secure", "description": "90+ days runway"},
            {"min": 180, "name": "Wealthy", "description": "180+ days runway"},
            {"min": 365, "name": "Royalty", "description": "365+ days runway"}
        ],
        "metric": "runway_days"
    },
    "forecast_pro": {
        "name": "Forecast Pro",
        "icon": "📊",
        "description": "Maintain accurate forecasts",
        "levels": [
            {"min": 70, "name": "Forecaster", "description": "70% accuracy"},
            {"min": 80, "name": "Analyst", "description": "80% accuracy"},
            {"min": 85, "name": "Pro", "description": "85% accuracy"},
            {"min": 90, "name": "Expert", "description": "90% accuracy"},
            {"min": 95, "name": "Oracle", "description": "95% accuracy"}
        ],
        "metric": "forecast_accuracy"
    },
    "decision_master": {
        "name": "Decision Master",
        "icon": "🎯",
        "description": "Make impactful decisions",
        "levels": [
            {"min": 10, "name": "Decider", "description": "10 decisions"},
            {"min": 50, "name": "Analyst", "description": "50 decisions"},
            {"min": 100, "name": "Strategist", "description": "100 decisions"},
            {"min": 250, "name": "Master", "description": "250 decisions"},
            {"min": 500, "name": "Grandmaster", "description": "500 decisions"}
        ],
        "metric": "total_decisions"
    }
}


# ============================================
# BADGE CHECKING LOGIC
# ============================================

def get_user_metrics(user_id: int) -> Dict:
    """Calculate all metrics needed for badge evaluation."""
    from backend.app.db.models import DecisionValueLog, CashflowSettings
    db = SessionLocal()
    try:
        # Calculate Total Cash Saved correctly
        from sqlalchemy import func
        total_cash_saved = db.query(func.sum(DecisionValueLog.cash_saved)).filter(
            DecisionValueLog.user_id == user_id
        ).scalar() or 0
        
        # Count safe reductions
        safe_reductions = db.query(DecisionValueLog).filter(
            DecisionValueLog.user_id == user_id,
            DecisionValueLog.decision_type.in_(["PO_REDUCED_SAFE", "PO_CANCELLED"])
        ).count()
        
        # Total decisions
        total_decisions = db.query(DecisionValueLog).filter(
            DecisionValueLog.user_id == user_id
        ).count()
        
        # Current runway days
        settings = db.query(CashflowSettings).filter(
            CashflowSettings.user_id == user_id
        ).first()
        runway_days = 0
        if settings and settings.monthly_fixed_costs > 0:
            daily_cost = settings.monthly_fixed_costs / 30
            runway_days = settings.bank_balance / daily_cost if daily_cost > 0 else 0
        
        # Days without high risk (simplified - check recent decisions)
        days_without_high_risk = 30  # Default, would need more complex tracking
        
        # Forecast accuracy (placeholder - would need actual vs predicted comparison)
        forecast_accuracy = 75  # Default placeholder
        
        return {
            "total_cash_saved": total_cash_saved,
            "safe_reductions": safe_reductions,
            "total_decisions": total_decisions,
            "runway_days": runway_days,
            "days_without_high_risk": days_without_high_risk,
            "forecast_accuracy": forecast_accuracy
        }
        
    finally:
        db.close()


def calculate_badge_level(metric_value: float, badge_type: str) -> int:
    """Calculate which level a user has achieved for a badge."""
    definition = BADGE_DEFINITIONS.get(badge_type)
    if not definition:
        return 0
    
    levels = definition.get("levels", [])
    achieved_level = 0
    
    for i, level in enumerate(levels):
        if metric_value >= level["min"]:
            achieved_level = i + 1
    
    return achieved_level


def check_and_award_badges(user_id: int) -> List[Dict]:
    """
    Check all badge conditions and award/upgrade as needed.
    Returns list of newly awarded or upgraded badges.
    """
    from backend.app.db.models import Badge
    db = SessionLocal()
    try:
        metrics = get_user_metrics(user_id)
        newly_awarded = []
        
        for badge_type, definition in BADGE_DEFINITIONS.items():
            metric_name = definition.get("metric")
            metric_value = metrics.get(metric_name, 0)
            
            # Calculate level
            new_level = calculate_badge_level(metric_value, badge_type)
            
            if new_level == 0:
                continue
            
            # Check if badge exists
            existing = db.query(Badge).filter(
                Badge.user_id == user_id,
                Badge.badge_type == badge_type
            ).first()
            
            if existing:
                # Check for upgrade
                if new_level > existing.level:
                    existing.level = new_level
                    existing.last_upgraded_at = datetime.utcnow()
                    existing.value_snapshot = metric_value
                    existing.times_achieved += 1
                    
                    newly_awarded.append({
                        "type": badge_type,
                        "action": "upgraded",
                        "level": new_level,
                        "name": definition["name"],
                        "icon": definition["icon"],
                        "level_name": definition["levels"][new_level - 1]["name"],
                        "value": metric_value
                    })
                
                # Update progress to next level
                if new_level < len(definition["levels"]):
                    next_level_min = definition["levels"][new_level]["min"]
                    current_level_min = definition["levels"][new_level - 1]["min"]
                    progress = ((metric_value - current_level_min) / 
                               (next_level_min - current_level_min)) * 100
                    existing.progress = min(progress, 99)
                else:
                    existing.progress = 100
                    
            else:
                # New badge!
                badge = Badge(
                    user_id=user_id,
                    badge_type=badge_type,
                    level=new_level,
                    value_snapshot=metric_value,
                    progress=0
                )
                db.add(badge)
                
                newly_awarded.append({
                    "type": badge_type,
                    "action": "unlocked",
                    "level": new_level,
                    "name": definition["name"],
                    "icon": definition["icon"],
                    "level_name": definition["levels"][new_level - 1]["name"],
                    "value": metric_value
                })
        
        db.commit()
        return newly_awarded
        
    finally:
        db.close()


# ============================================
# API FUNCTIONS
# ============================================

def get_user_badges(user_id: int) -> Dict:
    """Get all badges for a user, including locked ones."""
    from backend.app.db.models import Badge
    db = SessionLocal()
    try:
        # Get earned badges
        earned = db.query(Badge).filter(Badge.user_id == user_id).all()
        earned_map = {b.badge_type: b for b in earned}
        
        metrics = get_user_metrics(user_id)
        
        badges = []
        for badge_type, definition in BADGE_DEFINITIONS.items():
            badge_data = earned_map.get(badge_type)
            metric_value = metrics.get(definition.get("metric"), 0)
            
            if badge_data:
                # Earned badge
                level_info = definition["levels"][badge_data.level - 1]
                next_level = None
                if badge_data.level < len(definition["levels"]):
                    next_level = definition["levels"][badge_data.level]
                
                badges.append({
                    "type": badge_type,
                    "name": definition["name"],
                    "icon": definition["icon"],
                    "description": definition["description"],
                    "unlocked": True,
                    "level": badge_data.level,
                    "level_name": level_info["name"],
                    "level_description": level_info["description"],
                    "progress": badge_data.progress,
                    "value_snapshot": badge_data.value_snapshot,
                    "unlocked_at": badge_data.unlocked_at.isoformat() if badge_data.unlocked_at else None,
                    "next_level": next_level,
                    "current_value": metric_value
                })
            else:
                # Locked badge
                first_level = definition["levels"][0]
                badges.append({
                    "type": badge_type,
                    "name": definition["name"],
                    "icon": definition["icon"],
                    "description": definition["description"],
                    "unlocked": False,
                    "level": 0,
                    "level_name": None,
                    "progress": (metric_value / first_level["min"]) * 100 if first_level["min"] > 0 else 0,
                    "next_level": first_level,
                    "current_value": metric_value
                })
        
        # Calculate stats
        total_unlocked = len([b for b in badges if b["unlocked"]])
        total_possible = len(BADGE_DEFINITIONS)
        max_possible_levels = sum(len(d["levels"]) for d in BADGE_DEFINITIONS.values())
        current_level_sum = sum(b["level"] for b in badges)
        
        return {
            "badges": badges,
            "stats": {
                "unlocked": total_unlocked,
                "total": total_possible,
                "completion_percent": (total_unlocked / total_possible) * 100 if total_possible > 0 else 0,
                "level_sum": current_level_sum,
                "max_level_sum": max_possible_levels
            }
        }
        
    finally:
        db.close()


def get_available_badges() -> List[Dict]:
    """Get all badge definitions (for documentation/display)."""
    return [
        {
            "type": badge_type,
            "name": definition["name"],
            "icon": definition["icon"],
            "description": definition["description"],
            "levels": definition["levels"],
            "metric": definition["metric"]
        }
        for badge_type, definition in BADGE_DEFINITIONS.items()
    ]


def trigger_badge_check(user_id: int) -> Dict:
    """Manual trigger for badge checking (for testing/debugging)."""
    newly_awarded = check_and_award_badges(user_id)
    return {
        "checked": True,
        "newly_awarded": newly_awarded,
        "count": len(newly_awarded)
    }
