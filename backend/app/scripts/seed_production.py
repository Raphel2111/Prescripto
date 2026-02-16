from backend.app.db.database import SessionLocal, engine, Base
from backend.app.db.models import User, Product, Inventory, Sale, Supplier
from backend.app.auth.security import get_password_hash
from datetime import datetime, timedelta
import random

def seed_production():
    db = SessionLocal()
    try:
        # 1. Base Admin
        if not db.query(User).filter(User.email == "admin@prescripto.com").first():
            admin = User(
                email="admin@prescripto.com",
                hashed_password=get_password_hash("password123"),
                full_name="Prescripto Admin",
                role="admin"
            )
            db.add(admin)
            print("👤 Admin user created: admin@prescripto.com / password123")

        # 2. Key Suppliers
        suppliers = [
            Supplier(name="Asia Global Logistics", contact_email="logistics@asiaglobal.com", lead_time_days=25, country="China"),
            Supplier(name="Euro Express Supply", contact_email="info@euroexpress.io", lead_time_days=5, country="Germany"),
            Supplier(name="Iberia Wholesale", contact_email="ventas@iberia.es", lead_time_days=2, country="Spain")
        ]
        for s in suppliers:
            if not db.query(Supplier).filter(Supplier.name == s.name).first():
                db.add(s)
        db.commit()

        # 3. Product Catalog & Inventory
        product_data = [
            ("Alpha-X Smart Watch", "Smart Electronics", 150.0),
            ("Beta-Z Wireless Buds", "Audio", 80.0),
            ("Gamma-T Ergonomic Keyboard", "Peripherals", 120.0),
            ("Delta-V Monitor 4K", "Displays", 450.0),
            ("Omega Safe SSD 2TB", "Storage", 210.0)
        ]
        
        for name, category, price in product_data:
            sku = f"SKU-{name[:3].upper()}-{random.randint(100,999)}"
            if not db.query(Product).filter(Product.name == name).first():
                p = Product(name=name, category=category, sku=sku, unit_price=price)
                db.add(p)
                db.flush() # Get ID
                
                # Inventory Level
                inv = Inventory(
                    product_id=p.id,
                    stock_level=random.randint(5, 50), # Some low stock for alerts
                    max_stock=100,
                    reorder_point=20
                )
                db.add(inv)

                # 4. Generate 30 days of Sales History
                for i in range(30):
                    date = datetime.utcnow() - timedelta(days=i)
                    qty = random.randint(0, 5)
                    if qty > 0:
                        sale = Sale(
                            product_id=p.id,
                            quantity=qty,
                            revenue=qty * price,
                            date=date
                        )
                        db.add(sale)

        db.commit()
        print("📊 Production Seed SUCCESS: Catalog, Inventory, and 30-day History populated.")

    except Exception as e:
        print(f"❌ Seed failed: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_production()
