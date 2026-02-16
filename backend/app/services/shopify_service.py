
import random
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
# from backend.app.db.models import Product, Sale, Inventory, Supplier # Moved inside

class ShopifyService:
    def __init__(self, db: Session):
        self.db = db

    def validate_connection(self, shop_url: str, api_key: str) -> bool:
        # Mock validation: Succeed if api_key is not empty
        return bool(api_key and len(api_key) > 5)

    def sync_products(self):
        from backend.app.db.models import Product, Inventory
        """Mocks fetching products from Shopify API"""
        print("🔄 Shopify: Fetching products...")
        
        # Mock Data
        new_products = [
            {"name": "Urban T-Shirt Basic", "sku": "SH-TS-001", "price": 19.99, "cost": 5.00, "category": "Apparel"},
            {"name": "Urban Hoodie Premium", "sku": "SH-HD-002", "price": 49.99, "cost": 15.00, "category": "Apparel"},
            {"name": "Eco Water Bottle", "sku": "SH-AC-003", "price": 24.99, "cost": 8.00, "category": "Accessories"},
            {"name": "Yoga Mat Pro", "sku": "SH-SP-004", "price": 39.99, "cost": 12.00, "category": "Sports"},
        ]
        
        synced_count = 0
        for p_data in new_products:
            # Check if exists (by Name for simplicity, usually by SKU)
            exists = self.db.query(Product).filter(Product.name == p_data["name"]).first()
            if not exists:
                prod = Product(
                    name=p_data["name"],
                    price=p_data["price"],
                    cost=p_data["cost"],
                    category=p_data["category"]
                )
                self.db.add(prod)
                self.db.flush() # Get ID
                
                # Create Inventory
                inv = Inventory(product_id=prod.id, stock_level=random.randint(10, 100), reorder_point=10)
                self.db.add(inv)
                
                synced_count += 1
                
        self.db.commit()
        return synced_count

    def sync_sales(self, days=30):
        from backend.app.db.models import Product, Sale
        """Mocks fetching orders from Shopify API"""
        print(f"🔄 Shopify: Fetching orders for last {days} days...")
        
        products = self.db.query(Product).all()
        if not products: return 0
        
        total_sales = 0
        
        # Generate random sales for existing products
        for day in range(days):
            date = datetime.utcnow() - timedelta(days=day)
            
            # Random number of orders per day
            num_orders = random.randint(2, 10) 
            
            for _ in range(num_orders):
                product = random.choice(products)
                qty = random.randint(1, 5)
                revenue = qty * product.price
                
                sale = Sale(
                    product_id=product.id,
                    date=date,
                    qty=qty,
                    revenue=revenue,
                    customer_id=f"SH-CUST-{random.randint(1000, 9999)}"
                )
                self.db.add(sale)
                
                # Update Inventory
                if product.inventory:
                    product.inventory.stock_level = max(0, product.inventory.stock_level - qty)
                
                total_sales += 1
                
        self.db.commit()
        return total_sales

