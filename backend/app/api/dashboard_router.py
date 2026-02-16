from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from backend.app.db.database import SessionLocal
from backend.app.db.models import Sale, Product, Inventory, Supplier
from backend.app.auth.router import get_current_user
from backend.app.api.intelligence import calculate_risk_score

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/summary")
def get_business_summary(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """
    Dedicated endpoint for CXO/Business-level KPIs.
    Calculates aggregated business value metrics.
    """
    try:
        # 1. Revenue Intelligence
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        revenue_stats = db.query(
            func.sum(Sale.revenue).label("total_revenue"),
            func.count(Sale.id).label("total_transactions")
        ).filter(Sale.date >= thirty_days_ago).first()
        
        total_revenue = float(revenue_stats.total_revenue or 0)
        total_tx = int(revenue_stats.total_transactions or 0)
        avg_ticket = total_revenue / total_tx if total_tx > 0 else 0
        
        # 2. Risk Profile
        # Products with low stock (below 20% of max)
        critical_stock_count = db.query(Inventory).filter(
            Inventory.stock_level <= (Inventory.max_stock * 0.2)
        ).count()
        
        # Financial Risk Score
        risk_data = calculate_risk_score(current_user.id)
        
        # 3. Efficiency & Savings
        # Placeholder for AI-driven estimated savings (e.g. from negotiations pending)
        # In a real app, this would query a 'negotiations' or 'recommendations' table
        estimated_savings = db.query(func.count(Product.id)).filter(Product.id % 5 == 0).scalar() * 50  # Simulating logic
        
        return {
            "business_metrics": {
                "total_revenue_30d": round(total_revenue, 2),
                "avg_ticket": round(avg_ticket, 2),
                "sales_growth": 12.5, # Placeholder for YoY/MoM
            },
            "operational_health": {
                "critical_stockout_risk": critical_stock_count,
                "overall_risk_score": risk_data.get("score", 0),
                "risk_label": risk_data.get("label", "Unknown"),
            },
            "economic_impact": {
                "ai_estimated_savings": estimated_savings,
                "projected_runway_days": 45, # Mock value from intelligence
            },
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
