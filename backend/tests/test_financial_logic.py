import pytest
import math
from backend.app.api.cashflow import calculate_risk_level
from backend.app.api.intelligence import (
    calculate_liquidity_score, 
    calculate_runway_score, 
    calculate_purchase_pressure_score,
    calculate_inventory_exposure_score
)

def test_calculate_risk_level():
    """Test mapping of runway days to risk levels."""
    assert calculate_risk_level(90) == ("LOW", "green")
    assert calculate_risk_level(45) == ("MEDIUM", "yellow")
    assert calculate_risk_level(20) == ("HIGH", "orange")
    assert calculate_risk_level(7) == ("CRITICAL", "red")
    assert calculate_risk_level(0) == ("CRITICAL", "red")

def test_liquidity_score():
    """Test liquidity score based on bank balance vs fixed costs."""
    # 4 months of costs = 100
    assert calculate_liquidity_score(4000, 1000) == 100.0
    # 2 months of costs = ~42.9 (based on 0.5 min and 4.0 optimal)
    # (2.0 - 0.5) / (4.0 - 0.5) * 100 = 1.5 / 3.5 * 100 = 42.857...
    assert 42.8 <= calculate_liquidity_score(2000, 1000) <= 42.9
    # 0.5 months of costs = 0
    assert calculate_liquidity_score(500, 1000) == 0.0
    # No costs = 100
    assert calculate_liquidity_score(1000, 0) == 100.0

def test_runway_score():
    """Test runway score with logarithmic scale."""
    # 90+ days = 100
    assert calculate_runway_score(100) == 100.0
    # 7 days or less = 0
    assert calculate_runway_score(7) == 0.0
    # 30 days = significant but not perfect
    score_30 = calculate_runway_score(30)
    assert 0 < score_30 < 100
    # 60 days should be better than 30
    assert calculate_runway_score(60) > score_30

def test_purchase_pressure_score():
    """Test purchase pressure (Pending PO vs Max Safe)."""
    # 0% usage = 100
    assert calculate_purchase_pressure_score(0, 5000) == 100.0
    # 50% usage = 50
    assert calculate_purchase_pressure_score(2500, 5000) == 50.0
    # 100% usage = 0
    assert calculate_purchase_pressure_score(5000, 5000) == 0.0
    # Over 100% usage = 0
    assert calculate_purchase_pressure_score(6000, 5000) == 0.0
    # Max safe is 0 but we want to buy = 0
    assert calculate_purchase_pressure_score(10, 0) == 0.0

def test_inventory_exposure_score():
    """Test how much capital trapped affects the score."""
    # 0% trapped = 100
    assert calculate_inventory_exposure_score(0, 10000) == 100.0
    # 40% trapped (half of critical 80%) = 50
    assert calculate_inventory_exposure_score(4000, 10000) == 50.0
    # 80%+ trapped = 0
    assert calculate_inventory_exposure_score(8000, 10000) == 0.0
    assert calculate_inventory_exposure_score(9000, 10000) == 0.0
