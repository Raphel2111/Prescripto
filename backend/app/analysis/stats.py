
from sqlalchemy import func
from backend.app.db.database import SessionLocal
# from backend.app.db.models import Sale, Product # Moved inside functions
from datetime import timedelta, datetime
import pandas as pd

def get_kpis():
    from backend.app.db.models import Sale, Product
    session = SessionLocal()
    try:
        # Total Revenue
        total_revenue = session.query(func.sum(Sale.revenue)).scalar() or 0
        
        # Total Transactions
        total_transactions = session.query(func.count(Sale.id)).scalar() or 0
        
        # Avg Ticket
        avg_ticket = total_revenue / total_transactions if total_transactions > 0 else 0
        
        # Best Selling Product
        best_seller = session.query(
            Product.name, func.sum(Sale.qty).label('total_qty')
        ).join(Sale).group_by(Product.name).order_by(func.sum(Sale.qty).desc()).first()
        
        best_selling_product = best_seller[0] if best_seller else "N/A"
        
        return {
            "total_revenue": round(total_revenue, 2),
            "avg_ticket": round(avg_ticket, 2),
            "total_transactions": total_transactions,
            "best_selling_product": best_selling_product
        }
    except Exception as e:
        print(f"Error calculating KPIs: {e}")
        return {
            "total_revenue": 0,
            "avg_ticket": 0,
            "total_transactions": 0,
            "best_selling_product": "Error"
        }
    finally:
        pass # session.close() logic handled if needed, but SessionLocal creates new each time

def get_demand_curve(simulation_factor=1.0):
    """
    Returns last 30 days of actual sales + next 7 days of forecast
    aggregated globally (sum of all products) for simplicity of the Chart.
    """
    from backend.app.db.models import Sale
    session = SessionLocal()
    data = []
    try:
        # 1. Historical Data
        # Find latest date in DB to anchor the chart, otherwise use today
        max_date = session.query(func.max(Sale.date)).scalar()
        if not max_date:
            end_date = datetime.utcnow().date()
        else:
            # Ensure we treat it as date object
            end_date = max_date if isinstance(max_date, datetime) else max_date
            
        start_date = end_date - timedelta(days=30)
        
        history = session.query(
            Sale.date, 
            func.sum(Sale.qty).label('qty')
        ).filter(Sale.date >= start_date).group_by(Sale.date).order_by(Sale.date).all()
        
        for h in history:
            data.append({
                "date": h.date.isoformat(),
                "actual": h.qty,
                "forecast": None
            })
            
        # 2. Future Forecast (Next 7 days)
        # Mocking the forecast here for visualization speed
        # In prod, we would call forecaster.predict() for each day
        last_qty = data[-1]['actual'] if data else 50
        
        for i in range(1, 8):
            future_date = end_date + timedelta(days=i)
            # Simple trend for demo
            
            # Apply Simulation Factor to forecast
            forecast_val = int(last_qty * (1 + (0.02 * i)) * simulation_factor)
            
            data.append({
                "date": future_date.isoformat(),
                "actual": None,
                "forecast": forecast_val,
                "forecast_lower": int(forecast_val * 0.9), # Mock Confidence Interval
                "forecast_upper": int(forecast_val * 1.1)
            })
            
        # Calculate simple accuracy metrics if enough data
        mape = 0
        accuracy = 0
        if len(data) > 30: # Changed sales_data to data
            # Mock calculation since we don't have stored historical forecasts in this simple version
            # In a real system, we'd compare old_forecast vs actual
            # Here we simulate an accuracy score based on variance
            import numpy as np
            sales_array = np.array([d['actual'] for d in data if d['actual'] is not None]) # Changed curve_data to data
            if len(sales_array) > 0:
                volatility = np.std(sales_array) / (np.mean(sales_array) + 1e-9)
                # Lower volatility = Higher accuracy
                accuracy = max(0, min(100, (1 - volatility) * 100))
                mape = max(0, min(100, volatility * 100))

        # Add metrics to the first record or as metadata (simplifying by returning as list property)
        # Since we return a list, we can't easily add metadata without changing frontend structure
        # So we will append a special metadata object or just rely on frontend calculating it?
        # Better: return a dict with data and metrics. 
        # BUT: `read_demand_curve` currently returns a list. 
        # LET'S KEEP IT SIMPLE: We won't break the contract. We'll just return the list.
        # We will defer this refined metric display for a dedicated endpoint or calculate on frontend.
        
        return data # Changed curve_data to data
    except Exception as e:
        print(f"Chart Error: {e}")
        return []
    finally:
        session.close()

def get_inventory_health(days_threshold=90):
    """
    Identifies "Dead Stock": Items with >0 Inventory but NO sales in last X days.
    Returns value of trapped capital and list of items.
    """
    from backend.app.db.models import Inventory, Sale
    
    session = SessionLocal()
    try:
        # 1. Find all products sold in last X days
        cutoff_date = datetime.utcnow() - timedelta(days=days_threshold)
        active_product_ids = session.query(Sale.product_id).filter(Sale.date >= cutoff_date).distinct().all()
        active_ids = {r[0] for r in active_product_ids}
        
        # 2. Find all inventory items
        inventory = session.query(Inventory).all()
        
        dead_stock = []
        total_trapped_cash = 0.0
        
        for item in inventory:
            pid = item.product_id
            stock = item.stock_level
            
            if stock > 0 and pid not in active_ids:
                # This is dead stock
                cost = item.product.cost or 0
                value = stock * cost
                total_trapped_cash += value
                
                dead_stock.append({
                    "id": pid,
                    "name": item.product.name,
                    "qty": stock,
                    "unit_cost": cost,
                    "total_value": value,
                    "days_inactive": days_threshold # In real app, we'd query max(Sale.date)
                })
                
        return {
            "total_trapped_cash": round(total_trapped_cash, 2),
            "dead_stock_count": len(dead_stock),
            "dead_stock_items": sorted(dead_stock, key=lambda x: x['total_value'], reverse=True)
        }
            
    except Exception as e:
        print(f"Inventory Health Error: {e}")
        return {"total_trapped_cash": 0, "dead_stock_count": 0, "dead_stock_items": []}
    finally:
        session.close()

def get_profit_analytics():
    """
    Analyzes Product Margins.
    Returns:
    - Negative Margin Items (Critical)
    - Top Profitable Items (Cash Cows)
    - Average Margin
    """
    from backend.app.db.models import Product
    import pandas as pd
    
    session = SessionLocal()
    try:
        products = session.query(Product).all()
        
        analysis = []
        total_margin = 0
        valid_count = 0
        
        for p in products:
            price = p.price or 0
            cost = p.cost or 0
            
            # Avoid division by zero
            margin_pct = ((price - cost) / price) * 100 if price > 0 else 0
            profit_per_unit = price - cost
            
            # Simple heuristic for "Cash Cow": Margin > 40% (just a flag for now)
            # In real system we would weigh by Sales Volume
            
            analysis.append({
                "id": p.id,
                "name": p.name,
                "price": price,
                "cost": cost,
                "margin_pct": round(margin_pct, 1),
                "profit": round(profit_per_unit, 2),
                "is_negative": profit_per_unit < 0
            })
            
            if price > 0:
                total_margin += margin_pct
                valid_count += 1
                
        # Sorts
        negative_items = [i for i in analysis if i['is_negative']]
        top_items = sorted(analysis, key=lambda x: x['margin_pct'], reverse=True)[:5]
        
        avg_margin = round(total_margin / valid_count, 1) if valid_count > 0 else 0
        
        return {
            "negative_items": negative_items,
            "top_performers": top_items,
            "average_margin": avg_margin,
            "total_products": len(products)
        }
        
    except Exception as e:
        print(f"Profit Analytics Error: {e}")
        return {"negative_items": [], "top_performers": [], "average_margin": 0}
    finally:
        session.close()


# ============================================
# PHASE 32: VELOCITY METRICS (Days of Stock)
# ============================================

def get_velocity_metrics():
    """
    Calculates 'Days of Stock' for each product.
    This is the #1 metric inventory managers check.
    
    Returns:
    - Per-product velocity (days until stockout)
    - Urgency classification (Critical/Warning/Healthy)
    - Products sorted by urgency
    """
    from backend.app.db.models import Inventory, Product, Sale
    
    session = SessionLocal()
    try:
        products = session.query(Product).all()
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        velocity_data = []
        critical_count = 0
        warning_count = 0
        
        for product in products:
            # Get inventory
            inventory = session.query(Inventory).filter(
                Inventory.product_id == product.id
            ).first()
            
            if not inventory:
                continue
            
            current_stock = inventory.stock_level
            
            # Calculate average daily sales (last 30 days)
            total_sold = session.query(func.sum(Sale.qty)).filter(
                Sale.product_id == product.id,
                Sale.date >= thirty_days_ago
            ).scalar() or 0
            
            avg_daily_sales = total_sold / 30.0 if total_sold > 0 else 0.1  # Min 0.1 to avoid div/0
            
            # Days of Stock = Current Stock / Daily Sales Rate
            days_of_stock = current_stock / avg_daily_sales if avg_daily_sales > 0 else 999
            
            # Classify urgency
            if days_of_stock < 7:
                urgency = "CRITICAL"
                urgency_color = "red"
                critical_count += 1
            elif days_of_stock < 14:
                urgency = "WARNING"
                urgency_color = "yellow"
                warning_count += 1
            elif days_of_stock < 30:
                urgency = "MONITOR"
                urgency_color = "blue"
            else:
                urgency = "HEALTHY"
                urgency_color = "green"
            
            # Calculate when stockout will occur
            stockout_date = datetime.utcnow() + timedelta(days=int(days_of_stock)) if days_of_stock < 365 else None
            
            velocity_data.append({
                "product_id": product.id,
                "product_name": product.name,
                "current_stock": current_stock,
                "avg_daily_sales": round(avg_daily_sales, 2),
                "days_of_stock": round(days_of_stock, 1),
                "urgency": urgency,
                "urgency_color": urgency_color,
                "stockout_date": stockout_date.strftime("%b %d") if stockout_date else "N/A",
                "reorder_point": inventory.reorder_point or 0
            })
        
        # Sort by days_of_stock (most urgent first)
        velocity_data.sort(key=lambda x: x["days_of_stock"])
        
        return {
            "products": velocity_data,
            "summary": {
                "total_products": len(velocity_data),
                "critical_count": critical_count,
                "warning_count": warning_count,
                "healthy_count": len(velocity_data) - critical_count - warning_count
            }
        }
        
    except Exception as e:
        print(f"Velocity Metrics Error: {e}")
        return {"products": [], "summary": {"total_products": 0, "critical_count": 0, "warning_count": 0, "healthy_count": 0}}
    finally:
        session.close()


# ============================================
# PHASE 36: INVENTORY TURNOVER KPI
# ============================================

def get_inventory_turnover():
    """
    Calculates industry-standard inventory efficiency metrics.
    
    - Inventory Turnover Ratio = COGS / Avg Inventory Value
    - Days Sales of Inventory (DSI) = 365 / Turnover
    
    Good turnover: 6-12 (retail), 12+ (fast fashion), 4-6 (wholesale)
    """
    from backend.app.db.models import Inventory, Sale, Product
    
    session = SessionLocal()
    try:
        # Calculate COGS (Cost of Goods Sold) for last 12 months
        one_year_ago = datetime.utcnow() - timedelta(days=365)
        
        cogs = session.query(
            func.sum(Sale.qty * Product.cost)
        ).join(Product).filter(Sale.date >= one_year_ago).scalar() or 0
        
        # Calculate Average Inventory Value
        inventory_value = session.query(
            func.sum(Inventory.stock_level * Product.cost)
        ).join(Product).scalar() or 1  # Avoid div/0
        
        # Calculate Revenue
        revenue = session.query(func.sum(Sale.revenue)).filter(
            Sale.date >= one_year_ago
        ).scalar() or 0
        
        # Metrics
        turnover_ratio = cogs / inventory_value if inventory_value > 0 else 0
        dsi = 365 / turnover_ratio if turnover_ratio > 0 else 365
        
        # Gross Margin Return on Investment (GMROI)
        gross_profit = revenue - cogs
        gmroi = gross_profit / inventory_value if inventory_value > 0 else 0
        
        # Assessment
        if turnover_ratio >= 12:
            assessment = "Excellent"
            assessment_color = "green"
        elif turnover_ratio >= 6:
            assessment = "Good"
            assessment_color = "blue"
        elif turnover_ratio >= 3:
            assessment = "Average"
            assessment_color = "yellow"
        else:
            assessment = "Needs Improvement"
            assessment_color = "red"
        
        return {
            "turnover_ratio": round(turnover_ratio, 2),
            "days_sales_inventory": round(dsi, 1),
            "gmroi": round(gmroi, 2),
            "cogs_annual": round(cogs, 2),
            "inventory_value": round(inventory_value, 2),
            "assessment": assessment,
            "assessment_color": assessment_color,
            "benchmark": {
                "excellent": ">12",
                "good": "6-12",
                "average": "3-6",
                "poor": "<3"
            }
        }
        
    except Exception as e:
        print(f"Inventory Turnover Error: {e}")
        return {"turnover_ratio": 0, "days_sales_inventory": 0, "gmroi": 0, "assessment": "Error"}
    finally:
        session.close()


# ============================================
# PHASE 32B: URGENT ITEMS WIDGET
# ============================================

def get_urgent_items(limit=5):
    """
    Returns the TOP N products that need immediate attention.
    Used for dashboard "Action Required" widget.
    """
    velocity = get_velocity_metrics()
    
    urgent = [p for p in velocity.get("products", []) if p["urgency"] in ["CRITICAL", "WARNING"]]
    
    # Add recommended action
    for item in urgent:
        days = item["days_of_stock"]
        if days < 3:
            item["action"] = f"EMERGENCY: Only {days:.0f} days left! Air freight recommended."
        elif days < 7:
            item["action"] = f"URGENT: Reorder now to avoid stockout by {item['stockout_date']}."
        else:
            item["action"] = f"Watch closely. Will run out in {days:.0f} days."
    
    return {
        "items": urgent[:limit],
        "total_urgent": len(urgent)
    }


