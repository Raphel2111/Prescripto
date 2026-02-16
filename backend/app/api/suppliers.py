
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from backend.app.db.database import get_db
# from backend.app.db.models import Supplier, User # Moved inside functions
from backend.app.auth.router import get_current_user

router = APIRouter()

# Schema
class SupplierCreate(BaseModel):
    name: str
    contact_email: Optional[str] = None
    lead_time_days: int = 7
    country: Optional[str] = None

class SupplierUpdate(BaseModel):
    name: Optional[str] = None
    contact_email: Optional[str] = None
    lead_time_days: Optional[int] = None
    country: Optional[str] = None

class SupplierResponse(SupplierCreate):
    id: int
    class Config:
        orm_mode = True

@router.get("/", response_model=List[SupplierResponse])
def get_suppliers(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    from backend.app.db.models import Supplier, User
    return db.query(Supplier).all()

@router.post("/", response_model=SupplierResponse)
def create_supplier(supplier: SupplierCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    from backend.app.db.models import Supplier, User
    db_supplier = Supplier(**supplier.dict())
    db.add(db_supplier)
    db.commit()
    db.refresh(db_supplier)
    
    # Trigger Real-time Recalculation
    from backend.app.engine.engine import engine
    engine.generate_recommendations()
    
    return db_supplier

@router.put("/{supplier_id}", response_model=SupplierResponse)
def update_supplier(supplier_id: int, update: SupplierUpdate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    from backend.app.db.models import Supplier, User
    db_supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not db_supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
    
    for key, value in update.dict(exclude_unset=True).items():
        setattr(db_supplier, key, value)
    
    db.commit()
    db.refresh(db_supplier)
    
    # Trigger Real-time Recalculation
    from backend.app.engine.engine import engine
    engine.generate_recommendations()
    
    return db_supplier

