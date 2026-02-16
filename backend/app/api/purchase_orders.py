"""
Smart Purchase Order Generator
Creates actionable, detailed purchase orders with financial projections.
"""
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.app.db.database import SessionLocal
# from backend.app.db.models import Product, Sale, Inventory, Supplier # Moved inside


def generate_smart_po(supplier_id: int = None):
    """
    Generates a complete Purchase Order with:
    - Line items (what to buy)
    - Quantities (based on demand + safety stock)
    - Costs and totals
    - Expected ROI
    - Suggested order date
    """
    from backend.app.db.models import Product, Sale, Inventory
    db: Session = SessionLocal()
    
    try:
        # Get products that need reordering
        items_to_order = []
        total_cost = 0
        total_expected_revenue = 0
        
        # Query products with inventory below reorder point
        products = db.query(Product).all()
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        for product in products:
            # Skip if filtering by supplier and doesn't match
            if supplier_id and product.supplier_id != supplier_id:
                continue
                
            inventory = db.query(Inventory).filter(
                Inventory.product_id == product.id
            ).first()
            
            if not inventory:
                continue
            
            current_stock = inventory.stock_level
            reorder_point = inventory.reorder_point or 10
            
            # Only include if stock is low
            if current_stock >= reorder_point:
                continue
            
            # Calculate recommended order quantity
            # EOQ-lite: Order enough for 30 days + safety buffer
            total_sales_30d = db.query(func.sum(Sale.qty)).filter(
                Sale.product_id == product.id,
                Sale.date >= thirty_days_ago
            ).scalar() or 0
            
            avg_daily = total_sales_30d / 30.0 if total_sales_30d > 0 else 1
            
            # Order quantity = 30 days supply + safety stock
            safety_stock = inventory.safety_stock or 10
            order_qty = int((avg_daily * 30) + safety_stock - current_stock)
            order_qty = max(order_qty, 10)  # Minimum order
            
            line_cost = order_qty * product.cost
            line_revenue = order_qty * product.price
            
            # Get supplier info
            supplier_name = product.supplier.name if product.supplier else "Unassigned"
            lead_time = product.supplier.lead_time_days if product.supplier else 14
            
            items_to_order.append({
                "product_id": product.id,
                "sku": product.name,
                "current_stock": current_stock,
                "reorder_point": reorder_point,
                "recommended_qty": order_qty,
                "unit_cost": product.cost,
                "unit_price": product.price,
                "line_cost": round(line_cost, 2),
                "expected_revenue": round(line_revenue, 2),
                "margin": round((product.price - product.cost) / product.price * 100, 1),
                "supplier": supplier_name,
                "lead_time_days": lead_time
            })
            
            total_cost += line_cost
            total_expected_revenue += line_revenue
        
        if not items_to_order:
            return {
                "status": "no_action_needed",
                "message": "All inventory levels are healthy. No purchase order needed.",
                "po": None
            }
        
        # Determine primary supplier and lead time
        lead_times = [i["lead_time_days"] for i in items_to_order]
        max_lead_time = max(lead_times) if lead_times else 14
        
        # Calculate dates
        order_date = datetime.utcnow()
        ship_date = order_date + timedelta(days=2)  # Processing time
        arrival_date = ship_date + timedelta(days=max_lead_time)
        
        # Group by supplier for multi-vendor orders
        suppliers = {}
        for item in items_to_order:
            sup = item["supplier"]
            if sup not in suppliers:
                suppliers[sup] = []
            suppliers[sup].append(item)
        
        return {
            "status": "order_recommended",
            "po": {
                "po_number": f"PO-{order_date.strftime('%Y%m%d')}-{len(items_to_order):03d}",
                "created_date": order_date.strftime("%Y-%m-%d"),
                "suggested_ship_date": ship_date.strftime("%Y-%m-%d"),
                "expected_arrival": arrival_date.strftime("%Y-%m-%d"),
                "max_lead_time_days": max_lead_time,
                "line_items": items_to_order,
                "line_count": len(items_to_order),
                "by_supplier": suppliers,
                "financials": {
                    "total_cost": round(total_cost, 2),
                    "expected_revenue": round(total_expected_revenue, 2),
                    "expected_profit": round(total_expected_revenue - total_cost, 2),
                    "roi_percent": round((total_expected_revenue - total_cost) / total_cost * 100, 1) if total_cost > 0 else 0
                }
            }
        }
        
    except Exception as e:
        print(f"Smart PO Error: {e}")
        return {"status": "error", "message": str(e), "po": None}
    finally:
        db.close()


def get_po_summary():
    """
    Returns a quick summary for dashboard widget:
    - Number of items needing reorder
    - Total investment needed
    - Expected ROI
    """
    po = generate_smart_po()
    
    if po["status"] != "order_recommended":
        return {
            "needs_order": False,
            "items_count": 0,
            "investment_needed": 0,
            "expected_roi": 0
        }
    
    return {
        "needs_order": True,
        "items_count": po["po"]["line_count"],
        "investment_needed": po["po"]["financials"]["total_cost"],
        "expected_roi": po["po"]["financials"]["roi_percent"],
        "expected_profit": po["po"]["financials"]["expected_profit"]
    }
