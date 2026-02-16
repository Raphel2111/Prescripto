"""
White-Label Branding API
Manage tenant-specific visual customization.
"""

from fastapi import HTTPException
from sqlalchemy.orm import Session
from backend.app.db.database import SessionLocal
# from backend.app.db.models import TenantBrand, Tenant, TenantUser # Moved inside
from backend.app.api.audit_log import log_event
from typing import Dict, Optional

# Default configuration
DEFAULT_BRANDING = {
    "primary_color": "#6366f1",
    "secondary_color": "#8b5cf6",
    "accent_color": "#22c55e",
    "background_color": "#f8fafc",
    "text_color": "#1e293b",
    "font_family": "Inter",
    "logo_url": None,
    "favicon_url": None
}

def get_tenant_brand(tenant_id: int) -> Dict:
    """Get branding for a tenant. Returns defaults if not set."""
    from backend.app.db.models import TenantBrand
    db = SessionLocal()
    try:
        brand = db.query(TenantBrand).filter(TenantBrand.tenant_id == tenant_id).first()
        
        if not brand:
            return {**DEFAULT_BRANDING, "tenant_id": tenant_id}
            
        return {
            "id": brand.id,
            "tenant_id": brand.tenant_id,
            "logo_url": brand.logo_url,
            "logo_light_url": brand.logo_light_url,
            "favicon_url": brand.favicon_url,
            "primary_color": brand.primary_color,
            "secondary_color": brand.secondary_color,
            "accent_color": brand.accent_color,
            "background_color": brand.background_color,
            "text_color": brand.text_color,
            "font_family": brand.font_family,
            "heading_font": brand.heading_font,
            "email_header_html": brand.email_header_html,
            "email_footer_html": brand.email_footer_html,
            "company_name": brand.company_name,
            "company_website": brand.company_website,
            "support_email": brand.support_email,
            "custom_css": brand.custom_css
        }
    finally:
        db.close()

def update_tenant_brand(tenant_id: int, user_id: int, updates: Dict) -> Dict:
    """Update tenant branding parameters."""
    from backend.app.db.models import TenantUser, TenantBrand
    db = SessionLocal()
    try:
        # Verify user is tenant admin
        membership = db.query(TenantUser).filter(
            TenantUser.tenant_id == tenant_id,
            TenantUser.user_id == user_id,
            TenantUser.role == "admin"
        ).first()
        
        if not membership:
            raise HTTPException(status_code=403, detail="Only admins can update branding")
            
        brand = db.query(TenantBrand).filter(TenantBrand.tenant_id == tenant_id).first()
        
        is_new = False
        if not brand:
            is_new = True
            brand = TenantBrand(tenant_id=tenant_id)
            db.add(brand)
            
        # Update fields
        updatable_fields = [
            "logo_url", "logo_light_url", "favicon_url",
            "primary_color", "secondary_color", "accent_color",
            "background_color", "text_color",
            "font_family", "heading_font",
            "email_header_html", "email_footer_html",
            "company_name", "company_website", "support_email",
            "custom_css"
        ]
        
        changes = {}
        for field in updatable_fields:
            if field in updates:
                old_val = getattr(brand, field, None)
                new_val = updates[field]
                if old_val != new_val:
                    setattr(brand, field, new_val)
                    changes[field] = {"old": old_val, "new": new_val}
        
        db.commit()
        db.refresh(brand)
        
        # Log audit event
        if changes:
            log_event(
                action="tenant.branding_updated",
                user_id=user_id,
                tenant_id=tenant_id,
                resource_type="tenant_brand",
                resource_id=brand.id,
                metadata={"changes": list(changes.keys())}
            )
            
        return get_tenant_brand(tenant_id)
        
    finally:
        db.close()

def apply_branding_to_html(html_content: str, tenant_id: int) -> str:
    """Helper to inject branding into HTML templates (emails/PDFs)."""
    branding = get_tenant_brand(tenant_id)
    
    # Simple replacement - in production use a proper template engine
    replacements = {
        "{{primary_color}}": branding["primary_color"],
        "{{secondary_color}}": branding["secondary_color"],
        "{{accent_color}}": branding["accent_color"],
        "{{text_color}}": branding["text_color"],
        "{{background_color}}": branding["background_color"],
        "{{font_family}}": branding["font_family"],
        "{{logo_url}}": branding["logo_url"] or "",
        "{{company_name}}": branding["company_name"] or "",
        "{{company_website}}": branding["company_website"] or "",
        "{{support_email}}": branding["support_email"] or "",
        "{{email_header}}": branding["email_header_html"] or "",
        "{{email_footer}}": branding["email_footer_html"] or ""
    }
    
    for key, value in replacements.items():
        if value is None: value = ""
        html_content = html_content.replace(key, str(value))
        
    return html_content
