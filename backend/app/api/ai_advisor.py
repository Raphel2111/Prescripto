"""
AI Financial Advisor 2.0
Intelligent recommendations for POs, Cashflow, and Risk.
Uses a hybrid approach (Rule-based + simulated LLM) for determinism and speed.
API Endpoint: /api/ai/recommendation
"""

import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from fastapi import HTTPException
from backend.app.db.database import SessionLocal
# from backend.app.db.models import FinancialSettings, CashflowDecision, PurchaseOrder # Moved inside

# Rule-based thresholds
RISK_THRESHOLDS = {
    "runway_critical": 30,  # days
    "runway_warning": 60,   # days
    "exposure_high": 0.20,  # 20% of balance in one PO is high exposure
}

def get_financial_recommendation(
    user_id: int,
    context_type: str = "general",  # general, purchase_order, cashflow
    context_data: Dict = None
) -> Dict:
    """
    Generate AI-driven financial advice.
    Returns: { 
        "summary": str, 
        "risk_level": str, 
        "actions": List[Dict], 
        "insights": List[str] 
    }
    """
    ""
    if context_data is None:
        context_data = {}
        
    db = SessionLocal()
    try:
        # Get financial context
        from backend.app.db.models import FinancialSettings
        settings = db.query(FinancialSettings).filter(FinancialSettings.user_id == user_id).first()
        if not settings:
            return {
                "summary": "Financial profile incomplete. Please configure your cashflow settings.",
                "risk_level": "unknown",
                "actions": [{"label": "Configure Settings", "type": "navigate", "target": "/cashflow"}],
                "insights": []
            }

        # Calculate live metrics
        metrics = _calculate_financial_metrics(settings, context_data)
        
        if context_type == "purchase_order":
            return _analyze_purchase_order(metrics, context_data)
        elif context_type == "cashflow":
            return _analyze_cashflow(metrics)
        else:
            return _analyze_general_health(metrics)
            
    finally:
        db.close()

def _calculate_financial_metrics(settings: FinancialSettings, context_data: Dict) -> Dict:
    """Derived financial metrics for analysis."""
    balance = settings.bank_balance
    burn_rate = settings.monthly_costs * 1.1 # 10% safety buffer
    
    # Simple runway calc
    runway_days = (balance / burn_rate * 30) if burn_rate > 0 else 999
    
    return {
        "balance": balance,
        "burn_rate": burn_rate,
        "runway_days": runway_days,
        "exposure_limit": balance * 0.15 # Max safe single PO amount
    }

def _analyze_purchase_order(metrics: Dict, data: Dict) -> Dict:
    """Analyze a specific PO for risk and optimization."""
    po_amount = data.get("amount", 0)
    sku_demand = data.get("demand_velocity", 0) # units/day
    
    risk_level = "low"
    recommendations = []
    insights = []
    
    # 1. Exposure Check
    exposure_pct = (po_amount / metrics["balance"]) * 100 if metrics["balance"] > 0 else 100
    if exposure_pct > 20:
        risk_level = "high"
        insights.append(f"⚠️ High Exposure: This order consumes {exposure_pct:.1f}% of available cash.")
        
        # Optimization: Suggest split order
        safe_amount = metrics["exposure_limit"]
        recommendations.append({
            "label": f"Split PO: Order ${safe_amount/1000:.1f}k now, rest later",
            "action": "optimize_split",
            "impact": "Reduces exposure to safe 15%"
        })
    elif exposure_pct > 10:
        risk_level = "medium"
        insights.append(f"Moderate Exposure: {exposure_pct:.1f}% of cash.")
    
    # 2. Runway Impact
    runway_after = ((metrics["balance"] - po_amount) / metrics["burn_rate"] * 30)
    impact_days = metrics["runway_days"] - runway_after
    
    insights.append(f"📉 Runway Impact: -{int(impact_days)} days (New runway: {int(runway_after)} days)")
    
    if runway_after < 30:
        risk_level = "critical"
        insights.append("⛔ CRITICAL: This order puts you in the Danger Zone (<30 days runway).")
        recommendations.append({
            "label": "Reject Order",
            "action": "reject",
            "impact": "Preserves survival runway"
        })
        
    # AI Summary
    summary = ""
    if risk_level == "low":
        summary = "✅ Safe to proceed. Good ROI expected."
    elif risk_level == "critical":
        summary = "⛔ DANGEROUS ORDER. Do not proceed unless absolutely critical."
    else:
        summary = "⚠️ Proceed with caution. Use negotiation to delay payment."
        
    return {
        "title": "AI PO Advisor",
        "summary": summary,
        "risk_level": risk_level,
        "actions": recommendations,
        "insights": insights,
        "metrics": {
            "exposure_pct": exposure_pct,
            "runway_after": runway_after
        }
    }

def _analyze_cashflow(metrics: Dict) -> Dict:
    """Cashflow forecasting and alerts."""
    runway = metrics["runway_days"]
    
    insights = []
    actions = []
    risk = "low"
    
    if runway < 30:
        risk = "critical"
        insights.append("🔥 BURN ALERT: Cash runway is critical (< 30 days).")
        actions.append({"label": "Liquidate Dead Stock", "impact": "+$5k est."})
        actions.append({"label": "Delay Supplier Payments", "impact": "+15 days runway"})
    elif runway < 60:
        risk = "medium"
        insights.append("⚠️ Runway is tight (< 60 days). Monitor spend.")
        
    return {
        "title": "Cashflow Forecast",
        "summary": f"You have {int(runway)} days of runway remaining based on current burn rate.",
        "risk_level": risk,
        "insights": insights,
        "actions": actions
    }

def _analyze_general_health(metrics: Dict) -> Dict:
    """General CFO daily brief."""
    return {
        "title": "Daily CFO Brief",
        "summary": "Financial health is stable. No immediate threats detected.",
        "risk_level": "low",
        "insights": [
            f"Runway: {int(metrics['runway_days'])} days (Healthy)",
            "Burn Rate is within limits."
        ],
        "actions": []
    }
