import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import os
import sys

# Allow imports from root
sys.path.append(os.getcwd())

from backend.app.db.database import SessionLocal, engine
from backend.app.db.models import Product, Sale, Inventory, Base

def generate_data():
    session = SessionLocal()
    
    # Check if data exists
    if session.query(Product).first():
        print("Data already exists in DB. Skipping generation.")
        session.close()
        return

    print("Generating synthetic data for Database...")
    
    # 1. Products
    categories = ['Electronics', 'Clothing', 'Home', 'Toys']
    products = []
    
    for i in range(1, 21):
        cat = random.choice(categories)
        base_price = random.uniform(10, 500)
        p = Product(
            name=f'Product_{i}',
            category=cat,
            price=round(base_price, 2),
            cost=round(base_price * 0.6, 2)
        )
        session.add(p)
        products.append(p)
    
    session.commit()
    # Refresh to get IDs
    for p in products:
        session.refresh(p)
        
    print(f"Created {len(products)} products.")

    # 2. Sales
    sales_batch = []
    start_date = datetime.utcnow() - timedelta(days=365)
    dates = [start_date + timedelta(days=i) for i in range(365)]
    
    seasonal_factors = {
        1: 0.8, 2: 0.8, 3: 0.9, 4: 1.0, 5: 1.1, 6: 1.2,
        7: 1.2, 8: 1.0, 9: 1.0, 10: 1.1, 11: 1.3, 12: 1.5
    }

    for date in dates:
        factor = seasonal_factors[date.month]
        if date.weekday() >= 5: factor *= 1.2
            
        for p in products:
            base_demand = np.random.poisson(5)
            daily_sales = int(base_demand * factor)
            
            if daily_sales > 0:
                s = Sale(
                    product_id=p.id,
                    date=date,
                    qty=daily_sales,
                    revenue=daily_sales * p.price
                )
                sales_batch.append(s)
    
    session.bulk_save_objects(sales_batch)
    print(f"Created {len(sales_batch)} sales records.")

    # 3. Inventory
    inventory_batch = []
    for p in products:
        inv = Inventory(
            product_id=p.id,
            stock_level=random.randint(0, 100),
            reorder_point=20,
            max_stock=150
        )
        inventory_batch.append(inv)
        
    session.bulk_save_objects(inventory_batch)
    session.commit()
    print("Inventory initialized.")
    
    session.close()

if __name__ == "__main__":
    generate_data()
