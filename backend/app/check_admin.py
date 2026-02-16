from backend.app.db.database import SessionLocal
from backend.app.db.models import User
from backend.app.auth.security import verify_password, get_password_hash

db = SessionLocal()
user = db.query(User).filter(User.email == "admin@prescripto.com").first()

if user:
    print(f"✅ User found and validated")
    print(f"   ID: {user.id}")
    print(f"   Active: {user.is_active}")
    # Sensitive details removed
    
    # Test password verification locally
    is_valid = verify_password("password", user.hashed_password)
    print(f"   Password 'password' valid?: {is_valid}")
else:
    print("❌ User 'admin@prescripto.com' NOT found in DB.")

db.close()
