
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from backend.app.db.database import get_db
from backend.app.auth.router import get_current_user

# Note: Models imported inside functions to avoid circular imports
# from backend.app.db.models import Product, Inventory, Supplier, CashflowDecision, Sale 

router = APIRouter()

# =======================
# Pydantic Models
# =======================
class ProductCreate(BaseModel):
    name: str
    sku: str
    price: float
    cost: float
    supplier_id: int

class ProductRead(BaseModel):
    id: int
    name: str
    sku: str
    price: float
    cost: float
    supplier_id: int

    class Config:
        from_attributes = True

class POItem(BaseModel):
    product_id: int
    qty: int

class POCreate(BaseModel):
    items: List[POItem]
    supplier_id: int

# =======================
# Endpoints
# =======================

@router.post("/products")
def create_product(product: ProductCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    from backend.app.db.models import Product, Inventory

    # Check existing
    existing = db.query(Product).filter(Product.sku == product.sku).first()
    if existing:
        raise HTTPException(status_code=400, detail="Product SKU already exists")
        
    new_prod = Product(
        name=product.name,
        sku=product.sku,
        price=product.price,
        cost=product.cost,
        supplier_id=product.supplier_id,
        owner_id=current_user.id # Multi-tenant scoping
    )
    db.add(new_prod)
    db.commit()
    db.refresh(new_prod)
    
    # Create inventory record
    new_inv = Inventory(
        product_id=new_prod.id,
        stock_level=0,
        reorder_point=10,
        max_stock=100
    )
    db.add(new_inv)
    db.commit()
    
    # Manual serialization
    return {
        "id": new_prod.id,
        "name": new_prod.name,
        "sku": new_prod.sku,
        "price": new_prod.price,
        "cost": new_prod.cost,
        "supplier_id": new_prod.supplier_id
    }

@router.get("/products")
def list_products(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    from backend.app.db.models import Product
    # Filter by owner_id for multi-tenant isolation
    products = db.query(Product).filter(Product.owner_id == current_user.id).all()
    
    # Manual serialization to ensure data is returned correctly
    res = []
    for p in products:
        d = {
            "id": p.id,
            "name": p.name,
            "sku": p.sku,
            "price": p.price,
            "cost": p.cost,
            "supplier_id": p.supplier_id
        }
        res.append(d)
    return res

@router.post("/purchase-orders")
def create_po(po_data: POCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """
    Create a PO.
    Calculates impact and logs CashflowDecision.
    """
    from backend.app.db.models import Product, CashflowDecision

    total_cost = 0.0
    sku_count = 0
    
    # Simple validation & calculation
    for item in po_data.items:
        prod = db.query(Product).filter(Product.id == item.product_id).first()
        if not prod:
            raise HTTPException(status_code=404, detail=f"Product {item.product_id} not found")
        total_cost += prod.cost * item.qty
        sku_count += 1
        
    # Analyze Risk (Simplified logic for MVP)
    # Risk = High if cost > 10000 (Arbitrary for demo)
    risk_level = "LOW"
    warning = None
    if total_cost > 10000:
        risk_level = "HIGH"
        warning = "CRITICAL: This PO exceeds safe spending limits."
        
    # Log Decision
    decision = CashflowDecision(
        user_id=current_user.id,
        decision_type="PO_CREATED",
        order_cost=total_cost,
        risk_level=risk_level,
        sku_count=sku_count,
        original_qty=sum(i.qty for i in po_data.items)
    )
    db.add(decision)
    db.commit()
    db.refresh(decision)
    
    return {
        "id": decision.id, # Use decision ID as proxy for PO ID
        "total_cost": total_cost,
        "risk_level": risk_level,
        "warning_message": warning,
        "status": "DRAFT"
    }

@router.put("/purchase-orders/{po_id}")
def update_po(po_id: int, po_data: POCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """
    Update PO (Reduce to Safe).
    Logs value to DecisionValueLog for Gamification.
    """
    from backend.app.db.models import Product, CashflowDecision, DecisionValueLog

    # Logic to update the decision or "PO"
    # Recalculate cost
    total_cost_new = 0.0
    for item in po_data.items:
        prod = db.query(Product).filter(Product.id == item.product_id).first()
        if prod:
            total_cost_new += prod.cost * item.qty
            
    risk_level = "LOW" if total_cost_new < 10000 else "HIGH"
    
    # Update decision log
    decision = db.query(CashflowDecision).filter(CashflowDecision.id == po_id).first()
    if decision:
        cost_before = decision.order_cost
        saved_amount = cost_before - total_cost_new
        
        decision.final_qty = sum(i.qty for i in po_data.items)
        decision.balance_after = decision.balance_before - total_cost_new # simplified
        decision.decision_type = "PO_REDUCED_SAFE"
        # Update cost to reflect new reality (or keep original in order_cost? Keeping original is better for audit)
        # But for 'balance_after' calculation we used new cost.
        
        db.add(decision) # ensure update
        
        # LOG VALUE FOR BADGES
        if saved_amount > 0:
            value_log = DecisionValueLog(
                user_id=current_user.id,
                decision_type="PO_REDUCED_SAFE",
                decision_id=po_id,
                original_po_amount=cost_before,
                final_po_amount=total_cost_new,
                cash_saved=saved_amount,
                sku_count=decision.sku_count,
                supplier_name="Unknown" 
            )
            db.add(value_log)
            
        db.commit()
        
    return {
        "id": po_id,
        "total_cost": total_cost_new,
        "risk_level": risk_level,
        "status": "APPROVED"
    }
