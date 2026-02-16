"""
A/B Testing Engine
Optimize engagement and conversion through experimentation.

"Datos claros sobre qué variante genera más engagement.
Optimización continua de alertas, emails y dashboards."
"""

import os
import json
import random
from datetime import datetime
from typing import Dict, List, Optional
from fastapi import HTTPException
from sqlalchemy import func
from backend.app.db.database import SessionLocal
# from backend.app.db.models import (
#     User, Tenant, ABTest, ABTestAssignment, ABTestResult
# ) # Moved inside


# ============================================
# EXPERIMENT MANAGEMENT
# ============================================

def create_ab_test(
    name: str,
    slug: str,
    variant_a_config: Dict,
    variant_b_config: Dict,
    traffic_allocation: int = 50,
    target_metric: str = "conversion_rate",
    tenant_id: int = None,
    description: str = None
) -> Dict:
    """Create a new A/B test."""
    from backend.app.db.models import ABTest
    db = SessionLocal()
    try:
        # Check slug uniqueness
        existing = db.query(ABTest).filter(ABTest.slug == slug).first()
        if existing:
            raise HTTPException(status_code=400, detail="Experiment slug already exists")
            
        test = ABTest(
            name=name,
            slug=slug,
            description=description,
            variant_a_config=json.dumps(variant_a_config),
            variant_b_config=json.dumps(variant_b_config),
            traffic_allocation=traffic_allocation,
            target_metric=target_metric,
            tenant_id=tenant_id
        )
        
        db.add(test)
        db.commit()
        db.refresh(test)
        
        return {
            "id": test.id,
            "slug": test.slug,
            "status": "created"
        }
    finally:
        db.close()


def get_active_tests(tenant_id: int = None) -> List[Dict]:
    """List active A/B tests."""
    from backend.app.db.models import ABTest
    db = SessionLocal()
    try:
        query = db.query(ABTest).filter(ABTest.is_active == True)
        
        if tenant_id:
            query = query.filter(
                (ABTest.tenant_id == tenant_id) | 
                (ABTest.tenant_id == None)
            )
            
        tests = query.all()
        
        return [{
            "id": t.id,
            "name": t.name,
            "slug": t.slug,
            "variant_a": json.loads(t.variant_a_config) if t.variant_a_config else {},
            "variant_b": json.loads(t.variant_b_config) if t.variant_b_config else {},
            "traffic_allocation": t.traffic_allocation,
            "start_date": t.start_date.isoformat() if t.start_date else None
        } for t in tests]
        
    finally:
        db.close()


# ============================================
# ASSIGNMENT ENGINE
# ============================================

def assign_variant(user_id: int, abtest_id: int = None, slug: str = None) -> Dict:
    """
    Assign a user to a variant (A or B).
    Deterministic assignment based on user_id ensures consistency.
    """
    from backend.app.db.models import ABTest, ABTestAssignment
    db = SessionLocal()
    try:
        # Get test by ID or Slug
        if abtest_id:
            test = db.query(ABTest).filter(ABTest.id == abtest_id).first()
        elif slug:
            test = db.query(ABTest).filter(ABTest.slug == slug).first()
        else:
            raise HTTPException(status_code=400, detail="Test ID or Slug required")
            
        if not test or not test.is_active:
            # Default to Variant A if test invalid/inactive
            return {"variant": "A", "config": {}}
            
        # Check existing assignment
        assignment = db.query(ABTestAssignment).filter(
            ABTestAssignment.user_id == user_id,
            ABTestAssignment.abtest_id == test.id
        ).first()
        
        if assignment:
            variant = assignment.variant
        else:
            # Random assignment based on traffic allocation
            # Use hash of (user_id + test_slug) for deterministic random
            seed = f"{user_id}:{test.slug}"
            hash_val = hash(seed) % 100
            
            variant = "B" if hash_val < test.traffic_allocation else "A"
            
            new_assign = ABTestAssignment(
                user_id=user_id,
                abtest_id=test.id,
                variant=variant
            )
            db.add(new_assign)
            db.commit()
        
        # Return config
        config_a = json.loads(test.variant_a_config) if test.variant_a_config else {}
        config_b = json.loads(test.variant_b_config) if test.variant_b_config else {}
        
        return {
            "variant": variant,
            "config": config_b if variant == "B" else config_a,
            "test_id": test.id
        }
        
    finally:
        db.close()


# ============================================
# TRACKING & RESULTS
# ============================================

def track_metric(user_id: int, abtest_id: int, metric_type: str, value: float = 1.0) -> Dict:
    """
    Track a conversion/engagement metric for a user in a test.
    """
    from backend.app.db.models import ABTestAssignment, ABTestResult
    db = SessionLocal()
    try:
        # Verify assignment
        assignment = db.query(ABTestAssignment).filter(
            ABTestAssignment.user_id == user_id,
            ABTestAssignment.abtest_id == abtest_id
        ).first()
        
        if not assignment:
            # Can't track if not assigned (or auto-assign now?)
            # For now, require prior assignment
            return {"status": "ignored", "reason": "not_assigned"}
            
        result = ABTestResult(
            user_id=user_id,
            abtest_id=abtest_id,
            variant=assignment.variant,
            metric_type=metric_type,
            value=value
        )
        
        db.add(result)
        db.commit()
        
        return {"status": "tracked", "variant": assignment.variant}
        
    finally:
        db.close()


def get_results(abtest_id: int) -> Dict:
    """
    Compute aggregated results for an A/B test.
    """
    from backend.app.db.models import ABTest, ABTestAssignment, ABTestResult
    db = SessionLocal()
    try:
        test = db.query(ABTest).filter(ABTest.id == abtest_id).first()
        if not test:
            raise HTTPException(status_code=404, detail="Test not found")
        
        # Count assignments
        users_a = db.query(ABTestAssignment).filter(
            ABTestAssignment.abtest_id == abtest_id,
            ABTestAssignment.variant == "A"
        ).count()
        
        users_b = db.query(ABTestAssignment).filter(
            ABTestAssignment.abtest_id == abtest_id,
            ABTestAssignment.variant == "B"
        ).count()
        
        # Aggregate metrics
        # Group by variant + metric_type
        raw_results = db.query(
            ABTestResult.variant,
            ABTestResult.metric_type,
            func.count(ABTestResult.id),  # Count events
            func.sum(ABTestResult.value)  # Sum value (e.g. revenue)
        ).filter(
            ABTestResult.abtest_id == abtest_id
        ).group_by(
            ABTestResult.variant,
            ABTestResult.metric_type
        ).all()
        
        metrics = {"A": {}, "B": {}}
        
        for variant, metric, count, total_val in raw_results:
            metrics[variant][metric] = {
                "count": count,
                "value": total_val or 0
            }
            
        # Calculate rates
        def calc_rate(variant_metrics, user_count):
            if user_count == 0: return {}
            rates = {}
            for m, data in variant_metrics.items():
                rates[f"{m}_rate"] = round(data["count"] / user_count * 100, 2)
            return rates
            
        return {
            "test_id": test.id,
            "name": test.name,
            "status": "active" if test.is_active else "completed",
            "participants": {
                "A": users_a,
                "B": users_b,
                "total": users_a + users_b
            },
            "metrics": {
                "A": {**metrics["A"], **calc_rate(metrics["A"], users_a)},
                "B": {**metrics["B"], **calc_rate(metrics["B"], users_b)}
            },
            "winner": _determine_winner(metrics, users_a, users_b, test.target_metric)
        }
        
    finally:
        db.close()


def _determine_winner(metrics, users_a, users_b, target_metric):
    """Simple winner determination based on target metric rate."""
    if not target_metric: return None
    
    # Extract base metric name (e.g. 'click_rate' -> 'clicked')
    base_metric = target_metric.replace("_rate", "")
    if base_metric.endswith("ed"): pass # e.g. clicked
    elif base_metric == "conversion": base_metric = "converted"
    
    # Fallback logic
    metric_key = base_metric
    
    data_a = metrics["A"].get(metric_key, {"count": 0})
    data_b = metrics["B"].get(metric_key, {"count": 0})
    
    rate_a = (data_a["count"] / users_a) if users_a > 0 else 0
    rate_b = (data_b["count"] / users_b) if users_b > 0 else 0
    
    if rate_b > rate_a * 1.05: # 5% lift threshold
        return "B"
    elif rate_a > rate_b * 1.05:
        return "A"
    else:
        return "Inconclusive"
