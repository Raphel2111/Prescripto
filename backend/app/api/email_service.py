"""
Email Service for PrescriptoAI Cashflow Intelligence
Supports SMTP, SendGrid, and AWS SES
"""

import os
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import Optional, Dict, List
from backend.app.db.database import SessionLocal
# from backend.app.db.models import AlertConfig, CashflowDecision # Moved inside

logger = logging.getLogger(__name__)

# ============================================
# EMAIL CONFIGURATION
# ============================================

class EmailConfig:
    """Email service configuration - reads from environment"""
    
    # Provider: 'smtp', 'sendgrid', 'ses', or 'console' (for dev/testing)
    PROVIDER = os.getenv('EMAIL_PROVIDER', 'console')
    
    # SMTP settings
    SMTP_HOST = os.getenv('SMTP_HOST', 'smtp.gmail.com')
    SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
    SMTP_USER = os.getenv('SMTP_USER', '')
    SMTP_PASSWORD = os.getenv('SMTP_PASSWORD', '')
    SMTP_USE_TLS = os.getenv('SMTP_USE_TLS', 'true').lower() == 'true'
    
    # SendGrid
    SENDGRID_API_KEY = os.getenv('SENDGRID_API_KEY', '')
    
    # AWS SES
    AWS_REGION = os.getenv('AWS_REGION', 'eu-west-1')
    AWS_ACCESS_KEY = os.getenv('AWS_ACCESS_KEY_ID', '')
    AWS_SECRET_KEY = os.getenv('AWS_SECRET_ACCESS_KEY', '')
    
    # Sender
    FROM_EMAIL = os.getenv('EMAIL_FROM', 'alerts@prescriptoai.com')
    FROM_NAME = os.getenv('EMAIL_FROM_NAME', 'PrescriptoAI Alerts')


# ============================================
# EMAIL TEMPLATES
# ============================================

def get_base_template() -> str:
    """Base HTML template for all emails"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f5f5; margin: 0; padding: 20px; }
            .container { max-width: 600px; margin: 0 auto; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
            .header { background: linear-gradient(135deg, #3b82f6, #6366f1); color: white; padding: 24px; text-align: center; }
            .header h1 { margin: 0; font-size: 24px; }
            .header p { margin: 8px 0 0; opacity: 0.9; }
            .content { padding: 24px; }
            .kpi-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 16px 0; }
            .kpi-card { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 16px; text-align: center; }
            .kpi-value { font-size: 24px; font-weight: bold; color: #1e293b; }
            .kpi-label { font-size: 12px; color: #64748b; margin-top: 4px; }
            .alert-critical { background: #fef2f2; border: 1px solid #fecaca; color: #dc2626; padding: 16px; border-radius: 8px; margin: 16px 0; }
            .alert-warning { background: #fffbeb; border: 1px solid #fde68a; color: #d97706; padding: 16px; border-radius: 8px; margin: 16px 0; }
            .btn { display: inline-block; padding: 12px 24px; background: #3b82f6; color: white; text-decoration: none; border-radius: 8px; font-weight: 600; margin: 8px 4px; }
            .btn-success { background: #22c55e; }
            .btn-warning { background: #f59e0b; }
            .footer { background: #f8fafc; padding: 16px 24px; text-align: center; font-size: 12px; color: #64748b; }
            table.data { width: 100%; border-collapse: collapse; margin: 16px 0; }
            table.data th, table.data td { padding: 12px; text-align: left; border-bottom: 1px solid #e2e8f0; }
            table.data th { background: #f8fafc; font-weight: 600; color: #475569; }
            .risk-low { color: #22c55e; }
            .risk-medium { color: #f59e0b; }
            .risk-high { color: #f97316; }
            .risk-critical { color: #dc2626; }
        </style>
    </head>
    <body>
        <div class="container">
            {content}
            <div class="footer">
                <p>PrescriptoAI Cashflow Intelligence</p>
                <p><a href="{dashboard_url}">Open Dashboard</a> | <a href="{settings_url}">Manage Alerts</a></p>
            </div>
        </div>
    </body>
    </html>
    """


def render_critical_runway_alert(data: Dict) -> str:
    """Critical runway alert email"""
    content = f"""
    <div class="header" style="background: linear-gradient(135deg, #dc2626, #b91c1c);">
        <h1>⚠️ Critical Cash Runway Alert</h1>
        <p>Immediate attention required</p>
    </div>
    <div class="content">
        <div class="alert-critical">
            <strong>Critical:</strong> Your cash runway is only <strong>{data['runway_days']} days</strong>.
            At current burn rate, funds will be depleted by <strong>{data['depletion_date']}</strong>.
        </div>
        
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-value">€{data['bank_balance']:,.0f}</div>
                <div class="kpi-label">Current Balance</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-value">{data['runway_days']}</div>
                <div class="kpi-label">Days of Runway</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-value">€{data['daily_costs']:,.0f}</div>
                <div class="kpi-label">Daily Burn</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-value">€{data['max_safe_purchase']:,.0f}</div>
                <div class="kpi-label">Max Safe Purchase</div>
            </div>
        </div>
        
        <h3>Recommended Actions</h3>
        <ul>
            <li>Review and reduce pending purchase orders</li>
            <li>Postpone non-critical inventory replenishment</li>
            <li>Consider faster-payment options for outstanding invoices</li>
        </ul>
        
        <div style="text-align: center; margin-top: 24px;">
            <a href="{data['dashboard_url']}" class="btn">Review Cashflow</a>
        </div>
    </div>
    """
    return get_base_template().replace("{content}", content).replace(
        "{dashboard_url}", data.get('dashboard_url', '#')
    ).replace("{settings_url}", data.get('settings_url', '#'))


def render_unsafe_po_alert(data: Dict) -> str:
    """PO exceeds safe purchase limit alert"""
    content = f"""
    <div class="header" style="background: linear-gradient(135deg, #f59e0b, #d97706);">
        <h1>📦 Purchase Order Exceeds Safe Limit</h1>
        <p>Financial review recommended</p>
    </div>
    <div class="content">
        <div class="alert-warning">
            A purchase order of <strong>€{data['order_cost']:,.0f}</strong> exceeds your max safe purchase limit 
            of <strong>€{data['max_safe_purchase']:,.0f}</strong>.
        </div>
        
        <h3>Impact Analysis</h3>
        <table class="data">
            <tr>
                <th>Metric</th>
                <th>Before</th>
                <th>After</th>
            </tr>
            <tr>
                <td>Bank Balance</td>
                <td>€{data['balance_before']:,.0f}</td>
                <td>€{data['balance_after']:,.0f}</td>
            </tr>
            <tr>
                <td>Runway (days)</td>
                <td>{data['runway_before']}</td>
                <td>{data['runway_after']}</td>
            </tr>
            <tr>
                <td>Risk Level</td>
                <td>-</td>
                <td class="risk-{data['risk_level'].lower()}">{data['risk_level']}</td>
            </tr>
        </table>
        
        <div style="text-align: center; margin-top: 24px;">
            <a href="{data['reduce_url']}" class="btn btn-success">Reduce to Safe (€{data['safe_amount']:,.0f})</a>
            <a href="{data['review_url']}" class="btn btn-warning">Review Order</a>
        </div>
    </div>
    """
    return get_base_template().replace("{content}", content).replace(
        "{dashboard_url}", data.get('dashboard_url', '#')
    ).replace("{settings_url}", data.get('settings_url', '#'))


def render_weekly_summary(data: Dict) -> str:
    """Weekly cashflow summary digest"""
    decisions_html = ""
    for d in data.get('recent_decisions', [])[:5]:
        decisions_html += f"""
        <tr>
            <td>{d['date']}</td>
            <td>{d['type']}</td>
            <td>€{d['amount']:,.0f}</td>
            <td class="risk-{d['risk'].lower()}">{d['risk']}</td>
        </tr>
        """
    
    content = f"""
    <div class="header">
        <h1>📊 Weekly Cashflow Summary</h1>
        <p>{data['period']}</p>
    </div>
    <div class="content">
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-value">€{data['current_balance']:,.0f}</div>
                <div class="kpi-label">Current Balance</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-value">{data['runway_days']}</div>
                <div class="kpi-label">Days Runway</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-value">{data['total_pos']}</div>
                <div class="kpi-label">POs This Week</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-value">€{data['money_saved']:,.0f}</div>
                <div class="kpi-label">Saved by Adjustments</div>
            </div>
        </div>
        
        <h3>Recent Decisions</h3>
        <table class="data">
            <tr>
                <th>Date</th>
                <th>Action</th>
                <th>Amount</th>
                <th>Risk</th>
            </tr>
            {decisions_html if decisions_html else '<tr><td colspan="4" style="text-align:center;">No decisions this week</td></tr>'}
        </table>
        
        <h3>Week Highlights</h3>
        <ul>
            <li>Adjustment rate: <strong>{data['adjustment_rate']}%</strong></li>
            <li>Alerts responded to: <strong>{data['alerts_responded']}</strong> of {data['total_alerts']}</li>
            <li>Risk level: <span class="risk-{data['risk_level'].lower()}">{data['risk_level']}</span></li>
        </ul>
        
        <div style="text-align: center; margin-top: 24px;">
            <a href="{data['dashboard_url']}" class="btn">View Full Report</a>
        </div>
    </div>
    """
    return get_base_template().replace("{content}", content).replace(
        "{dashboard_url}", data.get('dashboard_url', '#')
    ).replace("{settings_url}", data.get('settings_url', '#'))


# ============================================
# EMAIL SENDING
# ============================================

class EmailService:
    """Email service with multiple provider support"""
    
    @staticmethod
    def send(to_email: str, subject: str, html_content: str, track_id: str = None) -> Dict:
        """Send email using configured provider"""
        provider = EmailConfig.PROVIDER
        
        result = {
            "success": False,
            "provider": provider,
            "track_id": track_id,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        try:
            if provider == 'console':
                # Development: just log to console
                logger.info(f"[EMAIL] To: {to_email}")
                logger.info(f"[EMAIL] Subject: {subject}")
                logger.info(f"[EMAIL] Content length: {len(html_content)} chars")
                result["success"] = True
                result["message"] = "Logged to console (dev mode)"
                
            elif provider == 'smtp':
                result = EmailService._send_smtp(to_email, subject, html_content)
                
            elif provider == 'sendgrid':
                result = EmailService._send_sendgrid(to_email, subject, html_content, track_id)
                
            elif provider == 'ses':
                result = EmailService._send_ses(to_email, subject, html_content)
                
            else:
                result["error"] = f"Unknown provider: {provider}"
                
        except Exception as e:
            logger.error(f"Email send error: {e}")
            result["error"] = str(e)
            
        # Log the send attempt
        EmailService._log_send(to_email, subject, result)
        
        return result
    
    @staticmethod
    def _send_smtp(to_email: str, subject: str, html_content: str) -> Dict:
        """Send via SMTP"""
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = f"{EmailConfig.FROM_NAME} <{EmailConfig.FROM_EMAIL}>"
        msg['To'] = to_email
        
        # Attach HTML content
        msg.attach(MIMEText(html_content, 'html'))
        
        # Connect and send
        with smtplib.SMTP(EmailConfig.SMTP_HOST, EmailConfig.SMTP_PORT) as server:
            if EmailConfig.SMTP_USE_TLS:
                server.starttls()
            if EmailConfig.SMTP_USER:
                server.login(EmailConfig.SMTP_USER, EmailConfig.SMTP_PASSWORD)
            server.sendmail(EmailConfig.FROM_EMAIL, to_email, msg.as_string())
        
        return {"success": True, "provider": "smtp"}
    
    @staticmethod
    def _send_sendgrid(to_email: str, subject: str, html_content: str, track_id: str = None) -> Dict:
        """Send via SendGrid API"""
        try:
            from sendgrid import SendGridAPIClient
            from sendgrid.helpers.mail import Mail, TrackingSettings, OpenTracking, ClickTracking
            
            message = Mail(
                from_email=(EmailConfig.FROM_EMAIL, EmailConfig.FROM_NAME),
                to_emails=to_email,
                subject=subject,
                html_content=html_content
            )
            
            # Enable tracking
            tracking = TrackingSettings()
            tracking.open_tracking = OpenTracking(enable=True)
            tracking.click_tracking = ClickTracking(enable=True)
            message.tracking_settings = tracking
            
            # Add custom args for tracking
            if track_id:
                message.custom_args = {"track_id": track_id}
            
            sg = SendGridAPIClient(EmailConfig.SENDGRID_API_KEY)
            response = sg.send(message)
            
            return {
                "success": response.status_code in [200, 201, 202],
                "provider": "sendgrid",
                "status_code": response.status_code,
                "message_id": response.headers.get('X-Message-Id')
            }
            
        except ImportError:
            return {"success": False, "error": "sendgrid package not installed"}
    
    @staticmethod
    def _send_ses(to_email: str, subject: str, html_content: str) -> Dict:
        """Send via AWS SES"""
        try:
            import boto3
            
            client = boto3.client(
                'ses',
                region_name=EmailConfig.AWS_REGION,
                aws_access_key_id=EmailConfig.AWS_ACCESS_KEY,
                aws_secret_access_key=EmailConfig.AWS_SECRET_KEY
            )
            
            response = client.send_email(
                Source=f"{EmailConfig.FROM_NAME} <{EmailConfig.FROM_EMAIL}>",
                Destination={'ToAddresses': [to_email]},
                Message={
                    'Subject': {'Data': subject},
                    'Body': {'Html': {'Data': html_content}}
                }
            )
            
            return {
                "success": True,
                "provider": "ses",
                "message_id": response['MessageId']
            }
            
        except ImportError:
            return {"success": False, "error": "boto3 package not installed"}
    
    @staticmethod
    def _log_send(to_email: str, subject: str, result: Dict):
        """Log email send attempt to database"""
        db = SessionLocal()
        try:
            # Could add EmailLog model for detailed tracking
            # For now, just log to console
            status = "SUCCESS" if result.get("success") else "FAILED"
            logger.info(f"[EMAIL {status}] {subject} -> {to_email}")
        finally:
            db.close()


# ============================================
# ALERT TRIGGERS
# ============================================

def send_critical_runway_alert(user_id: int, cashflow_data: Dict) -> Dict:
    """Send critical runway alert if conditions met"""
    from backend.app.db.models import AlertConfig
    db = SessionLocal()
    try:
        config = db.query(AlertConfig).filter(AlertConfig.user_id == user_id).first()
        if not config or not config.email_enabled or not config.email_address:
            return {"sent": False, "reason": "Email not configured"}
        
        if not config.instant_critical:
            return {"sent": False, "reason": "Instant critical alerts disabled"}
        
        # Prepare data
        data = {
            **cashflow_data,
            "dashboard_url": f"{os.getenv('FRONTEND_URL', 'http://localhost:5173')}/cashflow",
            "settings_url": f"{os.getenv('FRONTEND_URL', 'http://localhost:5173')}/cashflow?tab=alerts"
        }
        
        html = render_critical_runway_alert(data)
        result = EmailService.send(
            config.email_address,
            f"⚠️ Critical: Only {data['runway_days']} days of runway remaining",
            html,
            track_id=f"critical_{user_id}_{datetime.utcnow().strftime('%Y%m%d')}"
        )
        
        return {"sent": result.get("success", False), "result": result}
        
    finally:
        db.close()


def send_unsafe_po_alert(user_id: int, po_data: Dict) -> Dict:
    """Send alert when PO exceeds safe limit"""
    from backend.app.db.models import AlertConfig
    db = SessionLocal()
    try:
        config = db.query(AlertConfig).filter(AlertConfig.user_id == user_id).first()
        if not config or not config.email_enabled or not config.email_address:
            return {"sent": False, "reason": "Email not configured"}
        
        data = {
            **po_data,
            "dashboard_url": f"{os.getenv('FRONTEND_URL', 'http://localhost:5173')}/dashboard",
            "settings_url": f"{os.getenv('FRONTEND_URL', 'http://localhost:5173')}/cashflow?tab=alerts",
            "reduce_url": f"{os.getenv('FRONTEND_URL', 'http://localhost:5173')}/dashboard?action=reduce",
            "review_url": f"{os.getenv('FRONTEND_URL', 'http://localhost:5173')}/dashboard"
        }
        
        html = render_unsafe_po_alert(data)
        result = EmailService.send(
            config.email_address,
            f"📦 PO €{po_data['order_cost']:,.0f} exceeds safe limit",
            html,
            track_id=f"unsafe_po_{user_id}_{datetime.utcnow().strftime('%Y%m%d%H%M')}"
        )
        
        return {"sent": result.get("success", False), "result": result}
        
    finally:
        db.close()


def send_weekly_summary(user_id: int) -> Dict:
    """Send weekly summary email"""
    from backend.app.api.notifications import generate_weekly_summary, get_decision_metrics
    from backend.app.db.models import AlertConfig, CashflowDecision
    
    db = SessionLocal()
    try:
        config = db.query(AlertConfig).filter(AlertConfig.user_id == user_id).first()
        if not config or not config.email_enabled or not config.email_address:
            return {"sent": False, "reason": "Email not configured"}
        
        if not config.weekly_summary:
            return {"sent": False, "reason": "Weekly summary disabled"}
        
        # Get summary data
        summary = generate_weekly_summary(user_id)
        metrics = get_decision_metrics(user_id, days=7)
        
        # Get recent decisions for email
        decisions = db.query(CashflowDecision).filter(
            CashflowDecision.user_id == user_id
        ).order_by(CashflowDecision.created_at.desc()).limit(5).all()
        
        recent_decisions = [
            {
                "date": d.created_at.strftime("%m/%d"),
                "type": d.decision_type.replace("_", " ").title(),
                "amount": d.order_cost,
                "risk": d.risk_level
            }
            for d in decisions
        ]
        
        data = {
            "period": "Last 7 Days",
            "current_balance": summary.get("current_balance", 0),
            "runway_days": summary.get("current_runway", 0),
            "total_pos": metrics.get("po_created", 0) + metrics.get("po_reduced_to_safe", 0),
            "money_saved": metrics.get("money_saved_by_adjustments", 0),
            "adjustment_rate": metrics.get("adjustment_rate_pct", 0),
            "alerts_responded": metrics.get("alerts_viewed", 0),
            "total_alerts": metrics.get("alerts_viewed", 0) + metrics.get("alerts_dismissed", 0),
            "risk_level": summary.get("risk_level", "LOW"),
            "recent_decisions": recent_decisions,
            "dashboard_url": f"{os.getenv('FRONTEND_URL', 'http://localhost:5173')}/cashflow",
            "settings_url": f"{os.getenv('FRONTEND_URL', 'http://localhost:5173')}/cashflow?tab=alerts"
        }
        
        html = render_weekly_summary(data)
        result = EmailService.send(
            config.email_address,
            f"📊 Weekly Cashflow Summary - €{data['current_balance']:,.0f} balance",
            html,
            track_id=f"weekly_{user_id}_{datetime.utcnow().strftime('%Y%m%d')}"
        )
        
        # Update last sent timestamp
        if result.get("success"):
            config.last_weekly_sent = datetime.utcnow()
            db.commit()
        
        return {"sent": result.get("success", False), "result": result}
        
    finally:
        db.close()
