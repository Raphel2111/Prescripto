
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from backend.app.db.database import get_db
# from backend.app.db.models import User # Moved inside
from backend.app.auth.router import get_current_user
from backend.app.services.shopify_service import ShopifyService

router = APIRouter()

class ConnectRequest(BaseModel):
    platform: str # 'shopify', 'woocommerce'
    store_url: str
    api_key: str

class SyncResponse(BaseModel):
    status: str
    message: str
    details: Optional[dict] = None

@router.post("/connect")
def connect_store(req: ConnectRequest, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    from backend.app.db.models import User
    if req.platform != 'shopify':
        raise HTTPException(status_code=400, detail="Only Shopify is supported in this demo.")
    
    service = ShopifyService(db)
    if service.validate_connection(req.store_url, req.api_key):
        return {"status": "connected", "message": f"Successfully connected to {req.store_url}"}
    else:
        raise HTTPException(status_code=401, detail="Invalid API Credentials")

@router.post("/sync/shopify")
def sync_shopify(background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    from backend.app.db.models import User
    # Run sync in background (or foreground for demo responsiveness)
    # For demo 'wow' factor, let's do it inline to return immediate stats
    try:
        service = ShopifyService(db)
        new_prods = service.sync_products()
        new_sales = service.sync_sales(days=30)
        
        return {
            "status": "success", 
            "message": "Sync complete", 
            "details": {
                "products_imported": new_prods,
                "orders_imported": new_sales
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

