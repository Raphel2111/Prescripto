
"""
Admin Analytics for PrescriptoAI
Platform-wide metrics and KPI monitoring

"Dashboard de administración no afecta UX del usuario final.
Permite medir salud global de la plataforma y efectividad del producto."
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
from fastapi import HTTPException
from sqlalchemy import func, and_
from backend.app.db.database import SessionLocal
# from backend.app.db.models import (
#     User, UserPlan, Product, CashflowSettings, FinancialHealthSnapshot,
#     Badge, BankAccount, BankTransaction, APIKey, APILog
# ) # Moved inside


# ============================================
# USER & PLAN METRICS
# ============================================

def get_user_metrics(plan_filter: str = None, days: int = 30) -> Dict:
    """
    Get user adoption and activity metrics.
    Returns: total users, by plan, active users, churn rate
    """
    from backend.app.db.models import User, UserPlan, FinancialHealthSnapshot
    db = SessionLocal()
    try:
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        # Total users
        total_users = db.query(User).count()
        
        # Users by plan
        plans_query = db.query(
            UserPlan.plan, 
            func.count(UserPlan.id)
        ).group_by(UserPlan.plan).all()
        
        users_by_plan = {plan: count for plan, count in plans_query}
        
        # Active users (logged in or made actions recently)
        # Using health snapshots as proxy for activity
        active_users = db.query(FinancialHealthSnapshot.user_id).filter(
            FinancialHealthSnapshot.date >= cutoff
        ).distinct().count()
        
        # Trial users
        trial_users = db.query(UserPlan).filter(
            UserPlan.is_trial == True,
            UserPlan.trial_ends_at >= datetime.utcnow()
        ).count()
        
        # New users this period
        new_users = db.query(User).filter(
            User.created_at >= cutoff
        ).count()
        
        # Calculate conversion rate (trial to paid)
        converted = db.query(UserPlan).filter(
            UserPlan.is_trial == False,
            UserPlan.plan.in_(['pro', 'fintech'])
        ).count()
        
        total_with_plans = db.query(UserPlan).count()
        conversion_rate = (converted / total_with_plans * 100) if total_with_plans > 0 else 0
        
        return {
            "total_users": total_users,
            "active_users": active_users,
            "new_users_period": new_users,
            "trial_users": trial_users,
            "conversion_rate": round(conversion_rate, 1),
            "by_plan": {
                "free": users_by_plan.get("free", 0),
                "pro": users_by_plan.get("pro", 0),
                "fintech": users_by_plan.get("fintech", 0)
            },
            "period_days": days
        }
        
    finally:
        db.close()


# ============================================
# API USAGE STATS
# ============================================

def get_api_usage_stats(days: int = 30) -> Dict:
    """
    Get Public API usage statistics.
    Returns: total requests, errors, top clients, rate limit hits
    """
    from backend.app.db.models import APIKey, APILog
    db = SessionLocal()
    try:
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        # Total active keys
        active_keys = db.query(APIKey).filter(APIKey.is_active == True).count()
        
        # Total requests
        total_requests = db.query(func.sum(APIKey.request_count)).scalar() or 0
        
        # Recent logs
        recent_logs = db.query(APILog).filter(
            APILog.created_at >= cutoff
        ).all()
        
        # Calculate stats from logs
        total_recent = len(recent_logs)
        errors = len([l for l in recent_logs if l.status_code >= 400])
        avg_response_time = sum(l.response_time_ms or 0 for l in recent_logs) / total_recent if total_recent > 0 else 0
        
        # Top endpoints
        endpoint_counts = {}
        for log in recent_logs:
            endpoint_counts[log.endpoint] = endpoint_counts.get(log.endpoint, 0) + 1
        
        top_endpoints = sorted(endpoint_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        
        # Top clients (by key)
        key_usage = db.query(
            APIKey.name,
            APIKey.request_count
        ).filter(
            APIKey.is_active == True
        ).order_by(APIKey.request_count.desc()).limit(5).all()
        
        return {
            "active_keys": active_keys,
            "total_requests": total_requests,
            "requests_period": total_recent,
            "errors_period": errors,
            "error_rate": round((errors / total_recent * 100) if total_recent > 0 else 0, 2),
            "avg_response_ms": round(avg_response_time, 1),
            "top_endpoints": [{"endpoint": e, "count": c} for e, c in top_endpoints],
            "top_clients": [{"name": name, "requests": count} for name, count in key_usage],
            "period_days": days
        }
        
    finally:
        db.close()


# ============================================
# FINANCIAL AGGREGATES
# ============================================

def get_financial_aggregates(days: int = 30) -> Dict:
    """
    Get aggregated financial metrics across all users.
    Returns: avg runway, avg risk, total cash saved, health distribution
    """
    from backend.app.db.models import CashflowSettings, FinancialHealthSnapshot, Product
    db = SessionLocal()
    try:
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        # Get all cashflow settings
        settings = db.query(CashflowSettings).all()
        
        if not settings:
            return {"error": "No financial data available"}
        
        # Calculate aggregates
        total_balance = sum(s.bank_balance or 0 for s in settings)
        avg_balance = total_balance / len(settings)
        
        # Calculate average runway
        runways = []
        for s in settings:
            if s.monthly_fixed_costs and s.monthly_fixed_costs > 0:
                daily_cost = s.monthly_fixed_costs / 30
                runway = (s.bank_balance or 0) / daily_cost
                runways.append(min(runway, 365))  # Cap at 1 year
        
        avg_runway = sum(runways) / len(runways) if runways else 0
        
        # Get health scores
        recent_snapshots = db.query(FinancialHealthSnapshot).filter(
            FinancialHealthSnapshot.date >= cutoff
        ).all()
        
        health_scores = [s.health_score for s in recent_snapshots if s.health_score]
        avg_health = sum(health_scores) / len(health_scores) if health_scores else 0
        
        # Health band distribution
        band_dist = {"excellent": 0, "good": 0, "fair": 0, "poor": 0, "critical": 0}
        for s in recent_snapshots:
            if s.health_band and s.health_band.lower() in band_dist:
                band_dist[s.health_band.lower()] += 1
        
        # Get user risk levels based on runway
        critical_users = len([r for r in runways if r < 30])
        at_risk_users = len([r for r in runways if 30 <= r < 60])
        
        # Calculate total cash saved (from decisions)
        # Using a simplified approach - sum of products with reduced orders
        products_with_cost = db.query(Product).filter(
            Product.cost > 0
        ).all()
        
        # Estimate savings (this would be more accurate with decision tracking)
        estimated_savings = sum(p.cost * 10 for p in products_with_cost[:10])  # Simplified
        
        return {
            "total_monitored_cash": round(total_balance, 2),
            "avg_balance": round(avg_balance, 2),
            "avg_runway_days": round(avg_runway, 1),
            "avg_health_score": round(avg_health, 1),
            "users_critical": critical_users,
            "users_at_risk": at_risk_users,
            "health_distribution": band_dist,
            "estimated_cash_saved": round(estimated_savings, 2),
            "total_users_tracked": len(settings),
            "period_days": days
        }
        
    finally:
        db.close()


# ============================================
# ALERTS & DECISIONS
# ============================================

def get_alert_metrics(days: int = 30) -> Dict:
    """
    Get metrics on alerts generated and critical decisions.
    """
    from backend.app.db.models import FinancialHealthSnapshot, BankTransaction
    db = SessionLocal()
    try:
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        # Get health snapshots with risk data
        snapshots = db.query(FinancialHealthSnapshot).filter(
            FinancialHealthSnapshot.date >= cutoff
        ).all()
        
        # Count high risk alerts
        high_risk_alerts = len([s for s in snapshots if s.health_score and s.health_score < 40])
        critical_alerts = len([s for s in snapshots if s.health_score and s.health_score < 20])
        
        # Get recent snapshots for trend
        daily_alerts = {}
        for s in snapshots:
            if s.date:
                day = s.date.strftime("%Y-%m-%d")
                if day not in daily_alerts:
                    daily_alerts[day] = {"total": 0, "high_risk": 0}
                daily_alerts[day]["total"] += 1
                if s.health_score and s.health_score < 40:
                    daily_alerts[day]["high_risk"] += 1
        
        # Get bank transaction activity as proxy for decisions
        transactions = db.query(BankTransaction).filter(
            BankTransaction.date >= cutoff
        ).count()
        
        return {
            "total_snapshots": len(snapshots),
            "high_risk_alerts": high_risk_alerts,
            "critical_alerts": critical_alerts,
            "alert_rate": round((high_risk_alerts / len(snapshots) * 100) if snapshots else 0, 1),
            "daily_breakdown": [
                {"date": d, **v} for d, v in sorted(daily_alerts.items())[-14:]
            ],
            "financial_transactions": transactions,
            "period_days": days
        }
        
    finally:
        db.close()


# ============================================
# BADGE & ENGAGEMENT METRICS
# ============================================

def get_badge_metrics() -> Dict:
    """
    Get gamification and engagement metrics.
    """
    from backend.app.db.models import Badge, User
    db = SessionLocal()
    try:
        badges = db.query(Badge).all()
        
        if not badges:
            return {"total_badges": 0, "by_type": {}, "avg_level": 0}
        
        # Count by type
        by_type = {}
        for b in badges:
            if b.badge_type not in by_type:
                by_type[b.badge_type] = {"count": 0, "total_level": 0}
            by_type[b.badge_type]["count"] += 1
            by_type[b.badge_type]["total_level"] += b.level
        
        # Calculate averages
        for badge_type in by_type:
            by_type[badge_type]["avg_level"] = round(
                by_type[badge_type]["total_level"] / by_type[badge_type]["count"], 1
            )
        
        # Users with badges
        users_with_badges = len(set(b.user_id for b in badges))
        
        # Total levels achieved
        total_levels = sum(b.level for b in badges)
        avg_level = total_levels / len(badges)
        
        # Top achievers
        user_levels = {}
        for b in badges:
            user_levels[b.user_id] = user_levels.get(b.user_id, 0) + b.level
        
        top_users = sorted(user_levels.items(), key=lambda x: x[1], reverse=True)[:5]
        
        return {
            "total_badges_unlocked": len(badges),
            "users_with_badges": users_with_badges,
            "avg_level": round(avg_level, 1),
            "total_levels_achieved": total_levels,
            "by_type": by_type,
            "top_achievers": [{"user_id": uid, "total_levels": lvl} for uid, lvl in top_users],
            "engagement_score": round(users_with_badges / max(1, db.query(User).count()) * 100, 1)
        }
        
    finally:
        db.close()


# ============================================
# ADMIN AUTH CHECK
# ============================================

def verify_admin(user_id: int) -> bool:
    """Check if user has admin privileges."""
    from backend.app.db.models import User, UserPlan
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return False
        
        # Check for admin role (simplified - could use roles table)
        # For now, check if user has fintech plan or specific email
        plan = db.query(UserPlan).filter(UserPlan.user_id == user_id).first()
        is_admin = (
            (plan and plan.plan == "fintech") or
            (user.email and user.email.endswith("@prescripto.ai")) or
            (user.email == "admin@prescripto.com")
        )
        
        return is_admin
        
    finally:
        db.close()

