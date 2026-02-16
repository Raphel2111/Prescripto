
from backend.app.db.database import SessionLocal
# from backend.app.db.models import Inventory, Product, Sale # Moved inside methods
from sqlalchemy import func
import os
import numpy as np

class PrescriptiveEngine:
    def __init__(self):
        pass

    def calculate_abc_class(self, session):
        from backend.app.db.models import Product, Sale
        """
        Classifies products into A, B, C based on revenue contribution.
        Replaced Pandas with native Python/SQL for performance.
        """
        # 1. Get total revenue for normalization
        total_revenue = session.query(func.sum(Sale.revenue)).scalar() or 0
        if total_revenue == 0:
            return {}

        # 2. Get revenue per product
        revenue_data = session.query(
            Product.id, 
            func.sum(Sale.revenue).label('revenue')
        ).join(Sale).group_by(Product.id).order_by(func.sum(Sale.revenue).desc()).all()

        abc_map = {}
        cum_revenue = 0
        for pid, revenue in revenue_data:
            cum_revenue += revenue
            cum_perc = cum_revenue / total_revenue
            
            if cum_perc <= 0.80:
                abc_map[pid] = 'A'
            elif cum_perc <= 0.95:
                abc_map[pid] = 'B'
            else:
                abc_map[pid] = 'C'
        
        return abc_map

    def get_demand_stats(self, session):
        from backend.app.db.models import Sale
        """
        Calculates Avg Daily Sales and StdDev for each product using SQL aggregations.
        """
        stats_data = session.query(
            Sale.product_id,
            func.avg(Sale.qty).label('mean'),
            func.stddev(Sale.qty).label('std')
        ).group_by(Sale.product_id).all()
        
        # Return as {pid: {'mean': 5.0, 'std': 1.2}}
        return {row.product_id: {'mean': float(row.mean or 0), 'std': float(row.std or 0)} for row in stats_data}

    def generate_recommendations(self, simulation_factor=1.0):
        from backend.app.db.models import Inventory, Product, Sale
        session = SessionLocal()
        recommendations = []
        
        try:
            from sqlalchemy.orm import joinedload
            # 1. Pre-calculate Analysis
            abc_map = self.calculate_abc_class(session)
            demand_stats = self.get_demand_stats(session)
            
            # CFO FIX: Use joinedload to prevent N+1 queries for product/supplier data
            inventory_items = session.query(Inventory).options(
                joinedload(Inventory.product).joinedload(Product.supplier)
            ).all()

            for item in inventory_items:
                product = item.product
                pid = product.id
                
                # Context Data
                abc = abc_map.get(pid, 'C') # Default to C if no sales
                stats = demand_stats.get(pid, {'mean': 0, 'std': 0})
                
                # APPLY SIMULATION FACTOR TO DEMAND
                avg_sales = stats['mean'] * simulation_factor
                std_dev = stats['std'] * simulation_factor
                
                # Dynamic Logic
                # 1. Determine Service Level (Z-Score)
                # A = 99% (2.33), B = 95% (1.65), C = 90% (1.28)
                z_score = 1.28
                if abc == 'A': z_score = 2.33
                elif abc == 'B': z_score = 1.65
                
                # 2. Determine Lead Time
                # Hierarchy: Inventory Override > Supplier Default > Global Default (7)
                lead_time = 7
                if item.lead_time_override:
                    lead_time = item.lead_time_override
                elif product.supplier and product.supplier.lead_time_days:
                    lead_time = product.supplier.lead_time_days
                
                # 3. Dynamic Safety Stock Formula
                # Safety Stock = Z * std_dev * sqrt(LeadTime)
                safety_stock = int(z_score * std_dev * np.sqrt(lead_time))
                
                # 4. Reorder Point = (Avg Demand * LeadTime) + Safety Stock
                reorder_point = int((avg_sales * lead_time) + safety_stock)
                
                # Update DB record with new calculated ROP (Persist intelligence)
                if item.reorder_point != reorder_point:
                     item.reorder_point = reorder_point
                     item.safety_stock = safety_stock
                     # We don't commit per row for performance, but good to track in memory
                
                # Ensure rational minimums
                reorder_point = max(reorder_point, 5) 

                # Generate Recommendations
                current_stock = item.stock_level
                
                # A) Reorder Logic
                if current_stock < reorder_point:
                    shortfall = reorder_point - current_stock + safety_stock # Recover to safe zone
                    priority = "HIGH" if abc == 'A' else ("MEDIUM" if abc == 'B' else "LOW")
                    
                    sl_val = 99 if abc == 'A' else (95 if abc == 'B' else 90)
                    impact_msg = f"Class {abc} Item (Service Level {sl_val}%)."
                    impact_msg += f" Lead Time: {lead_time} days."
                    if simulation_factor > 1.0:
                        impact_msg += f" (SIMULATION: +{int((simulation_factor-1)*100)}% Demand)"
                    
                    recommendations.append({
                        "product_id": pid,
                        "product_name": product.name,
                        "type": "REORDER",
                        "action": f"Reorder {shortfall} units",
                        "priority": priority,
                        "impact": impact_msg,
                        "reason": f"Stock ({current_stock}) < ROP ({reorder_point})"
                    })

                # B) Excess Stock / Promo Logic
                elif current_stock > (reorder_point * 3):
                    # ... existing promo logic ...
                    discount = "10%" if abc == 'A' else "25%"
                    recommendations.append({
                        "product_id": pid,
                        "product_name": product.name,
                        "type": "PROMO",
                        "action": f"Liquidation: {discount} Off",
                        "priority": "HIGH" if abc == 'C' else "LOW",
                        "impact": f"Class {abc} Overstock. {current_stock} units vs ROP {reorder_point}."
                    })
            
            # Commit any ROP updates
            try:
                session.commit()
            except:
                session.rollback()

            return recommendations
            
        except Exception as e:
            print(f"Engine Error: {e}")
            return []
        finally:
            session.close()

engine = PrescriptiveEngine()

def get_recommendations(simulation_factor=1.0):
    return engine.generate_recommendations(simulation_factor)

