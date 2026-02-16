"""
Email Drip Campaigns for PrescriptoAI
Automated email sequences for onboarding, engagement, and retention.

"Refuerzo positivo y educativo, no spam.
Tracking completo para medir ROI de engagement."
"""

import os
import json
import secrets
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from fastapi import HTTPException
from backend.app.db.database import SessionLocal
# from backend.app.db.models import (
#     User, UserPlan, Tenant, TenantUser,
#     DripSequence, DripRecipient, DripEventLog
# ) # Moved inside


# ============================================
# CONFIGURATION
# ============================================

# Email provider settings
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
FROM_EMAIL = os.getenv("FROM_EMAIL", "noreply@prescripto.ai")
FROM_NAME = os.getenv("FROM_NAME", "PrescriptoAI")

# Tracking URL base
TRACKING_BASE_URL = os.getenv("TRACKING_BASE_URL", "https://api.prescripto.ai")

# Trigger events
TRIGGER_EVENTS = {
    "signup": "User signs up",
    "trial_start": "Trial period starts",
    "trial_ending": "Trial ending in 3 days",
    "plan_upgrade": "User upgrades plan",
    "badge_unlocked": "Badge achievement unlocked",
    "runway_critical": "Cash runway critical",
    "inactive_7d": "No activity for 7 days",
    "inactive_30d": "No activity for 30 days",
    "bank_connected": "Bank account connected",
    "first_decision": "First financial decision made"
}


# ============================================
# SEQUENCE MANAGEMENT
# ============================================

def create_sequence(user_id: int, name: str, trigger_event: str, 
                    steps: List[Dict], plan_scope: str = None,
                    tenant_id: int = None) -> Dict:
    """
    Create a new drip sequence.
    Admin or tenant admin only.
    """
    from backend.app.db.models import DripSequence
    db = SessionLocal()
    try:
        # Validate trigger
        if trigger_event not in TRIGGER_EVENTS:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid trigger. Valid: {list(TRIGGER_EVENTS.keys())}"
            )
        
        # Validate steps
        if not steps or len(steps) == 0:
            raise HTTPException(status_code=400, detail="At least one step required")
        
        for i, step in enumerate(steps):
            if "day" not in step or "subject" not in step or "template" not in step:
                raise HTTPException(
                    status_code=400,
                    detail=f"Step {i} missing required fields (day, subject, template)"
                )
        
        sequence = DripSequence(
            name=name,
            trigger_event=trigger_event,
            steps=json.dumps(steps),
            plan_scope=plan_scope,
            tenant_id=tenant_id
        )
        
        db.add(sequence)
        db.commit()
        db.refresh(sequence)
        
        return {
            "id": sequence.id,
            "name": sequence.name,
            "trigger_event": trigger_event,
            "steps_count": len(steps),
            "created": True
        }
        
    finally:
        db.close()


def list_sequences(user_id: int, tenant_id: int = None) -> List[Dict]:
    """List all drip sequences (filtered by tenant if specified)."""
    from backend.app.db.models import DripSequence
    db = SessionLocal()
    try:
        query = db.query(DripSequence)
        
        if tenant_id:
            # Tenant-scoped: show tenant's + global
            query = query.filter(
                (DripSequence.tenant_id == tenant_id) | 
                (DripSequence.tenant_id == None)
            )
        
        sequences = query.order_by(DripSequence.created_at.desc()).all()
        
        return [{
            "id": s.id,
            "name": s.name,
            "trigger_event": s.trigger_event,
            "trigger_description": TRIGGER_EVENTS.get(s.trigger_event, ""),
            "plan_scope": s.plan_scope,
            "tenant_id": s.tenant_id,
            "is_active": s.is_active,
            "steps_count": len(json.loads(s.steps)) if s.steps else 0,
            "stats": {
                "sent": s.total_sent,
                "opened": s.total_opened,
                "clicked": s.total_clicked,
                "open_rate": round(s.total_opened / s.total_sent * 100, 1) if s.total_sent > 0 else 0,
                "click_rate": round(s.total_clicked / s.total_sent * 100, 1) if s.total_sent > 0 else 0
            },
            "created_at": s.created_at.isoformat() if s.created_at else None
        } for s in sequences]
        
    finally:
        db.close()


def get_sequence(sequence_id: int) -> Dict:
    """Get full sequence details including steps."""
    from backend.app.db.models import DripSequence
    db = SessionLocal()
    try:
        sequence = db.query(DripSequence).filter(DripSequence.id == sequence_id).first()
        if not sequence:
            raise HTTPException(status_code=404, detail="Sequence not found")
        
        return {
            "id": sequence.id,
            "name": sequence.name,
            "description": sequence.description,
            "trigger_event": sequence.trigger_event,
            "trigger_conditions": json.loads(sequence.trigger_conditions) if sequence.trigger_conditions else {},
            "plan_scope": sequence.plan_scope,
            "tenant_id": sequence.tenant_id,
            "steps": json.loads(sequence.steps) if sequence.steps else [],
            "schedule_type": sequence.schedule_type,
            "send_hour": sequence.send_hour,
            "is_active": sequence.is_active,
            "stats": {
                "sent": sequence.total_sent,
                "opened": sequence.total_opened,
                "clicked": sequence.total_clicked
            }
        }
        
    finally:
        db.close()


def update_sequence(sequence_id: int, updates: Dict) -> Dict:
    """Update a drip sequence."""
    from backend.app.db.models import DripSequence
    db = SessionLocal()
    try:
        sequence = db.query(DripSequence).filter(DripSequence.id == sequence_id).first()
        if not sequence:
            raise HTTPException(status_code=404, detail="Sequence not found")
        
        if "name" in updates:
            sequence.name = updates["name"]
        if "description" in updates:
            sequence.description = updates["description"]
        if "steps" in updates:
            sequence.steps = json.dumps(updates["steps"])
        if "is_active" in updates:
            sequence.is_active = updates["is_active"]
        if "plan_scope" in updates:
            sequence.plan_scope = updates["plan_scope"]
        if "schedule_type" in updates:
            sequence.schedule_type = updates["schedule_type"]
        if "send_hour" in updates:
            sequence.send_hour = updates["send_hour"]
        
        db.commit()
        
        return {"status": "updated", "id": sequence_id}
        
    finally:
        db.close()


def delete_sequence(sequence_id: int) -> Dict:
    """Deactivate a drip sequence."""
    from backend.app.db.models import DripSequence
    db = SessionLocal()
    try:
        sequence = db.query(DripSequence).filter(DripSequence.id == sequence_id).first()
        if not sequence:
            raise HTTPException(status_code=404, detail="Sequence not found")
        
        sequence.is_active = False
        db.commit()
        
        return {"status": "deleted", "id": sequence_id}
        
    finally:
        db.close()


# ============================================
# ENROLLMENT & TRIGGERING
# ============================================

def enqueue_drip(user_id: int, event: str, tenant_id: int = None) -> List[Dict]:
    """
    Enqueue a user into matching drip sequences based on event.
    Called when events occur (signup, badge unlocked, etc.)
    """
    from backend.app.db.models import User, UserPlan, DripSequence, DripRecipient
    db = SessionLocal()
    enrolled = []
    
    try:
        # Get user and plan
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return []
        
        plan = db.query(UserPlan).filter(UserPlan.user_id == user_id).first()
        user_plan = plan.plan if plan else "free"
        
        # Find matching sequences
        query = db.query(DripSequence).filter(
            DripSequence.trigger_event == event,
            DripSequence.is_active == True
        )
        
        # Tenant scoping
        if tenant_id:
            query = query.filter(
                (DripSequence.tenant_id == tenant_id) | 
                (DripSequence.tenant_id == None)
            )
        else:
            query = query.filter(DripSequence.tenant_id == None)
        
        sequences = query.all()
        
        for sequence in sequences:
            # Check plan scope
            if sequence.plan_scope:
                allowed_plans = sequence.plan_scope.split(",")
                if user_plan not in allowed_plans:
                    continue
            
            # Check if already enrolled
            existing = db.query(DripRecipient).filter(
                DripRecipient.sequence_id == sequence.id,
                DripRecipient.user_id == user_id,
                DripRecipient.status == "active"
            ).first()
            
            if existing:
                continue
            
            # Calculate first send time
            steps = json.loads(sequence.steps) if sequence.steps else []
            if not steps:
                continue
            
            first_step_day = steps[0].get("day", 0)
            next_send = datetime.utcnow() + timedelta(days=first_step_day)
            next_send = next_send.replace(hour=sequence.send_hour, minute=0, second=0)
            
            # Enroll
            recipient = DripRecipient(
                sequence_id=sequence.id,
                user_id=user_id,
                tenant_id=tenant_id,
                current_step=0,
                next_send_at=next_send
            )
            
            db.add(recipient)
            enrolled.append({
                "sequence_id": sequence.id,
                "sequence_name": sequence.name,
                "next_send_at": next_send.isoformat()
            })
        
        db.commit()
        return enrolled
        
    finally:
        db.close()


def trigger_manual(user_id: int, sequence_id: int, target_user_id: int = None) -> Dict:
    """Manually trigger a sequence for a specific user or self."""
    target = target_user_id or user_id
    
    from backend.app.db.models import DripSequence
    db = SessionLocal()
    try:
        sequence = db.query(DripSequence).filter(
            DripSequence.id == sequence_id,
            DripSequence.is_active == True
        ).first()
        
        if not sequence:
            raise HTTPException(status_code=404, detail="Sequence not found")
        
        # Enqueue
        result = enqueue_drip(target, sequence.trigger_event)
        
        return {
            "status": "triggered",
            "sequence_id": sequence_id,
            "enrolled": len(result) > 0
        }
        
    finally:
        db.close()


# ============================================
# EMAIL DELIVERY
# ============================================

def send_next_step(recipient_id: int) -> Dict:
    """Send the next email step to a recipient."""
    from backend.app.db.models import DripRecipient, DripSequence, User, DripEventLog
    db = SessionLocal()
    try:
        recipient = db.query(DripRecipient).filter(
            DripRecipient.id == recipient_id
        ).first()
        
        if not recipient or recipient.status != "active":
            return {"status": "skipped", "reason": "inactive"}
        
        sequence = db.query(DripSequence).filter(
            DripSequence.id == recipient.sequence_id
        ).first()
        
        if not sequence or not sequence.is_active:
            return {"status": "skipped", "reason": "sequence_inactive"}
        
        user = db.query(User).filter(User.id == recipient.user_id).first()
        if not user:
            return {"status": "skipped", "reason": "user_not_found"}
        
        steps = json.loads(sequence.steps) if sequence.steps else []
        if recipient.current_step >= len(steps):
            # Completed
            recipient.status = "completed"
            recipient.completed_at = datetime.utcnow()
            db.commit()
            return {"status": "completed"}
        
        step = steps[recipient.current_step]
        
        # Personalize template
        template = step.get("template", "")
        template = template.replace("{{name}}", user.name or user.email.split("@")[0])
        template = template.replace("{{email}}", user.email)
        
        # Generate tracking URLs
        email_id = secrets.token_urlsafe(16)
        open_pixel = f"{TRACKING_BASE_URL}/drip/track/open/{email_id}"
        
        # Send email
        result = send_email(
            to_email=user.email,
            subject=step.get("subject", ""),
            html_content=template,
            tracking_pixel=open_pixel
        )
        
        if result["success"]:
            # Log event
            log = DripEventLog(
                recipient_id=recipient.id,
                sequence_id=sequence.id,
                event_type="sent",
                step_index=recipient.current_step,
                email_subject=step.get("subject"),
                email_id=email_id
            )
            db.add(log)
            
            # Update stats
            sequence.total_sent += 1
            recipient.last_sent_at = datetime.utcnow()
            recipient.current_step += 1
            
            # Schedule next step
            if recipient.current_step < len(steps):
                next_step = steps[recipient.current_step]
                days_until = next_step.get("day", 0) - step.get("day", 0)
                recipient.next_send_at = datetime.utcnow() + timedelta(days=max(1, days_until))
            else:
                recipient.status = "completed"
                recipient.completed_at = datetime.utcnow()
            
            db.commit()
            return {"status": "sent", "email_id": email_id}
        else:
            return {"status": "failed", "error": result.get("error")}
        
    finally:
        db.close()


def send_email(to_email: str, subject: str, html_content: str, 
               tracking_pixel: str = None) -> Dict:
    """Send an email via SMTP."""
    try:
        if not SMTP_USER or not SMTP_PASSWORD:
            # Mock send in development
            print(f"[EMAIL] Would send to {to_email}: {subject}")
            return {"success": True, "mock": True}
        
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{FROM_NAME} <{FROM_EMAIL}>"
        msg["To"] = to_email
        
        # Add tracking pixel
        if tracking_pixel:
            html_content += f'<img src="{tracking_pixel}" width="1" height="1" />'
        
        msg.attach(MIMEText(html_content, "html"))
        
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(FROM_EMAIL, to_email, msg.as_string())
        
        return {"success": True}
        
    except Exception as e:
        return {"success": False, "error": str(e)}


# ============================================
# TRACKING
# ============================================

def track_event(event_type: str, email_id: str, 
                ip_address: str = None, user_agent: str = None,
                click_url: str = None) -> Dict:
    """Track email open, click, or unsubscribe."""
    from backend.app.db.models import DripEventLog, DripSequence, DripRecipient
    db = SessionLocal()
    try:
        # Find the sent event by email_id
        sent_log = db.query(DripEventLog).filter(
            DripEventLog.email_id == email_id,
            DripEventLog.event_type == "sent"
        ).first()
        
        if not sent_log:
            return {"status": "not_found"}
        
        # Create tracking event
        log = DripEventLog(
            recipient_id=sent_log.recipient_id,
            sequence_id=sent_log.sequence_id,
            event_type=event_type,
            step_index=sent_log.step_index,
            email_id=email_id,
            ip_address=ip_address,
            user_agent=user_agent,
            click_url=click_url
        )
        db.add(log)
        
        # Update sequence stats
        sequence = db.query(DripSequence).filter(
            DripSequence.id == sent_log.sequence_id
        ).first()
        
        if sequence:
            if event_type == "opened":
                sequence.total_opened += 1
            elif event_type == "clicked":
                sequence.total_clicked += 1
        
        # Handle unsubscribe
        if event_type == "unsubscribed":
            recipient = db.query(DripRecipient).filter(
                DripRecipient.id == sent_log.recipient_id
            ).first()
            if recipient:
                recipient.status = "unsubscribed"
        
        db.commit()
        
        return {"status": "tracked", "event": event_type}
        
    finally:
        db.close()


# ============================================
# METRICS
# ============================================

def get_metrics(tenant_id: int = None, days: int = 30) -> Dict:
    """Get aggregated drip campaign metrics."""
    from backend.app.db.models import DripSequence, DripEventLog
    db = SessionLocal()
    try:
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Get sequences (scoped)
        query = db.query(DripSequence)
        if tenant_id:
            query = query.filter(
                (DripSequence.tenant_id == tenant_id) | 
                (DripSequence.tenant_id == None)
            )
        sequences = query.all()
        
        total_sent = sum(s.total_sent for s in sequences)
        total_opened = sum(s.total_opened for s in sequences)
        total_clicked = sum(s.total_clicked for s in sequences)
        
        # Get recent events
        events_query = db.query(DripEventLog).filter(
            DripEventLog.created_at >= start_date
        )
        
        events = events_query.all()
        
        sent_recent = len([e for e in events if e.event_type == "sent"])
        opened_recent = len([e for e in events if e.event_type == "opened"])
        clicked_recent = len([e for e in events if e.event_type == "clicked"])
        unsubscribed_recent = len([e for e in events if e.event_type == "unsubscribed"])
        
        return {
            "period_days": days,
            "total": {
                "sent": total_sent,
                "opened": total_opened,
                "clicked": total_clicked,
                "open_rate": round(total_opened / total_sent * 100, 1) if total_sent > 0 else 0,
                "click_rate": round(total_clicked / total_sent * 100, 1) if total_sent > 0 else 0
            },
            "recent": {
                "sent": sent_recent,
                "opened": opened_recent,
                "clicked": clicked_recent,
                "unsubscribed": unsubscribed_recent
            },
            "sequences": len(sequences),
            "active_sequences": len([s for s in sequences if s.is_active])
        }
        
    finally:
        db.close()


def get_recipients(sequence_id: int = None, status: str = None, 
                   limit: int = 50) -> List[Dict]:
    """Get drip recipients with progress."""
    from backend.app.db.models import DripRecipient, User, DripSequence
    db = SessionLocal()
    try:
        query = db.query(DripRecipient)
        
        if sequence_id:
            query = query.filter(DripRecipient.sequence_id == sequence_id)
        if status:
            query = query.filter(DripRecipient.status == status)
        
        recipients = query.order_by(
            DripRecipient.enrolled_at.desc()
        ).limit(limit).all()
        
        result = []
        for r in recipients:
            user = db.query(User).filter(User.id == r.user_id).first()
            sequence = db.query(DripSequence).filter(
                DripSequence.id == r.sequence_id
            ).first()
            
            total_steps = len(json.loads(sequence.steps)) if sequence and sequence.steps else 0
            
            result.append({
                "id": r.id,
                "user_email": user.email if user else None,
                "sequence_name": sequence.name if sequence else None,
                "current_step": r.current_step,
                "total_steps": total_steps,
                "progress": round(r.current_step / total_steps * 100) if total_steps > 0 else 0,
                "status": r.status,
                "next_send_at": r.next_send_at.isoformat() if r.next_send_at else None,
                "enrolled_at": r.enrolled_at.isoformat() if r.enrolled_at else None
            })
        
        return result
        
    finally:
        db.close()


# ============================================
# SCHEDULER (to be called by APScheduler/Celery)
# ============================================

def process_pending_drips():
    """
    Process all pending drip emails.
    Called by scheduler every hour.
    """
    from backend.app.db.models import DripRecipient
    db = SessionLocal()
    processed = 0
    
    try:
        pending = db.query(DripRecipient).filter(
            DripRecipient.status == "active",
            DripRecipient.next_send_at <= datetime.utcnow()
        ).limit(100).all()
        
        for recipient in pending:
            result = send_next_step(recipient.id)
            if result.get("status") == "sent":
                processed += 1
        
        return {"processed": processed, "pending": len(pending)}
        
    finally:
        db.close()


# ============================================
# DEFAULT SEQUENCES
# ============================================

DEFAULT_SEQUENCES = [
    {
        "name": "Welcome Onboarding",
        "trigger_event": "signup",
        "steps": [
            {
                "day": 0,
                "subject": "¡Bienvenido a PrescriptoAI! 🎉",
                "template": "<h1>Hola {{name}},</h1><p>Gracias por unirte a PrescriptoAI. Estamos emocionados de ayudarte a optimizar tu inventario y cashflow.</p><p><a href='https://app.prescripto.ai'>Comenzar ahora →</a></p>"
            },
            {
                "day": 2,
                "subject": "¿Has conectado tu primera cuenta bancaria?",
                "template": "<h1>Hola {{name}},</h1><p>Conectar tu cuenta bancaria te permite obtener insights automáticos sobre tu runway y salud financiera.</p><p><a href='https://app.prescripto.ai/cashflow'>Conectar cuenta →</a></p>"
            },
            {
                "day": 7,
                "subject": "Descubre el poder de las predicciones",
                "template": "<h1>{{name}}, tu primer informe está listo</h1><p>Después de una semana de datos, podemos mostrarte predicciones de cashflow y alertas de riesgo.</p><p><a href='https://app.prescripto.ai'>Ver dashboard →</a></p>"
            }
        ]
    },
    {
        "name": "Trial Ending Reminder",
        "trigger_event": "trial_ending",
        "plan_scope": "pro,fintech",
        "steps": [
            {
                "day": 0,
                "subject": "Tu trial termina en 3 días ⏰",
                "template": "<h1>{{name}}, tu trial está por expirar</h1><p>No pierdas acceso a las funciones premium. Actualiza tu plan hoy.</p><p><a href='https://app.prescripto.ai/upgrade'>Actualizar ahora →</a></p>"
            }
        ]
    },
    {
        "name": "Badge Celebration",
        "trigger_event": "badge_unlocked",
        "steps": [
            {
                "day": 0,
                "subject": "🏆 ¡Nuevo logro desbloqueado!",
                "template": "<h1>¡Felicidades {{name}}!</h1><p>Has desbloqueado un nuevo badge en PrescriptoAI. Sigue así para desbloquear más logros.</p><p><a href='https://app.prescripto.ai/achievements'>Ver badges →</a></p>"
            }
        ]
    }
]
