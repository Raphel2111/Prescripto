"""
Mobile SDK Backend for PrescriptoAI
Push notifications via APNs (iOS) and FCM (Android)

"Reforzar decisiones críticas en tiempo real.
Mantener engagement continuo sin invadir al usuario."
"""

import os
import json
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from fastapi import HTTPException
from backend.app.db.database import SessionLocal
# from backend.app.db.models import (
#     User, UserPlan, MobileDevice, MobileAlert, CashflowSettings,
#     FinancialHealthSnapshot, Badge, Product
# ) # Moved inside


# ============================================
# CONFIGURATION
# ============================================

# FCM Configuration (Firebase Cloud Messaging - Android)
FCM_SERVER_KEY = os.getenv("FCM_SERVER_KEY", "")
FCM_API_URL = "https://fcm.googleapis.com/fcm/send"

# APNs Configuration (Apple Push Notification service - iOS)
APNS_KEY_ID = os.getenv("APNS_KEY_ID", "")
APNS_TEAM_ID = os.getenv("APNS_TEAM_ID", "")
APNS_BUNDLE_ID = os.getenv("APNS_BUNDLE_ID", "com.prescripto.app")
APNS_USE_SANDBOX = os.getenv("APNS_USE_SANDBOX", "true").lower() == "true"

# Alert Types
ALERT_TYPES = {
    "runway_critical": {"priority": "critical", "icon": "⚠️"},
    "po_unsafe": {"priority": "high", "icon": "🛑"},
    "risk_high": {"priority": "high", "icon": "📉"},
    "risk_critical": {"priority": "critical", "icon": "🚨"},
    "badge_unlocked": {"priority": "normal", "icon": "🏆"},
    "health_improved": {"priority": "low", "icon": "📈"},
    "sync_complete": {"priority": "low", "icon": "✅"}
}


# ============================================
# DEVICE REGISTRATION
# ============================================

def register_device(user_id: int, device_token: str, platform: str, 
                    device_name: str = None) -> Dict:
    """
    Register a mobile device for push notifications.
    Fintech Plan only.
    """
    from backend.app.db.models import UserPlan, MobileDevice
    db = SessionLocal()
    try:
        # Check plan
        plan = db.query(UserPlan).filter(UserPlan.user_id == user_id).first()
        if not plan or plan.plan != "fintech":
            raise HTTPException(
                status_code=403, 
                detail="Mobile SDK requires Fintech Plan"
            )
        
        # Validate platform
        if platform not in ["ios", "android", "web"]:
            raise HTTPException(status_code=400, detail="Invalid platform")
        
        # Check for existing device with same token
        existing = db.query(MobileDevice).filter(
            MobileDevice.device_token == device_token
        ).first()
        
        if existing:
            # Update existing device
            existing.user_id = user_id
            existing.platform = platform
            existing.device_name = device_name
            existing.is_active = True
            existing.last_seen = datetime.utcnow()
            db.commit()
            
            return {
                "device_id": existing.id,
                "status": "updated",
                "message": "Device registration updated"
            }
        
        # Create new device
        device = MobileDevice(
            user_id=user_id,
            device_token=device_token,
            platform=platform,
            device_name=device_name,
            last_seen=datetime.utcnow()
        )
        
        db.add(device)
        db.commit()
        db.refresh(device)
        
        return {
            "device_id": device.id,
            "status": "registered",
            "message": "Device registered successfully"
        }
        
    finally:
        db.close()


def unregister_device(user_id: int, device_id: int) -> Dict:
    """Unregister a device from push notifications."""
    from backend.app.db.models import MobileDevice
    db = SessionLocal()
    try:
        device = db.query(MobileDevice).filter(
            MobileDevice.id == device_id,
            MobileDevice.user_id == user_id
        ).first()
        
        if not device:
            raise HTTPException(status_code=404, detail="Device not found")
        
        device.is_active = False
        db.commit()
        
        return {"status": "unregistered", "device_id": device_id}
        
    finally:
        db.close()


def update_device_preferences(user_id: int, device_id: int, 
                               preferences: Dict) -> Dict:
    """Update notification preferences for a device."""
    from backend.app.db.models import MobileDevice
    db = SessionLocal()
    try:
        device = db.query(MobileDevice).filter(
            MobileDevice.id == device_id,
            MobileDevice.user_id == user_id
        ).first()
        
        if not device:
            raise HTTPException(status_code=404, detail="Device not found")
        
        # Update preferences
        if "alerts_enabled" in preferences:
            device.alerts_enabled = preferences["alerts_enabled"]
        if "badge_alerts" in preferences:
            device.badge_alerts = preferences["badge_alerts"]
        if "critical_only" in preferences:
            device.critical_only = preferences["critical_only"]
        if "quiet_hours_start" in preferences:
            device.quiet_hours_start = preferences["quiet_hours_start"]
        if "quiet_hours_end" in preferences:
            device.quiet_hours_end = preferences["quiet_hours_end"]
        
        db.commit()
        
        return {"status": "updated", "preferences": preferences}
        
    finally:
        db.close()


def list_user_devices(user_id: int) -> List[Dict]:
    """List all registered devices for a user."""
    from backend.app.db.models import MobileDevice
    db = SessionLocal()
    try:
        devices = db.query(MobileDevice).filter(
            MobileDevice.user_id == user_id,
            MobileDevice.is_active == True
        ).all()
        
        return [{
            "id": d.id,
            "platform": d.platform,
            "device_name": d.device_name,
            "alerts_enabled": d.alerts_enabled,
            "critical_only": d.critical_only,
            "last_seen": d.last_seen.isoformat() if d.last_seen else None
        } for d in devices]
        
    finally:
        db.close()


# ============================================
# ALERT MANAGEMENT
# ============================================

def create_alert(user_id: int, alert_type: str, title: str, body: str,
                 data_type: str = None, data_id: int = None, 
                 data_value: float = None, action_url: str = None) -> Dict:
    """Create a new mobile alert."""
    from backend.app.db.models import MobileAlert
    db = SessionLocal()
    try:
        alert_config = ALERT_TYPES.get(alert_type, {"priority": "normal"})
        priority = alert_config["priority"]
        
        # Set expiration (critical alerts expire faster to stay relevant)
        expires_in = 24 if priority == "critical" else 72
        expires_at = datetime.utcnow() + timedelta(hours=expires_in)
        
        alert = MobileAlert(
            user_id=user_id,
            alert_type=alert_type,
            priority=priority,
            title=title,
            body=body,
            data_type=data_type,
            data_id=data_id,
            data_value=data_value,
            action_url=action_url,
            expires_at=expires_at
        )
        
        db.add(alert)
        db.commit()
        db.refresh(alert)
        
        # Trigger push notification
        push_to_user(user_id, alert)
        
        return {
            "alert_id": alert.id,
            "type": alert_type,
            "priority": priority,
            "created": True
        }
        
    finally:
        db.close()


def get_user_alerts(user_id: int, include_read: bool = False, 
                    limit: int = 20) -> List[Dict]:
    """Get alerts for a user."""
    from backend.app.db.models import MobileAlert
    db = SessionLocal()
    try:
        query = db.query(MobileAlert).filter(
            MobileAlert.user_id == user_id,
            MobileAlert.expires_at > datetime.utcnow()
        )
        
        if not include_read:
            query = query.filter(MobileAlert.is_read == False)
        
        alerts = query.order_by(
            MobileAlert.created_at.desc()
        ).limit(limit).all()
        
        return [{
            "id": a.id,
            "type": a.alert_type,
            "priority": a.priority,
            "title": a.title,
            "body": a.body,
            "is_read": a.is_read,
            "action_url": a.action_url,
            "data": {
                "type": a.data_type,
                "id": a.data_id,
                "value": a.data_value
            } if a.data_type else None,
            "created_at": a.created_at.isoformat() if a.created_at else None
        } for a in alerts]
        
    finally:
        db.close()


def acknowledge_alert(user_id: int, alert_id: int) -> Dict:
    """Mark an alert as read."""
    from backend.app.db.models import MobileAlert
    db = SessionLocal()
    try:
        alert = db.query(MobileAlert).filter(
            MobileAlert.id == alert_id,
            MobileAlert.user_id == user_id
        ).first()
        
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        alert.is_read = True
        alert.read_at = datetime.utcnow()
        db.commit()
        
        return {"status": "acknowledged", "alert_id": alert_id}
        
    finally:
        db.close()


def acknowledge_all_alerts(user_id: int) -> Dict:
    """Mark all alerts as read."""
    from backend.app.db.models import MobileAlert
    db = SessionLocal()
    try:
        count = db.query(MobileAlert).filter(
            MobileAlert.user_id == user_id,
            MobileAlert.is_read == False
        ).update({"is_read": True, "read_at": datetime.utcnow()})
        
        db.commit()
        
        return {"status": "acknowledged", "count": count}
        
    finally:
        db.close()


def get_unread_count(user_id: int) -> int:
    """Get count of unread alerts."""
    from backend.app.db.models import MobileAlert
    db = SessionLocal()
    try:
        return db.query(MobileAlert).filter(
            MobileAlert.user_id == user_id,
            MobileAlert.is_read == False,
            MobileAlert.expires_at > datetime.utcnow()
        ).count()
    finally:
        db.close()


# ============================================
# PUSH NOTIFICATION DELIVERY
# ============================================

def push_to_user(user_id: int, alert: MobileAlert) -> Dict:
    """Send push notification to all user devices."""
    from backend.app.db.models import MobileDevice
    db = SessionLocal()
    try:
        devices = db.query(MobileDevice).filter(
            MobileDevice.user_id == user_id,
            MobileDevice.is_active == True,
            MobileDevice.alerts_enabled == True
        ).all()
        
        results = []
        for device in devices:
            # Check critical_only preference
            if device.critical_only and alert.priority not in ["critical", "high"]:
                continue
            
            # Check quiet hours
            if device.quiet_hours_start and device.quiet_hours_end:
                current_hour = datetime.utcnow().hour
                if device.quiet_hours_start <= current_hour or current_hour < device.quiet_hours_end:
                    if alert.priority != "critical":  # Allow critical alerts
                        continue
            
            # Send based on platform
            if device.platform == "ios":
                result = send_apns(device, alert)
            elif device.platform == "android":
                result = send_fcm(device, alert)
            else:
                result = {"status": "skipped", "platform": device.platform}
            
            results.append(result)
        
        # Mark as pushed
        alert.is_pushed = True
        alert.pushed_at = datetime.utcnow()
        db.commit()
        
        return {"devices_notified": len(results), "results": results}
        
    finally:
        db.close()


def send_apns(device: MobileDevice, alert: MobileAlert) -> Dict:
    """
    Send push notification via Apple Push Notification service.
    In production, use a library like `apns2` or `aioapns`.
    """
    try:
        # APNs payload structure
        payload = {
            "aps": {
                "alert": {
                    "title": alert.title,
                    "body": alert.body
                },
                "badge": 1,
                "sound": "default" if alert.priority in ["critical", "high"] else None,
                "content-available": 1
            },
            "alert_id": alert.id,
            "alert_type": alert.alert_type,
            "action_url": alert.action_url
        }
        
        # In production: Use APNs library
        # For now, log and return mock success
        print(f"[APNs] Would send to {device.device_token[:20]}...: {alert.title}")
        
        return {
            "status": "sent",
            "platform": "ios",
            "device_id": device.id
        }
        
    except Exception as e:
        return {"status": "error", "platform": "ios", "error": str(e)}


def send_fcm(device: MobileDevice, alert: MobileAlert) -> Dict:
    """
    Send push notification via Firebase Cloud Messaging.
    In production, use `firebase-admin` library.
    """
    try:
        # FCM payload structure
        payload = {
            "to": device.device_token,
            "notification": {
                "title": alert.title,
                "body": alert.body,
                "icon": ALERT_TYPES.get(alert.alert_type, {}).get("icon", "📢"),
                "click_action": alert.action_url
            },
            "data": {
                "alert_id": str(alert.id),
                "alert_type": alert.alert_type,
                "priority": alert.priority
            },
            "priority": "high" if alert.priority in ["critical", "high"] else "normal"
        }
        
        # In production: Use FCM library
        # For now, log and return mock success
        print(f"[FCM] Would send to {device.device_token[:20]}...: {alert.title}")
        
        return {
            "status": "sent",
            "platform": "android",
            "device_id": device.id
        }
        
    except Exception as e:
        return {"status": "error", "platform": "android", "error": str(e)}


# ============================================
# ALERT GENERATORS (Integration with existing systems)
# ============================================

def check_and_create_alerts(user_id: int) -> List[Dict]:
    """
    Check user's financial status and create appropriate alerts.
    Called by scheduler or after data updates.
    """
    from backend.app.db.models import CashflowSettings, FinancialHealthSnapshot
    db = SessionLocal()
    alerts_created = []
    
    try:
        # Get cashflow settings
        settings = db.query(CashflowSettings).filter(
            CashflowSettings.user_id == user_id
        ).first()
        
        if settings and settings.monthly_fixed_costs > 0:
            daily_cost = settings.monthly_fixed_costs / 30
            runway = settings.bank_balance / daily_cost if daily_cost > 0 else 365
            
            # Critical runway alert
            if runway < 30:
                result = create_alert(
                    user_id=user_id,
                    alert_type="runway_critical",
                    title="⚠️ Runway crítico",
                    body=f"Solo {int(runway)} días de runway restantes. Revisa tu cashflow.",
                    data_type="cashflow",
                    data_value=runway,
                    action_url="/cashflow"
                )
                alerts_created.append(result)
        
        # Get latest health score
        snapshot = db.query(FinancialHealthSnapshot).filter(
            FinancialHealthSnapshot.user_id == user_id
        ).order_by(FinancialHealthSnapshot.date.desc()).first()
        
        if snapshot:
            if snapshot.health_score < 20:
                result = create_alert(
                    user_id=user_id,
                    alert_type="risk_critical",
                    title="🚨 Riesgo financiero crítico",
                    body=f"Tu health score es {snapshot.health_score}. Toma acción inmediata.",
                    data_type="health",
                    data_value=snapshot.health_score,
                    action_url="/"
                )
                alerts_created.append(result)
            elif snapshot.health_score < 40:
                result = create_alert(
                    user_id=user_id,
                    alert_type="risk_high",
                    title="📉 Riesgo financiero alto",
                    body=f"Tu health score bajó a {snapshot.health_score}. Revisa tus finanzas.",
                    data_type="health",
                    data_value=snapshot.health_score,
                    action_url="/"
                )
                alerts_created.append(result)
        
        return alerts_created
        
    finally:
        db.close()


def create_badge_alert(user_id: int, badge_type: str, level: int) -> Dict:
    """Create an alert for badge unlock."""
    badge_names = {
        "first_decision": "Primera Decisión",
        "cash_saver": "Cash Saver",
        "health_improver": "Health Improver",
        "consistent_user": "Usuario Consistente",
        "inventory_master": "Inventory Master",
        "risk_avoider": "Risk Avoider"
    }
    
    name = badge_names.get(badge_type, badge_type.replace("_", " ").title())
    
    return create_alert(
        user_id=user_id,
        alert_type="badge_unlocked",
        title=f"🏆 ¡{name} Nivel {level}!",
        body=f"Has desbloqueado el badge {name} nivel {level}. ¡Sigue así!",
        data_type="badge",
        data_id=level,
        action_url="/achievements"
    )


def create_po_unsafe_alert(user_id: int, sku: str, amount: float, 
                           max_safe: float) -> Dict:
    """Create an alert for unsafe PO."""
    return create_alert(
        user_id=user_id,
        alert_type="po_unsafe",
        title="🛑 PO excede límite seguro",
        body=f"La orden para {sku} (€{amount:,.0f}) supera tu max safe purchase (€{max_safe:,.0f}).",
        data_type="po",
        data_value=amount,
        action_url="/inventory"
    )


# ============================================
# SDK CLIENT (JavaScript/React Native wrapper spec)
# ============================================

SDK_SPEC = """
// PrescriptoAI Mobile SDK - React Native / Expo

import PrescriptoSDK from '@prescripto/mobile-sdk';

// Initialize
PrescriptoSDK.init({
    apiKey: 'psc_xxx',
    environment: 'production'
});

// Register device for push notifications
await PrescriptoSDK.registerDevice({
    token: fcmToken,  // or apnsToken
    platform: 'android'  // or 'ios'
});

// Get active alerts
const alerts = await PrescriptoSDK.getAlerts({ includeRead: false });

// Acknowledge an alert
await PrescriptoSDK.acknowledgeAlert(alertId);

// Subscribe to specific events
PrescriptoSDK.subscribe('runway_critical', (alert) => {
    // Handle critical runway alert
    showLocalNotification(alert);
});

// Update preferences
await PrescriptoSDK.updatePreferences({
    criticalOnly: true,
    quietHoursStart: 22,
    quietHoursEnd: 7
});

// Sync data
const data = await PrescriptoSDK.sync();
// Returns: { cashflow, health, badges, alerts }
"""
