
from fastapi import APIRouter, Depends, HTTPException
from backend.app.auth.router import get_current_user
from backend.app.db.database import get_db
# from backend.app.db.models import User # Moved inside
from sqlalchemy.orm import Session
import stripe
import os

router = APIRouter()

# Mock Stripe Key for dev
STRIPE_API_KEY = os.getenv("STRIPE_API_KEY", "sk_test_mock")
stripe.api_key = STRIPE_API_KEY

@router.post("/create-checkout-session")
async def create_checkout_session(plan: str = "pro_monthly", current_user = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Simulates creating a Stripe Checkout Session.
    In a real app, this returns a Stripe URL.
    Here, we auto-upgrade the user for demo purposes.
    """
    from backend.app.db.models import User
    
    # SIMULATION MODE: Auto-upgrade
    current_user.role = "pro"
    db.commit()
    
    return {
        "url": "http://localhost/settings?success=true", # Redirect back to app
        "message": "✅ SIMULATION: User upgraded to PRO instantly!"
    }

@router.post("/portal")
async def customer_portal(current_user = Depends(get_current_user)):
    return {"url": "http://localhost/settings"} # Mock portal

