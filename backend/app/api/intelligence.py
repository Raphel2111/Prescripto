"""
Financial Intelligence Module for PrescriptoAI
Risk Score (0-100) - Neutral Mode

The financial nervous system of inventory decisions.
"""

import math
from datetime import datetime
from typing import Dict, Optional
from backend.app.db.database import SessionLocal
# from backend.app.db.models import FinancialSettings, User # Moved inside or unused


# ============================================
# SCORE CONFIGURATION
# ============================================

class ScoreConfig:
    """
    Neutral mode configuration for stable, informative scoring.
    Not conservative (would penalize growth), not aggressive (would hide risk).
    """
    
    # Subscore weights (must sum to 1.0)
    WEIGHT_LIQUIDITY = 0.30         # How much cash relative to costs
    WEIGHT_RUNWAY = 0.35            # How many days of runway
    WEIGHT_PURCHASE_PRESSURE = 0.20  # How much of safe purchase is used
    WEIGHT_INVENTORY_EXPOSURE = 0.15 # Capital trapped in inventory
    
    # Liquidity Score parameters
    # Optimal: 4+ months of costs in bank = 100
    LIQUIDITY_MONTHS_OPTIMAL = 4.0
    LIQUIDITY_MONTHS_MINIMUM = 0.5   # Below this = 0
    
    # Runway Score parameters
    # Optimal: 90+ days = 100
    RUNWAY_DAYS_OPTIMAL = 90
    RUNWAY_DAYS_CRITICAL = 7         # Below this = 0
    
    # Purchase Pressure Score parameters
    # 0% usage of max safe = 100, 100%+ = 0
    PRESSURE_SAFE_THRESHOLD = 1.0    # At 100% = critical
    
    # Inventory Exposure Score parameters
    # 0% of balance trapped = 100, 80%+ = 0
    EXPOSURE_OPTIMAL = 0.0
    EXPOSURE_CRITICAL = 0.8
    
    # Smoothing factor for stability (0-1)
    # Higher = more stable, slower to react
    SMOOTHING_FACTOR = 0.3


# ============================================
# SUBSCORE CALCULATIONS
# ============================================

def calculate_liquidity_score(bank_balance: float, monthly_fixed_costs: float) -> float:
    """
    Liquidity Score: How much cash buffer relative to monthly costs.
    
    Formula: score = min(100, (months_of_runway / optimal_months) * 100)
    
    - 0 months = 0
    - 4+ months = 100
    - Linear interpolation between
    """
    if monthly_fixed_costs <= 0:
        return 100.0  # No costs = perfect liquidity
    
    months_of_runway = bank_balance / monthly_fixed_costs
    
    if months_of_runway <= ScoreConfig.LIQUIDITY_MONTHS_MINIMUM:
        return 0.0
    
    # Sigmoid-like curve for smoother transitions
    normalized = (months_of_runway - ScoreConfig.LIQUIDITY_MONTHS_MINIMUM) / \
                 (ScoreConfig.LIQUIDITY_MONTHS_OPTIMAL - ScoreConfig.LIQUIDITY_MONTHS_MINIMUM)
    
    score = min(100.0, normalized * 100.0)
    return round(score, 1)


def calculate_runway_score(runway_days: int) -> float:
    """
    Runway Score: How many days of operational runway.
    
    Formula: score = min(100, ((days - critical) / (optimal - critical)) * 100)
    
    - 7 days or less = 0
    - 90+ days = 100
    - Logarithmic curve for realistic perception
    """
    if runway_days <= ScoreConfig.RUNWAY_DAYS_CRITICAL:
        return 0.0
    
    if runway_days >= ScoreConfig.RUNWAY_DAYS_OPTIMAL:
        return 100.0
    
    # Logarithmic scale: first 30 days matter more than 60-90
    # log(runway) normalized to 0-100
    log_min = math.log(ScoreConfig.RUNWAY_DAYS_CRITICAL + 1)
    log_max = math.log(ScoreConfig.RUNWAY_DAYS_OPTIMAL)
    log_current = math.log(runway_days)
    
    normalized = (log_current - log_min) / (log_max - log_min)
    score = min(100.0, max(0.0, normalized * 100.0))
    
    return round(score, 1)


def calculate_purchase_pressure_score(
    pending_po_cost: float, 
    max_safe_purchase: float
) -> float:
    """
    Purchase Pressure Score: How close current/pending POs are to max safe.
    
    Formula: score = max(0, (1 - usage_ratio) * 100)
    
    - 0% of max safe used = 100
    - 100% of max safe used = 0
    - Over 100% = 0 (capped)
    """
    if max_safe_purchase <= 0:
        return 0.0 if pending_po_cost > 0 else 100.0
    
    usage_ratio = pending_po_cost / max_safe_purchase
    
    if usage_ratio >= ScoreConfig.PRESSURE_SAFE_THRESHOLD:
        return 0.0
    
    # Inverse linear: less pressure = higher score
    score = (1.0 - usage_ratio) * 100.0
    return round(max(0.0, score), 1)


def calculate_inventory_exposure_score(
    capital_trapped: float, 
    bank_balance: float
) -> float:
    """
    Inventory Exposure Score: How much capital is trapped in inventory.
    
    Formula: score = max(0, (1 - trap_ratio / critical_ratio) * 100)
    
    - 0% trapped = 100
    - 80%+ trapped = 0
    - Linear interpolation
    """
    if bank_balance <= 0:
        return 0.0 if capital_trapped > 0 else 50.0  # Neutral if both zero
    
    trap_ratio = capital_trapped / bank_balance
    
    if trap_ratio >= ScoreConfig.EXPOSURE_CRITICAL:
        return 0.0
    
    # Inverse: less exposure = higher score
    normalized = 1.0 - (trap_ratio / ScoreConfig.EXPOSURE_CRITICAL)
    score = normalized * 100.0
    
    return round(max(0.0, score), 1)


# ============================================
# MAIN RISK SCORE CALCULATION
# ============================================

def calculate_risk_score(user_id: int, pending_po_cost: float = 0) -> Dict:
    """
    Calculate the comprehensive Financial Risk Score.
    
    Returns:
        {
            "score": 72,
            "level": "HEALTHY",
            "color": "green",
            "emoji": "🟢",
            "breakdown": {
                "liquidity": {"score": 85, "weight": 0.30},
                "runway": {"score": 68, "weight": 0.35},
                "purchase_pressure": {"score": 55, "weight": 0.20},
                "inventory_exposure": {"score": 70, "weight": 0.15}
            },
            "interpretation": "Your financial health is good...",
            "timestamp": "2026-01-28T23:18:00Z"
        }
    """
    from backend.app.api.cashflow import calculate_cashflow_status
    
    # Get current cashflow data
    status = calculate_cashflow_status(user_id)
    
    if not status.get("is_configured"):
        return {
            "score": None,
            "level": "NOT_CONFIGURED",
            "color": "gray",
            "emoji": "⚪",
            "breakdown": None,
            "interpretation": "Configure financial settings to see your Risk Score.",
            "timestamp": datetime.utcnow().isoformat()
        }
    
    # Extract values
    bank_balance = status.get("bank_balance", 0)
    monthly_costs = status.get("monthly_fixed_costs", 0)
    runway_days = status.get("runway_days", 0)
    max_safe = status.get("max_safe_purchase", 0)
    capital_trapped = status.get("capital_trapped", 0)
    
    # Calculate subscores
    liquidity = calculate_liquidity_score(bank_balance, monthly_costs)
    runway = calculate_runway_score(runway_days)
    pressure = calculate_purchase_pressure_score(pending_po_cost, max_safe)
    exposure = calculate_inventory_exposure_score(capital_trapped, bank_balance)
    
    # Weighted average
    raw_score = (
        liquidity * ScoreConfig.WEIGHT_LIQUIDITY +
        runway * ScoreConfig.WEIGHT_RUNWAY +
        pressure * ScoreConfig.WEIGHT_PURCHASE_PRESSURE +
        exposure * ScoreConfig.WEIGHT_INVENTORY_EXPOSURE
    )
    
    # Round to nearest integer for stability
    score = round(raw_score)
    
    # Determine level
    level, color, emoji = get_risk_level(score)
    
    return {
        "score": score,
        "level": level,
        "color": color,
        "emoji": emoji,
        "breakdown": {
            "liquidity": {
                "score": liquidity,
                "weight": ScoreConfig.WEIGHT_LIQUIDITY,
                "weighted": round(liquidity * ScoreConfig.WEIGHT_LIQUIDITY, 1)
            },
            "runway": {
                "score": runway,
                "weight": ScoreConfig.WEIGHT_RUNWAY,
                "weighted": round(runway * ScoreConfig.WEIGHT_RUNWAY, 1)
            },
            "purchase_pressure": {
                "score": pressure,
                "weight": ScoreConfig.WEIGHT_PURCHASE_PRESSURE,
                "weighted": round(pressure * ScoreConfig.WEIGHT_PURCHASE_PRESSURE, 1)
            },
            "inventory_exposure": {
                "score": exposure,
                "weight": ScoreConfig.WEIGHT_INVENTORY_EXPOSURE,
                "weighted": round(exposure * ScoreConfig.WEIGHT_INVENTORY_EXPOSURE, 1)
            }
        },
        "interpretation": get_interpretation(score, level, liquidity, runway, pressure, exposure),
        "timestamp": datetime.utcnow().isoformat()
    }


def get_risk_level(score: int) -> tuple:
    """
    Map score to risk level, color, and emoji.
    
    | Score Range | Level | Color | Emoji |
    |-------------|-------|-------|-------|
    | 0-20 | CRITICAL | red | 🔴 |
    | 21-40 | HIGH_RISK | orange | 🟠 |
    | 41-60 | MEDIUM | yellow | 🟡 |
    | 61-80 | HEALTHY | green | 🟢 |
    | 81-100 | EXCELLENT | blue | 🔵 |
    """
    if score <= 20:
        return ("CRITICAL", "red", "🔴")
    elif score <= 40:
        return ("HIGH_RISK", "orange", "🟠")
    elif score <= 60:
        return ("MEDIUM", "yellow", "🟡")
    elif score <= 80:
        return ("HEALTHY", "green", "🟢")
    else:
        return ("EXCELLENT", "blue", "🔵")


def get_interpretation(
    score: int, 
    level: str, 
    liquidity: float, 
    runway: float, 
    pressure: float, 
    exposure: float
) -> str:
    """Generate human-readable interpretation of the score."""
    
    # Find weakest subscore
    subscores = {
        "liquidity": liquidity,
        "runway": runway,
        "purchase pressure": pressure,
        "inventory exposure": exposure
    }
    weakest = min(subscores, key=subscores.get)
    weakest_value = subscores[weakest]
    
    # Base interpretation
    if level == "CRITICAL":
        base = "Immediate action required. Your cash position is critical."
    elif level == "HIGH_RISK":
        base = "Caution advised. Multiple financial indicators are stressed."
    elif level == "MEDIUM":
        base = "Financial health is moderate. Room for improvement exists."
    elif level == "HEALTHY":
        base = "Good financial position. You can operate comfortably."
    else:  # EXCELLENT
        base = "Excellent financial health. Strong position for growth."
    
    # Add specific recommendation based on weakest area
    if weakest_value < 50:
        if weakest == "liquidity":
            tip = "Focus on improving cash reserves relative to monthly costs."
        elif weakest == "runway":
            tip = "Consider extending your operational runway beyond 30 days."
        elif weakest == "purchase pressure":
            tip = "Reduce pending purchase orders to stay within safe limits."
        else:
            tip = "Consider reducing capital tied up in slow-moving inventory."
        
        return f"{base} {tip}"
    
    return base


# ============================================
# PO IMPACT SIMULATION
# ============================================

def calculate_decision_impact(user_id: int, po_cost: float) -> Dict:
    """
    Calculate how a specific PO affects the Risk Score.
    Used in POModal to show "Decision Risk Impact".
    
    Returns before/after comparison.
    """
    # Current score (no pending PO)
    before = calculate_risk_score(user_id, pending_po_cost=0)
    
    # Score after this PO
    after = calculate_risk_score(user_id, pending_po_cost=po_cost)
    
    if before["score"] is None or after["score"] is None:
        return {
            "before": before,
            "after": after,
            "impact": 0,
            "severity": "unknown"
        }
    
    impact = after["score"] - before["score"]
    
    # Determine severity of impact
    if impact >= 0:
        severity = "positive"
    elif impact >= -10:
        severity = "minor"
    elif impact >= -20:
        severity = "moderate"
    else:
        severity = "severe"
    
    return {
        "before": before,
        "after": after,
        "impact": impact,
        "severity": severity,
        "impact_text": f"{'+' if impact >= 0 else ''}{impact} points"
    }


# ============================================
# SCORE SMOOTHING (for stability)
# ============================================

_previous_scores = {}  # In-memory cache for smoothing

def get_smoothed_score(user_id: int, new_score: int) -> int:
    """
    Apply exponential smoothing to prevent violent score jumps.
    
    smoothed = α * new + (1-α) * previous
    
    Where α = SMOOTHING_FACTOR (0.3 = slow, stable)
    """
    global _previous_scores
    
    if user_id not in _previous_scores:
        _previous_scores[user_id] = new_score
        return new_score
    
    previous = _previous_scores[user_id]
    alpha = ScoreConfig.SMOOTHING_FACTOR
    
    smoothed = round(alpha * new_score + (1 - alpha) * previous)
    _previous_scores[user_id] = smoothed
    
    return smoothed
