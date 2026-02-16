from fastapi import APIRouter, Depends, HTTPException
from backend.app.auth.router import get_current_user

router = APIRouter()

# ============================================
# SEO & MARKETING
# ============================================

@router.get("/audit")
def audit_seo(url: str = "https://myshop.com", current_user: dict = Depends(get_current_user)):
    try:
        from backend.app.api.seo import run_seo_audit
        return run_seo_audit(url)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/generate")
def generate_meta(request: dict):
    try:
        from backend.app.api.seo import generate_optimized_meta
        return generate_optimized_meta(request.get('product', 'Product'), request.get('keyword', 'Best'))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/analysis")
def pricing_analysis(current_user: dict = Depends(get_current_user)):
    try:
        from backend.app.api.pricing import get_pricing_suggestions
        return get_pricing_suggestions()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
