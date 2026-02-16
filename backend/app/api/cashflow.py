"""
Cashflow Intelligence Module
============================
Core calculations for financial awareness in inventory decisions.

MVP: Manual inputs (no bank integration)
"""
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.app.db.database import SessionLocal
# from backend.app.db.models import Product, Sale, Inventory, FinancialSettings # Moved inside


# ============================================
# CONSTANTS
# ============================================
SAFETY_MULTIPLIER = 1.5  # 45 days runway as safety buffer
DAYS_IN_MONTH = 30


# ============================================
# CORE CALCULATIONS
# ============================================

def get_financial_settings(user_id: int):
    """Get or create financial settings for user."""
    from backend.app.db.models import FinancialSettings
    db = SessionLocal()
    try:
        settings = db.query(FinancialSettings).filter(
            FinancialSettings.user_id == user_id
        ).first()
        
        if not settings:
            # Return defaults
            return {
                "bank_balance": 0.0,
                "monthly_fixed_costs": 0.0,
                "average_margin": 35.0,
                "logistics_cost_per_unit": 2.5,
                "updated_at": None,
                "is_configured": False
            }
        
        return {
            "bank_balance": settings.bank_balance,
            "monthly_fixed_costs": settings.monthly_fixed_costs,
            "average_margin": settings.average_margin,
            "logistics_cost_per_unit": settings.logistics_cost_per_unit,
            "updated_at": settings.updated_at.isoformat() if settings.updated_at else None,
            "is_configured": True
        }
    finally:
        db.close()


def save_financial_settings(user_id: int, settings_data: dict):
    """Save or update financial settings for user."""
    from backend.app.db.models import FinancialSettings
    db = SessionLocal()
    try:
        settings = db.query(FinancialSettings).filter(
            FinancialSettings.user_id == user_id
        ).first()
        
        if not settings:
            settings = FinancialSettings(user_id=user_id)
            db.add(settings)
        
        settings.bank_balance = settings_data.get("bank_balance", 0)
        settings.monthly_fixed_costs = settings_data.get("monthly_fixed_costs", 0)
        settings.average_margin = settings_data.get("average_margin", 35)
        settings.logistics_cost_per_unit = settings_data.get("logistics_cost_per_unit", 2.5)
        settings.updated_at = datetime.utcnow()
        
        db.commit()
        return {"status": "saved", "updated_at": settings.updated_at.isoformat()}
    except Exception as e:
        db.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        db.close()


def get_daily_revenue():
    """Calculate average daily revenue from last 30 days."""
    from backend.app.db.models import Sale
    db = SessionLocal()
    try:
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        total_revenue = db.query(func.sum(Sale.revenue)).filter(
            Sale.date >= thirty_days_ago
        ).scalar() or 0
        
        return total_revenue / 30.0
    finally:
        db.close()


def calculate_cashflow_status(user_id: int):
    """
    Main function: Calculate complete cashflow status.
    Returns all KPIs for dashboard and alerts.
    """
    settings = get_financial_settings(user_id)
    
    if not settings["is_configured"]:
        return {
            "is_configured": False,
            "message": "Please configure your financial settings first."
        }
    
    bank_balance = settings["bank_balance"]
    monthly_costs = settings["monthly_fixed_costs"]
    margin_pct = settings["average_margin"] / 100.0
    
    # Daily calculations
    daily_costs = monthly_costs / DAYS_IN_MONTH
    daily_revenue = get_daily_revenue()
    daily_profit = daily_revenue * margin_pct
    net_daily_flow = daily_profit - daily_costs
    
    # KPI 1: Days of Cash (worst case - no sales)
    days_of_cash = bank_balance / daily_costs if daily_costs > 0 else 999
    
    # KPI 2: Runway (with current sales rate)
    if net_daily_flow >= 0:
        runway_days = 999  # Profitable - infinite runway
    else:
        runway_days = bank_balance / abs(net_daily_flow)
        
    # CFO FIX 1: Survival Mode
    # If cash is less than 1 month of fixed costs, prioritize cash-on-hand exhaustion
    if bank_balance < monthly_costs and monthly_costs > 0:
        runway_days = days_of_cash
        risk_override = "CRITICAL"
    else:
        risk_override = None
    
    # KPI 3: Maximum Safe Purchase
    safety_buffer = monthly_costs * SAFETY_MULTIPLIER
    max_safe_purchase = max(0, bank_balance - safety_buffer)
    
    # KPI 4: Risk Level
    risk_level, risk_color = calculate_risk_level(runway_days)
    if risk_override:
        risk_level = risk_override
        risk_color = "red"
    
    # KPI 5: Capital Trapped in Inventory
    capital_trapped = calculate_capital_trapped()
    
    return {
        "is_configured": True,
        "bank_balance": round(bank_balance, 2),
        "daily_costs": round(daily_costs, 2),
        "daily_revenue": round(daily_revenue, 2),
        "daily_profit": round(daily_profit, 2),
        "net_daily_flow": round(net_daily_flow, 2),
        "days_of_cash": round(days_of_cash, 1),
        "runway_days": round(min(runway_days, 999), 1),
        "max_safe_purchase": round(max_safe_purchase, 2),
        "risk_level": risk_level,
        "risk_color": risk_color,
        "capital_trapped": round(capital_trapped, 2),
        "updated_at": settings["updated_at"]
    }


def calculate_risk_level(runway_days: float) -> tuple:
    """Determine risk level from runway days."""
    if runway_days > 60:
        return "LOW", "green"
    elif runway_days > 30:
        return "MEDIUM", "yellow"
    elif runway_days > 14:
        return "HIGH", "orange"
    else:
        return "CRITICAL", "red"


def calculate_capital_trapped():
    """Calculate total value trapped in current inventory."""
    from backend.app.db.models import Inventory, Product
    db = SessionLocal()
    try:
        total = db.query(
            func.sum(Inventory.stock_level * Product.cost)
        ).join(Product).scalar() or 0
        return total
    finally:
        db.close()


def calculate_purchase_impact(user_id: int, order_cost: float):
    """
    Calculate the financial impact of a specific purchase.
    Used for PO modals and recommendation cards.
    """
    status = calculate_cashflow_status(user_id)
    
    if not status["is_configured"]:
        return {
            "is_configured": False,
            "message": "Configure financial settings first."
        }
    
    bank_balance = status["bank_balance"]
    daily_costs = status["daily_costs"]
    net_daily_flow = status["net_daily_flow"]
    
    # After purchase
    balance_after = bank_balance - order_cost
    
    # New runway calculation
    if net_daily_flow >= 0:
        new_runway = 999
    else:
        new_runway = balance_after / abs(net_daily_flow) if balance_after > 0 else 0
    
    # RISK ASSESSMENT & RECOMMENDATION
    max_safe = status["max_safe_purchase"]
    is_safe = order_cost <= max_safe
    
    # CFO FIX 2: Risk Consistency
    # If not safe, risk cannot be LOW or MEDIUM
    risk_level, risk_color = calculate_risk_level(new_runway)
    
    # Override for survival mode in impact
    monthly_costs = status.get("daily_costs", 0) * 30
    if balance_after < monthly_costs:
        risk_level = "CRITICAL"
        risk_color = "red"
    elif not is_safe and risk_level in ["LOW", "MEDIUM"]:
        risk_level = "HIGH"
        risk_color = "orange"
    
    if not is_safe:
        safe_qty_ratio = max_safe / order_cost if order_cost > 0 else 0
        recommendation = f"Reduce order to {safe_qty_ratio:.0%} for safe purchase"
    else:
        recommendation = "Order is within safe limits"
    
    return {
        "order_cost": round(order_cost, 2),
        "balance_before": round(bank_balance, 2),
        "balance_after": round(balance_after, 2),
        "balance_change_pct": round((balance_after - bank_balance) / bank_balance * 100, 1) if bank_balance > 0 else 0,
        "runway_after": round(min(new_runway, 999), 1),
        "risk_level": risk_level,
        "risk_color": risk_color,
        "max_safe_purchase": round(max_safe, 2),
        "is_safe": is_safe,
        "recommendation": recommendation
    }


def get_cashflow_projection(user_id: int, days: int = 30):
    """
    Project cashflow over next N days.
    Returns data for chart visualization.
    """
    status = calculate_cashflow_status(user_id)
    
    if not status["is_configured"]:
        return {"is_configured": False}
    
    balance = status["bank_balance"]
    net_daily = status["net_daily_flow"]
    safety_line = status["max_safe_purchase"]
    
    projection = []
    for day in range(days + 1):
        date = datetime.utcnow() + timedelta(days=day)
        projected_balance = balance + (net_daily * day)
        
        projection.append({
            "day": day,
            "date": date.strftime("%b %d"),
            "balance": round(max(0, projected_balance), 2),
            "is_below_safety": projected_balance < safety_line
        })
    
    # Find breakeven point (if burning cash)
    breakeven_day = None
    if net_daily < 0:
        breakeven_day = int(balance / abs(net_daily))
    
    return {
        "is_configured": True,
        "projection": projection,
        "safety_line": round(safety_line, 2),
        "breakeven_day": breakeven_day,
        "trend": "growing" if net_daily > 0 else "declining" if net_daily < 0 else "stable"
    }
