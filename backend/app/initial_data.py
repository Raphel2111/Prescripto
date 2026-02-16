from backend.app.db.database import SessionLocal, engine, Base
from backend.app.db.models import User
from backend.app.auth.security import get_password_hash
import logging
import time
import sys

# Wait for DB to be ready (simple retry logic)
def wait_for_db():
    retries = 30
    while retries > 0:
        try:
            # Try to create tables
            Base.metadata.create_all(bind=engine)
            print("✅ Connected to Database.")
            return
        except Exception as e:
            print(f"⏳ Database not ready yet... ({retries} left) - {e}")
            time.sleep(2)
            retries -= 1
    print("❌ Could not connect to Database.")
    sys.exit(1)

def init():
    wait_for_db()
    db = SessionLocal()
    try:
        wait_for_db()
        db = SessionLocal()
        
        # 1. Create Admin
        user = db.query(User).filter(User.email == "admin@prescripto.com").first()
        if not user:
            print("Creating Admin User...")
            hashed_pw = get_password_hash("password")
            user = User(
                email="admin@prescripto.com",
                hashed_password=hashed_pw,
                full_name="Admin User",
                role="admin"
            )
            db.add(user)
            db.commit()
            print("✅ Admin user created.")
        else:
            print("ℹ️ Admin user already exists.")

        # 2. SEED: Create Suppliers (Enterprise Feature)
        from backend.app.db.models import Supplier
        if db.query(Supplier).count() == 0:
            print("Seeding Suppliers...")
            s1 = Supplier(name="Global Tech Imports", contact_email="orders@globaltech.com", lead_time_days=30, country="China")
            s2 = Supplier(name="Local Fast Wholesalers", contact_email="sales@localfast.es", lead_time_days=3, country="Spain")
            db.add_all([s1, s2])
            db.commit()
            print(f"✅ Created Suppliers: {s1.name}, {s2.name}")

    except Exception as e:
        print(f"❌ Error seeding data: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    init()
