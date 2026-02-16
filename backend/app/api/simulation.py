
"""
What-If Scenario Planner - Connected to Real Database
Simulates inventory levels under stress using actual stock data.
"""
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.app.db.database import SessionLocal
# from backend.app.db.models import Product, Sale, Inventory # Moved inside


def run_what_if_scenario(
    sku: str = None,
    current_stock: int = None,
    daily_sales: float = None,
    incoming_stock: int = 500,
    lead_time: int = 20,
    delay_days: int = 0,
    surge_pct: float = 0
):
    """
    Simulates inventory levels over time given stress factors.
    Uses real data if available, otherwise uses provided defaults.
    """
    db: Session = SessionLocal()
    
    try:
        # Try to get real data if sku provided
        if sku or (current_stock is None and daily_sales is None):
            real_data = _get_real_inventory_data(db, sku)
            if real_data:
                current_stock = real_data['stock'] if current_stock is None else current_stock
                daily_sales = real_data['avg_daily_sales'] if daily_sales is None else daily_sales
                incoming_stock = real_data.get('incoming', incoming_stock)
                lead_time = real_data.get('lead_time', lead_time)
        
        # Use defaults if still not set
        current_stock = current_stock or 500
        daily_sales = daily_sales or 10
        
    finally:
        db.close()
    
    # Run the simulation
    return _simulate(current_stock, daily_sales, incoming_stock, lead_time, delay_days, surge_pct)


def _get_real_inventory_data(db: Session, sku: str = None):
    """Fetch real inventory and sales data from database."""
    from backend.app.db.models import Product, Sale, Inventory
    try:
        # Get a representative product (first with inventory, or specified by sku)
        query = db.query(Product).join(Inventory)
        
        if sku:
            query = query.filter(Product.name.ilike(f"%{sku}%"))
        
        product = query.first()
        
        if not product or not product.inventory:
            return None
        
        # Calculate average daily sales from last 30 days
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        total_sales = db.query(func.sum(Sale.qty)).filter(
            Sale.product_id == product.id,
            Sale.date >= thirty_days_ago
        ).scalar() or 0
        
        avg_daily = total_sales / 30.0
        
        # Get lead time from supplier or inventory override
        lead_time = 14  # default
        if product.inventory.lead_time_override:
            lead_time = product.inventory.lead_time_override
        elif product.supplier:
            lead_time = product.supplier.lead_time_days
        
        return {
            'product_id': product.id,
            'product_name': product.name,
            'stock': product.inventory.stock_level,
            'avg_daily_sales': max(avg_daily, 1),  # At least 1 to avoid division issues
            'lead_time': lead_time,
            'incoming': product.inventory.max_stock - product.inventory.stock_level  # Estimate
        }
        
    except Exception:
        return None


def _simulate(current_stock, daily_sales, incoming_stock, lead_time, delay_days, surge_pct):
    """Core simulation logic."""
    projection_days = 60
    dates = []
    
    baseline_stock = []
    scenario_stock = []
    
    curr_baseline = current_stock
    curr_scenario = current_stock
    
    revenue_at_risk = 0.0
    unit_price = 50.00  # Average unit price for risk calculation
    
    for day in range(1, projection_days + 1):
        date_label = (datetime.now() + timedelta(days=day)).strftime("%b %d")
        dates.append(date_label)
        
        # Deplete Stock (Sales)
        sales_base = daily_sales
        sales_scenario = daily_sales * (1 + (surge_pct / 100.0))
        
        curr_baseline -= sales_base
        curr_scenario -= sales_scenario
        
        # Check Restock
        if day == lead_time:
            curr_baseline += incoming_stock
            
        if day == (lead_time + delay_days):
            curr_scenario += incoming_stock
        
        # Handle Stockout
        if curr_baseline < 0:
            curr_baseline = 0
            
        if curr_scenario < 0:
            revenue_at_risk += (sales_scenario * unit_price)
            curr_scenario = 0
            
        baseline_stock.append(int(curr_baseline))
        scenario_stock.append(int(curr_scenario))
    
    # Generate recommendation
    stockout_days = sum(1 for s in scenario_stock if s == 0)
    baseline_stockout = sum(1 for s in baseline_stock if s == 0)
    
    if stockout_days > 0 and stockout_days > baseline_stockout:
        shortfall = stockout_days * daily_sales * (1 + surge_pct/100)
        recommendation = f"Order {int(shortfall)} units immediately via Air Freight."
    elif stockout_days > 0:
        recommendation = "Critical: Stockout imminent. Emergency restock required."
    else:
        recommendation = "Supply chain is stable under this scenario."

    return {
        "dates": dates,
        "baseline": baseline_stock,
        "scenario": scenario_stock,
        "summary": {
            "revenue_at_risk": round(revenue_at_risk, 2),
            "stockout_days": stockout_days,
            "recommendation": recommendation
        }
    }
