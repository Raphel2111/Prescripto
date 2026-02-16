"""
Email Scheduler for PrescriptoAI Cashflow Intelligence
Automated email alerts using APScheduler
"""

import os
import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.pool import ThreadPoolExecutor
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.orm import relationship

from backend.app.db.database import SessionLocal, Base
# # from backend.app.db.models import User, AlertConfig, CashflowDecision # Moved inside # Moved inside

logger = logging.getLogger(__name__)

# ============================================
# EMAIL LOG MODEL
# ============================================

class EmailLog(Base):
    """Log every email send attempt for metrics and debugging"""
    __tablename__ = "email_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    
    # Email details
    email_type = Column(String(50))  # critical_runway, unsafe_po, weekly_summary, test
    recipient = Column(String(255))
    subject = Column(String(255))
    
    # Status
    status = Column(String(20))  # sent, failed, bounced, opened, clicked
    provider = Column(String(20))  # smtp, sendgrid, ses, console
    message_id = Column(String(255), nullable=True)
    
    # Tracking
    track_id = Column(String(100), unique=True, index=True)
    opened_at = Column(DateTime, nullable=True)
    clicked_at = Column(DateTime, nullable=True)
    click_action = Column(String(50), nullable=True)  # reduce_to_safe, review_order, etc.
    
    # Error handling
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User")


# ============================================
# SCHEDULER CONFIGURATION
# ============================================

class SchedulerConfig:
    """Scheduler settings from environment"""
    
    # Enable/disable scheduler
    ENABLED = os.getenv('SCHEDULER_ENABLED', 'true').lower() == 'true'
    
    # Daily check time (default 9:00 AM)
    DAILY_CHECK_HOUR = int(os.getenv('SCHEDULER_DAILY_HOUR', '9'))
    DAILY_CHECK_MINUTE = int(os.getenv('SCHEDULER_DAILY_MINUTE', '0'))
    
    # Weekly summary day (0=Monday, 6=Sunday)
    WEEKLY_DAY = int(os.getenv('SCHEDULER_WEEKLY_DAY', '0'))  # Monday
    WEEKLY_HOUR = int(os.getenv('SCHEDULER_WEEKLY_HOUR', '9'))
    
    # Retry settings
    MAX_RETRIES = int(os.getenv('SCHEDULER_MAX_RETRIES', '3'))
    RETRY_DELAY_MINUTES = int(os.getenv('SCHEDULER_RETRY_DELAY', '5'))


# ============================================
# SCHEDULER TASKS
# ============================================

def check_critical_runway_for_all_users():
    """
    Daily job: Check all users' runway and send alerts if critical.
    Runs at configured time (default 9:00 AM).
    """
    logger.info("[SCHEDULER] Running daily critical runway check")
    
    from backend.app.db.models import AlertConfig
    db = SessionLocal()
    try:
        from backend.app.api.cashflow import calculate_cashflow_status
        from backend.app.api.email_service import send_critical_runway_alert
        
        # Get all users with email alerts enabled
        configs = db.query(AlertConfig).filter(
            AlertConfig.email_enabled == True,
            AlertConfig.instant_critical == True
        ).all()
        
        alerts_sent = 0
        for config in configs:
            try:
                # Get user's cashflow status
                status = calculate_cashflow_status(config.user_id)
                
                if not status.get("is_configured"):
                    continue
                
                runway = status.get("runway_days", 999)
                
                # Check if runway is critical
                if runway <= config.critical_runway_days:
                    # Calculate depletion date
                    depletion_date = (datetime.now() + timedelta(days=runway)).strftime("%B %d, %Y")
                    
                    cashflow_data = {
                        "bank_balance": status.get("bank_balance", 0),
                        "runway_days": runway,
                        "daily_costs": status.get("daily_costs", 0),
                        "max_safe_purchase": status.get("max_safe_purchase", 0),
                        "depletion_date": depletion_date
                    }
                    
                    result = send_critical_runway_alert(config.user_id, cashflow_data)
                    
                    # Log the send
                    log_email_send(
                        db, config.user_id, "critical_runway",
                        config.email_address, result
                    )
                    
                    if result.get("sent"):
                        alerts_sent += 1
                        
            except Exception as e:
                logger.error(f"[SCHEDULER] Error checking user {config.user_id}: {e}")
        
        logger.info(f"[SCHEDULER] Daily check complete. Alerts sent: {alerts_sent}")
        
    finally:
        db.close()


def send_weekly_summaries():
    """
    Weekly job: Send summary emails to all enabled users.
    Runs at configured day/time (default Monday 9:00 AM).
    """
    logger.info("[SCHEDULER] Running weekly summary job")
    
    from backend.app.db.models import AlertConfig
    db = SessionLocal()
    try:
        from backend.app.api.email_service import send_weekly_summary
        
        # Get all users with weekly summary enabled
        configs = db.query(AlertConfig).filter(
            AlertConfig.email_enabled == True,
            AlertConfig.weekly_summary == True
        ).all()
        
        summaries_sent = 0
        for config in configs:
            try:
                result = send_weekly_summary(config.user_id)
                
                # Log the send
                log_email_send(
                    db, config.user_id, "weekly_summary",
                    config.email_address, result.get("result", result)
                )
                
                if result.get("sent"):
                    summaries_sent += 1
                    
            except Exception as e:
                logger.error(f"[SCHEDULER] Error sending summary to user {config.user_id}: {e}")
        
        logger.info(f"[SCHEDULER] Weekly summaries complete. Sent: {summaries_sent}")
        
    finally:
        db.close()


def send_daily_digest():
    """
    Daily job: Send digest emails to users with daily_digest enabled.
    """
    logger.info("[SCHEDULER] Running daily digest job")
    
    from backend.app.db.models import AlertConfig
    db = SessionLocal()
    try:
        from backend.app.api.notifications import get_decision_metrics
        from backend.app.api.email_service import EmailService, get_base_template
        
        configs = db.query(AlertConfig).filter(
            AlertConfig.email_enabled == True,
            AlertConfig.daily_digest == True
        ).all()
        
        for config in configs:
            try:
                # Get yesterday's metrics
                metrics = get_decision_metrics(config.user_id, days=1)
                
                # Skip if no activity
                if metrics.get("total_decisions", 0) == 0:
                    continue
                
                # Generate simple digest
                html = generate_daily_digest_html(metrics)
                
                result = EmailService.send(
                    config.email_address,
                    f"📋 Daily Digest - {metrics.get('total_decisions', 0)} decisions",
                    html,
                    track_id=f"digest_{config.user_id}_{datetime.utcnow().strftime('%Y%m%d')}"
                )
                
                log_email_send(db, config.user_id, "daily_digest", config.email_address, result)
                
            except Exception as e:
                logger.error(f"[SCHEDULER] Error sending digest to user {config.user_id}: {e}")
        
    finally:
        db.close()


def generate_daily_digest_html(metrics: dict) -> str:
    """Generate HTML for daily digest email"""
    from backend.app.api.email_service import get_base_template
    
    content = f"""
    <div class="header">
        <h1>📋 Daily Activity Digest</h1>
        <p>{datetime.now().strftime('%B %d, %Y')}</p>
    </div>
    <div class="content">
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-value">{metrics.get('total_decisions', 0)}</div>
                <div class="kpi-label">Decisions Today</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-value">{metrics.get('po_created', 0)}</div>
                <div class="kpi-label">POs Created</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-value">{metrics.get('po_reduced_to_safe', 0)}</div>
                <div class="kpi-label">Reduced to Safe</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-value">€{metrics.get('money_saved_by_adjustments', 0):,.0f}</div>
                <div class="kpi-label">Money Saved</div>
            </div>
        </div>
    </div>
    """
    return get_base_template().replace("{content}", content).replace(
        "{dashboard_url}", os.getenv('FRONTEND_URL', 'http://localhost:5173') + '/cashflow'
    ).replace("{settings_url}", os.getenv('FRONTEND_URL', 'http://localhost:5173') + '/cashflow?tab=alerts')


def process_failed_emails():
    """
    Retry job: Attempt to resend failed emails.
    Runs every RETRY_DELAY_MINUTES.
    """
    logger.info("[SCHEDULER] Processing failed emails for retry")
    
    db = SessionLocal()
    try:
        # Get failed emails that haven't exceeded max retries
        failed_logs = db.query(EmailLog).filter(
            EmailLog.status == 'failed',
            EmailLog.retry_count < SchedulerConfig.MAX_RETRIES
        ).all()
        
        for log in failed_logs:
            try:
                # Increment retry count
                log.retry_count += 1
                
                # Attempt resend based on email type
                if log.email_type == 'critical_runway':
                    from backend.app.api.cashflow import calculate_cashflow_status
                    from backend.app.api.email_service import send_critical_runway_alert
                    
                    status = calculate_cashflow_status(log.user_id)
                    if status.get("is_configured"):
                        result = send_critical_runway_alert(log.user_id, status)
                        if result.get("sent"):
                            log.status = 'sent'
                            log.error_message = None
                
                elif log.email_type == 'weekly_summary':
                    from backend.app.api.email_service import send_weekly_summary
                    result = send_weekly_summary(log.user_id)
                    if result.get("sent"):
                        log.status = 'sent'
                        log.error_message = None
                
                db.commit()
                
            except Exception as e:
                log.error_message = str(e)
                db.commit()
                logger.error(f"[SCHEDULER] Retry failed for log {log.id}: {e}")
        
    finally:
        db.close()


# ============================================
# IMMEDIATE ALERTS (called from API)
# ============================================

def trigger_unsafe_po_alert(user_id: int, po_data: dict):
    """
    Trigger immediate alert when unsafe PO is detected.
    Called from POModal when user creates/risks an unsafe order.
    """
    from backend.app.db.models import AlertConfig
    db = SessionLocal()
    try:
        config = db.query(AlertConfig).filter(AlertConfig.user_id == user_id).first()
        
        if not config or not config.email_enabled:
            return {"triggered": False, "reason": "Email not enabled"}
        
        from backend.app.api.email_service import send_unsafe_po_alert
        result = send_unsafe_po_alert(user_id, po_data)
        
        log_email_send(db, user_id, "unsafe_po", config.email_address, result.get("result", result))
        
        return {"triggered": True, "result": result}
        
    finally:
        db.close()


def daily_health_snapshot_job():
    """
    Scheduler job: Save daily health snapshot for all active users.
    Runs at midnight (00:00).
    """
    from backend.app.api.health_tracker import daily_health_snapshot_job as run_snapshots
    return run_snapshots()


# ============================================
# EMAIL LOGGING
# ============================================

def log_email_send(db, user_id: int, email_type: str, recipient: str, result: dict):
    """Log an email send attempt to the database"""
    try:
        log = EmailLog(
            user_id=user_id,
            email_type=email_type,
            recipient=recipient,
            subject="",  # Could be enhanced to capture subject
            status="sent" if result.get("success") else "failed",
            provider=result.get("provider", "unknown"),
            message_id=result.get("message_id"),
            track_id=result.get("track_id"),
            error_message=result.get("error")
        )
        db.add(log)
        db.commit()
    except Exception as e:
        logger.error(f"[SCHEDULER] Failed to log email: {e}")


def record_email_open(track_id: str):
    """Record when an email is opened (called from tracking pixel/webhook)"""
    db = SessionLocal()
    try:
        log = db.query(EmailLog).filter(EmailLog.track_id == track_id).first()
        if log and not log.opened_at:
            log.opened_at = datetime.utcnow()
            log.status = "opened"
            db.commit()
            return True
        return False
    finally:
        db.close()


def record_email_click(track_id: str, action: str = None):
    """Record when an email link is clicked"""
    db = SessionLocal()
    try:
        log = db.query(EmailLog).filter(EmailLog.track_id == track_id).first()
        if log:
            log.clicked_at = datetime.utcnow()
            log.click_action = action
            log.status = "clicked"
            db.commit()
            return True
        return False
    finally:
        db.close()


# ============================================
# METRICS
# ============================================

def get_email_metrics(user_id: int, days: int = 30) -> dict:
    """Get email delivery and engagement metrics"""
    db = SessionLocal()
    try:
        since = datetime.utcnow() - timedelta(days=days)
        
        logs = db.query(EmailLog).filter(
            EmailLog.user_id == user_id,
            EmailLog.created_at >= since
        ).all()
        
        total = len(logs)
        if total == 0:
            return {
                "total_sent": 0,
                "delivery_rate": 100,
                "open_rate": 0,
                "click_rate": 0,
                "by_type": {}
            }
        
        sent = sum(1 for l in logs if l.status in ['sent', 'opened', 'clicked'])
        opened = sum(1 for l in logs if l.opened_at)
        clicked = sum(1 for l in logs if l.clicked_at)
        
        # Group by type
        by_type = {}
        for log in logs:
            if log.email_type not in by_type:
                by_type[log.email_type] = {"sent": 0, "opened": 0, "clicked": 0}
            by_type[log.email_type]["sent"] += 1
            if log.opened_at:
                by_type[log.email_type]["opened"] += 1
            if log.clicked_at:
                by_type[log.email_type]["clicked"] += 1
        
        return {
            "total_sent": total,
            "delivery_rate": round((sent / total) * 100, 1) if total else 100,
            "open_rate": round((opened / sent) * 100, 1) if sent else 0,
            "click_rate": round((clicked / opened) * 100, 1) if opened else 0,
            "by_type": by_type
        }
        
    finally:
        db.close()


# ============================================
# SCHEDULER INSTANCE
# ============================================

scheduler = None

def init_scheduler():
    """Initialize and start the background scheduler"""
    global scheduler
    
    if not SchedulerConfig.ENABLED:
        logger.info("[SCHEDULER] Scheduler disabled via config")
        return None
    
    # Configure scheduler
    jobstores = {
        'default': MemoryJobStore()
    }
    executors = {
        'default': ThreadPoolExecutor(10)
    }
    job_defaults = {
        'coalesce': True,  # Combine multiple missed runs into one
        'max_instances': 1,
        'misfire_grace_time': 3600  # 1 hour grace time for missed jobs
    }
    
    scheduler = BackgroundScheduler(
        jobstores=jobstores,
        executors=executors,
        job_defaults=job_defaults
    )
    
    # Add jobs
    
    # 1. Daily critical runway check
    scheduler.add_job(
        check_critical_runway_for_all_users,
        CronTrigger(
            hour=SchedulerConfig.DAILY_CHECK_HOUR,
            minute=SchedulerConfig.DAILY_CHECK_MINUTE
        ),
        id='daily_critical_check',
        name='Daily Critical Runway Check',
        replace_existing=True
    )
    
    # 2. Daily digest (same time as critical check)
    scheduler.add_job(
        send_daily_digest,
        CronTrigger(
            hour=SchedulerConfig.DAILY_CHECK_HOUR,
            minute=SchedulerConfig.DAILY_CHECK_MINUTE + 5  # 5 min after critical
        ),
        id='daily_digest',
        name='Daily Digest',
        replace_existing=True
    )
    
    # 3. Weekly summary
    scheduler.add_job(
        send_weekly_summaries,
        CronTrigger(
            day_of_week=SchedulerConfig.WEEKLY_DAY,
            hour=SchedulerConfig.WEEKLY_HOUR,
            minute=0
        ),
        id='weekly_summary',
        name='Weekly Summary',
        replace_existing=True
    )
    
    # 4. Retry failed emails every N minutes
    scheduler.add_job(
        process_failed_emails,
        IntervalTrigger(minutes=SchedulerConfig.RETRY_DELAY_MINUTES),
        id='retry_failed_emails',
        name='Retry Failed Emails',
        replace_existing=True
    )
    
    # 5. Daily health snapshot at midnight
    scheduler.add_job(
        daily_health_snapshot_job,
        CronTrigger(hour=0, minute=0),
        id='daily_health_snapshot',
        name='Daily Health Snapshot',
        replace_existing=True
    )
    
    scheduler.start()
    logger.info("[SCHEDULER] Started with jobs: daily_critical_check, daily_digest, weekly_summary, retry_failed_emails, daily_health_snapshot")
    
    return scheduler


def shutdown_scheduler():
    """Gracefully shutdown the scheduler"""
    global scheduler
    if scheduler:
        scheduler.shutdown(wait=True)
        logger.info("[SCHEDULER] Shutdown complete")


def get_scheduler_status():
    """Get current scheduler status and next run times"""
    if not scheduler:
        return {"enabled": False, "running": False, "jobs": []}
    
    jobs = []
    for job in scheduler.get_jobs():
        jobs.append({
            "id": job.id,
            "name": job.name,
            "next_run": job.next_run_time.isoformat() if job.next_run_time else None
        })
    
    return {
        "enabled": SchedulerConfig.ENABLED,
        "running": scheduler.running,
        "jobs": jobs
    }
