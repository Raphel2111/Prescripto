from backend.app.db.database import engine
from sqlalchemy import text

def migrate():
    with engine.connect() as conn:
        try:
            # Add role column
            conn.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR DEFAULT 'free'"))
            print("✅ Added 'role' column.")
        except Exception as e:
            print(f"ℹ️ Role column might already exist: {e}")
            
        try:
            # Add stripe_customer_id column
            conn.execute(text("ALTER TABLE users ADD COLUMN stripe_customer_id VARCHAR"))
            print("✅ Added 'stripe_customer_id' column.")
        except Exception as e:
            print(f"ℹ️ Stripe column might already exist: {e}")
        
        try:
            # Add full_name column
            conn.execute(text("ALTER TABLE users ADD COLUMN full_name VARCHAR"))
            print("✅ Added 'full_name' column.")
        except Exception as e:
            print(f"ℹ️ Full Name column might already exist: {e}")

if __name__ == "__main__":
    migrate()
