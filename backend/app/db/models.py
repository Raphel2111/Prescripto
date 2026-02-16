from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Enum, Boolean, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base
import enum

class RecommendationType(str, enum.Enum):
    REORDER = "REORDER"
    PROMO = "PROMO"
    MARKDOWN = "MARKDOWN"

class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    contact_email = Column(String, nullable=True)
    lead_time_days = Column(Integer, default=7) 
    country = Column(String, nullable=True)
    
    products = relationship("Product", back_populates="supplier")

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    full_name = Column(String, nullable=True)
    is_active = Column(Integer, default=1)
    role = Column(String, default="free") # free, pro, admin
    stripe_customer_id = Column(String, nullable=True)

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    sku = Column(String, unique=True, index=True)
    category = Column(String)
    price = Column(Float)
    cost = Column(Float)
    
    # Multi-tenant scoping
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True) # Check nullable to avoid migration crash if existing rows, but we reset DB so it's fine.
    # Actually, for clean DB, nullable=False is better, but safer as True for now.

    
    sales = relationship("Sale", back_populates="product")
    inventory = relationship("Inventory", back_populates="product", uselist=False)
    
    # New Supplier Relationship
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=True)
    supplier = relationship("Supplier", back_populates="products")

class Sale(Base):
    __tablename__ = "sales"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"))
    date = Column(DateTime, default=datetime.utcnow)
    qty = Column(Integer)
    revenue = Column(Float)
    customer_id = Column(String, index=True, nullable=True) # For RFM Analysis

    product = relationship("Product", back_populates="sales")

class Inventory(Base):
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), unique=True)
    stock_level = Column(Integer)
    
    # New: Dynamic Inventory Settings
    reorder_point = Column(Integer) # Can be auto-calculated or override
    max_stock = Column(Integer)
    lead_time_override = Column(Integer, nullable=True) # If different from Supplier default
    safety_stock = Column(Integer, default=10)

    product = relationship("Product", back_populates="inventory")

class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"))
    type = Column(String) # RecommendationType
    action = Column(String)
    priority = Column(String)
    reason = Column(String)
    expected_impact = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)


class FinancialSettings(Base):
    """
    Stores user's financial configuration for Cashflow Intelligence.
    MVP: Manual input, no bank integration.
    """
    __tablename__ = "financial_settings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    
    # Core financial inputs
    bank_balance = Column(Float, default=0.0)           # Current cash in bank (€)
    monthly_fixed_costs = Column(Float, default=0.0)    # Rent, salaries, SaaS, etc.
    average_margin = Column(Float, default=35.0)        # Gross margin % 
    logistics_cost_per_unit = Column(Float, default=2.5) # Avg shipping cost per unit
    
    # Metadata
    updated_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User")


class CashflowDecision(Base):
    """
    Tracks every financial decision made in the system.
    Used for analytics, learning, and compliance.
    """
    __tablename__ = "cashflow_decisions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    
    # Decision details
    decision_type = Column(String)  # PO_CREATED, PO_REDUCED_SAFE, PO_RISK_ACCEPTED, ALERT_VIEWED, ALERT_DISMISSED
    
    # Financial context at decision time
    order_cost = Column(Float, default=0.0)
    balance_before = Column(Float, default=0.0)
    balance_after = Column(Float, default=0.0)
    runway_before = Column(Float, default=0.0)
    runway_after = Column(Float, default=0.0)
    risk_level = Column(String)  # LOW, MEDIUM, HIGH, CRITICAL
    
    # Order details (if applicable)
    sku_count = Column(Integer, default=0)
    original_qty = Column(Integer, default=0)  # Before reduction
    final_qty = Column(Integer, default=0)     # After reduction (if reduced)
    
    # Alert details (if applicable)
    alert_type = Column(String, nullable=True)  # CRITICAL_RUNWAY, HIGH_RISK, etc.
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User")


class AlertConfig(Base):
    """
    User preferences for cashflow alerts and notifications.
    """
    __tablename__ = "alert_configs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    
    # Email settings
    email_enabled = Column(Boolean, default=True)
    email_address = Column(String, nullable=True)
    
    # Alert thresholds
    critical_runway_days = Column(Integer, default=14)
    warning_runway_days = Column(Integer, default=30)
    
    # Notification frequency
    daily_digest = Column(Boolean, default=False)
    weekly_summary = Column(Boolean, default=True)
    instant_critical = Column(Boolean, default=True)
    
    # Last notification sent
    last_daily_sent = Column(DateTime, nullable=True)
    last_weekly_sent = Column(DateTime, nullable=True)
    
    updated_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User")


class FinancialHealthSnapshot(Base):
    """Daily snapshot of financial health score for historical tracking."""
    __tablename__ = "financial_health_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    
    # Risk Score breakdown
    score = Column(Integer)  # 0-100
    liquidity = Column(Integer)  # 0-100
    runway = Column(Integer)  # 0-100
    pressure = Column(Integer)  # 0-100 (purchase pressure)
    exposure = Column(Integer)  # 0-100 (inventory exposure)
    
    # Raw financial data for reference
    bank_balance = Column(Float, nullable=True)
    runway_days = Column(Integer, nullable=True)
    
    # Event trigger (null = daily snapshot)
    trigger_event = Column(String, nullable=True)  # PO_CREATED, PO_REDUCED_SAFE, PO_RISK_ACCEPTED, DAILY
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    user = relationship("User")


class DecisionValueLog(Base):
    """
    Tracks the financial value of each protective decision.
    "This Decision Saved You €X" - Contabilidad emocional positiva.
    """
    __tablename__ = "decision_value_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    
    # Decision context
    decision_type = Column(String)  # PO_REDUCED_SAFE, PO_CANCELLED
    decision_id = Column(Integer, nullable=True)  # Link to CashflowDecision if exists
    
    # Financial impact
    original_po_amount = Column(Float)  # What they were about to spend
    final_po_amount = Column(Float)     # What they actually spent (0 if cancelled)
    cash_saved = Column(Float)          # original - final
    
    # Extended metrics
    runway_saved_days = Column(Float)   # cash_saved / daily_cost
    risk_before = Column(Integer, nullable=True)  # Risk Score before
    risk_after = Column(Integer, nullable=True)   # Risk Score after
    risk_reduction = Column(Integer, nullable=True)  # before - after
    
    # Context details
    sku_count = Column(Integer, default=0)
    supplier_name = Column(String, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    user = relationship("User")


class UserPlan(Base):
    """
    User subscription plan management.
    Plans: free, pro, fintech
    """
    __tablename__ = "user_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, index=True)
    
    plan = Column(String, default="free")  # free, pro, fintech
    status = Column(String, default="active")  # active, trial, expired, cancelled
    
    # Billing
    stripe_subscription_id = Column(String, nullable=True)
    price_monthly = Column(Float, default=0)
    
    # Dates
    started_at = Column(DateTime, default=datetime.utcnow)
    trial_ends_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    
    # Usage tracking
    sku_count = Column(Integer, default=0)
    api_calls_month = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User")


class OnboardingProgress(Base):
    """
    Track user onboarding steps.
    Completing onboarding unlocks full dashboard.
    """
    __tablename__ = "onboarding_progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, index=True)
    
    # Steps
    step_data_upload = Column(Boolean, default=False)
    step_cashflow_config = Column(Boolean, default=False)
    step_alerts_config = Column(Boolean, default=False)
    
    # Metadata
    completed_at = Column(DateTime, nullable=True)
    skipped = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User")


# ============================================
# BANKING SYNC MODELS
# ============================================

class BankAccount(Base):
    """
    Bank accounts for cashflow tracking.
    Supports: manual, mock, plaid, truelayer
    
    "Connecting the financial blood of the business 
    to the inventory brain."
    """
    __tablename__ = "bank_accounts"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    name = Column(String(100), nullable=False)  # "Main Account", "Business Checking"
    provider = Column(String(50), default="manual")  # manual | mock | plaid | truelayer
    account_type = Column(String(50), default="checking")  # checking | savings | credit
    
    balance = Column(Float, default=0.0)
    currency = Column(String(10), default="EUR")
    
    is_primary = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    
    # Connection details (for real banking later)
    external_id = Column(String(255), nullable=True)  # Plaid/TrueLayer account ID
    institution_name = Column(String(100), nullable=True)  # "Santander", "BBVA"
    institution_logo = Column(String(255), nullable=True)
    
    last_sync = Column(DateTime, nullable=True)
    sync_status = Column(String(50), default="ok")  # ok | error | pending
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User")
    transactions = relationship("BankTransaction", back_populates="account", cascade="all, delete-orphan")


class BankTransaction(Base):
    """
    Bank transactions for cash flow history.
    Used for reconciliation and forecasting.
    """
    __tablename__ = "bank_transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    bank_account_id = Column(Integer, ForeignKey("bank_accounts.id"), nullable=False)
    
    amount = Column(Float, nullable=False)
    type = Column(String(20), nullable=False)  # debit | credit
    
    description = Column(String(255), nullable=True)
    category = Column(String(100), nullable=True)  # payroll | supplies | sales | other
    
    date = Column(DateTime, nullable=False)
    
    # Source tracking
    is_simulated = Column(Boolean, default=False)
    external_id = Column(String(255), nullable=True)  # Plaid transaction ID
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    account = relationship("BankAccount", back_populates="transactions")


# ============================================
# BADGES & ACHIEVEMENTS
# ============================================

class Badge(Base):
    """
    User achievements/badges for positive reinforcement.
    
    "Not empty gamification - reinforcement of correct financial decisions."
    """
    __tablename__ = "badges"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    badge_type = Column(String(50), nullable=False)  # safe_starter, smart_saver, etc.
    level = Column(Integer, default=1)  # Badge level (1-5)
    
    # Progress tracking
    progress = Column(Float, default=0.0)  # Progress toward next level (0-100)
    times_achieved = Column(Integer, default=1)  # How many times earned
    
    # Value tracking (for display)
    value_snapshot = Column(Float, nullable=True)  # €X saved when earned
    
    unlocked_at = Column(DateTime, default=datetime.utcnow)
    last_upgraded_at = Column(DateTime, nullable=True)
    
    user = relationship("User")


# ============================================
# PUBLIC API KEYS
# ============================================

class APIKey(Base):
    """
    API Keys for external integrations.
    Fintech Plan only.
    
    "The API is an extension of the platform, not a replacement for the dashboard."
    """
    __tablename__ = "api_keys"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    name = Column(String(100), nullable=False)  # "ERP Integration", "Mobile App"
    key_prefix = Column(String(10), nullable=False)  # First 8 chars for display
    key_hash = Column(String(256), nullable=False)  # SHA-256 hash of full key
    
    # Scopes
    scopes = Column(String(500), default="read_inventory,read_cashflow,read_health")
    
    # Rate limiting
    rate_limit = Column(Integer, default=1000)  # Requests per hour
    
    # Usage tracking
    request_count = Column(Integer, default=0)
    last_used_at = Column(DateTime, nullable=True)
    last_ip = Column(String(50), nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True)
    expires_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    revoked_at = Column(DateTime, nullable=True)
    
    user = relationship("User")


class APILog(Base):
    """Audit log for API requests."""
    __tablename__ = "api_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    api_key_id = Column(Integer, ForeignKey("api_keys.id"), nullable=False)
    
    endpoint = Column(String(100), nullable=False)
    method = Column(String(10), nullable=False)
    status_code = Column(Integer, nullable=False)
    response_time_ms = Column(Integer, nullable=True)
    
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(255), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)


# ============================================
# MOBILE SDK
# ============================================

class MobileDevice(Base):
    """
    Registered mobile devices for push notifications.
    Supports APNs (iOS) and FCM (Android).
    """
    __tablename__ = "mobile_devices"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    device_token = Column(String(500), nullable=False)  # APNs/FCM token
    platform = Column(String(20), nullable=False)  # ios, android, web
    device_name = Column(String(100), nullable=True)  # "iPhone 15 Pro"
    
    # Notification preferences
    alerts_enabled = Column(Boolean, default=True)
    badge_alerts = Column(Boolean, default=True)
    critical_only = Column(Boolean, default=False)
    quiet_hours_start = Column(Integer, nullable=True)  # 22 = 10pm
    quiet_hours_end = Column(Integer, nullable=True)    # 7 = 7am
    
    # Status
    is_active = Column(Boolean, default=True)
    last_seen = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User")


class MobileAlert(Base):
    """
    Alerts to be pushed to mobile devices.
    Types: runway_critical, po_unsafe, risk_high, badge_unlocked
    """
    __tablename__ = "mobile_alerts"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    alert_type = Column(String(50), nullable=False)  # runway_critical, po_unsafe, etc.
    priority = Column(String(20), default="normal")  # critical, high, normal, low
    
    title = Column(String(200), nullable=False)
    body = Column(String(500), nullable=False)
    
    # Associated data
    data_type = Column(String(50), nullable=True)  # po, cashflow, badge
    data_id = Column(Integer, nullable=True)
    data_value = Column(Float, nullable=True)
    
    # Status
    is_read = Column(Boolean, default=False)
    is_pushed = Column(Boolean, default=False)
    pushed_at = Column(DateTime, nullable=True)
    read_at = Column(DateTime, nullable=True)
    
    # Action URL for deep linking
    action_url = Column(String(255), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)
    
    user = relationship("User")


# ============================================
# WEBHOOKS
# ============================================

class WebhookSubscription(Base):
    """
    Webhook endpoint subscriptions for real-time event notifications.
    Fintech Plan only.
    """
    __tablename__ = "webhook_subscriptions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    name = Column(String(100), nullable=False)  # "ERP Integration"
    url = Column(String(500), nullable=False)   # https://api.client.com/webhooks
    secret = Column(String(100), nullable=False)  # For HMAC signing
    
    # Subscribed events (comma-separated)
    events = Column(String(500), default="po_created,runway_critical,badge_unlocked")
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Rate limiting
    max_retries = Column(Integer, default=3)
    retry_delay_seconds = Column(Integer, default=60)
    
    # Stats
    total_sent = Column(Integer, default=0)
    total_failed = Column(Integer, default=0)
    last_triggered = Column(DateTime, nullable=True)
    last_success = Column(DateTime, nullable=True)
    last_failure = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User")


class WebhookLog(Base):
    """
    Log of webhook delivery attempts.
    Used for debugging and retry logic.
    """
    __tablename__ = "webhook_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    subscription_id = Column(Integer, ForeignKey("webhook_subscriptions.id"), nullable=False, index=True)
    
    event_type = Column(String(50), nullable=False)
    payload = Column(Text, nullable=False)  # JSON payload
    
    # Delivery status
    status = Column(String(20), default="pending")  # pending, sent, failed, retrying
    response_code = Column(Integer, nullable=True)
    response_body = Column(Text, nullable=True)
    
    # Retry tracking
    attempt = Column(Integer, default=1)
    next_retry = Column(DateTime, nullable=True)
    
    # Timing
    sent_at = Column(DateTime, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    subscription = relationship("WebhookSubscription")


# ============================================
# MULTI-TENANT
# ============================================

class Tenant(Base):
    """
    Tenant/Agency for multi-tenant support.
    Each tenant has isolated data and billing.
    """
    __tablename__ = "tenants"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    slug = Column(String(50), unique=True, index=True)  # URL-friendly
    
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Settings (JSON)
    settings = Column(Text, default="{}")  # {features, limits, branding}
    
    # Billing
    stripe_customer_id = Column(String(100), nullable=True)
    stripe_subscription_id = Column(String(100), nullable=True)
    plan = Column(String(20), default="free")  # free, agency, enterprise
    max_users = Column(Integer, default=5)
    
    # Status
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    owner = relationship("User", foreign_keys=[owner_id])


class TenantUser(Base):
    """
    User membership in a tenant with role.
    Roles: admin, manager, viewer
    """
    __tablename__ = "tenant_users"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    role = Column(String(20), default="viewer")  # admin, manager, viewer
    
    # Current active tenant for this user
    is_active_tenant = Column(Boolean, default=False)
    
    # Permissions (JSON override)
    permissions = Column(Text, nullable=True)
    
    invited_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    invited_at = Column(DateTime, default=datetime.utcnow)
    accepted_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    tenant = relationship("Tenant")
    user = relationship("User", foreign_keys=[user_id])


class TenantInvite(Base):
    """
    Pending invitations to join a tenant.
    """
    __tablename__ = "tenant_invites"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    
    email = Column(String(255), nullable=False)
    role = Column(String(20), default="viewer")
    
    token = Column(String(100), unique=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    
    invited_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    is_accepted = Column(Boolean, default=False)
    accepted_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    tenant = relationship("Tenant")


# ============================================
# EMAIL DRIP CAMPAIGNS
# ============================================

class DripSequence(Base):
    """
    Drip email sequence definition.
    Multi-tenant aware with plan scope.
    """
    __tablename__ = "drip_sequences"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(String(500), nullable=True)
    
    # Trigger conditions (JSON)
    trigger_event = Column(String(50), nullable=False)  # signup, trial_start, badge_unlocked, etc.
    trigger_conditions = Column(Text, default="{}")  # {"plan": "pro", "days_since_signup": 3}
    
    # Scope
    plan_scope = Column(String(100), nullable=True)  # free,pro,fintech or null=all
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=True)  # null = global
    
    # Sequence steps (JSON array)
    steps = Column(Text, nullable=False)  # [{"day": 0, "subject": "", "template": ""}]
    
    # Schedule
    schedule_type = Column(String(20), default="triggered")  # triggered, daily, weekly
    send_hour = Column(Integer, default=9)  # UTC hour
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Stats
    total_sent = Column(Integer, default=0)
    total_opened = Column(Integer, default=0)
    total_clicked = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DripRecipient(Base):
    """
    User enrolled in a drip sequence.
    Tracks progress through the sequence.
    """
    __tablename__ = "drip_recipients"
    
    id = Column(Integer, primary_key=True, index=True)
    sequence_id = Column(Integer, ForeignKey("drip_sequences.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=True)
    
    # Progress
    current_step = Column(Integer, default=0)
    next_send_at = Column(DateTime, nullable=True)
    
    # Status
    status = Column(String(20), default="active")  # active, completed, paused, unsubscribed
    
    # Tracking
    enrolled_at = Column(DateTime, default=datetime.utcnow)
    last_sent_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    sequence = relationship("DripSequence")
    user = relationship("User")


class DripEventLog(Base):
    """
    Track email events: sent, opened, clicked, unsubscribed.
    """
    __tablename__ = "drip_event_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    recipient_id = Column(Integer, ForeignKey("drip_recipients.id"), nullable=False, index=True)
    sequence_id = Column(Integer, ForeignKey("drip_sequences.id"), nullable=False)
    
    event_type = Column(String(20), nullable=False)  # sent, opened, clicked, unsubscribed
    step_index = Column(Integer, default=0)
    
    # Email details
    email_subject = Column(String(255), nullable=True)
    email_id = Column(String(100), nullable=True)  # External provider ID
    
    # Click tracking
    click_url = Column(String(500), nullable=True)
    
    # Metadata
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(255), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    recipient = relationship("DripRecipient")


# ============================================
# AUDIT LOG / COMPLIANCE
# ============================================

class AuditLog(Base):
    """
    Audit log for compliance (GDPR, SOC2).
    Tracks all critical user and system actions.
    """
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Actor
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=True, index=True)
    
    # Action
    action = Column(String(100), nullable=False, index=True)  # login, plan_change, payment, etc.
    resource_type = Column(String(50), nullable=True)  # user, order, bank_account, webhook
    resource_id = Column(Integer, nullable=True)
    
    # Metadata (encrypted for sensitive data)
    event_metadata = Column(Text, default="{}")  # JSON: {before, after, details}
    
    # Request context
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(255), nullable=True)
    request_id = Column(String(100), nullable=True)  # Correlation ID
    
    # Severity
    severity = Column(String(20), default="info")  # info, warning, critical, security
    
    # Timestamp
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id])


class AuditRetentionPolicy(Base):
    """
    Configurable retention policies for audit logs.
    """
    __tablename__ = "audit_retention_policies"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=True)  # null = global
    
    # Policy
    severity_threshold = Column(String(20), default="info")  # Keep logs >= this severity
    retention_days = Column(Integer, default=365)  # Days to keep
    
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# ============================================
# WHITE-LABEL BRANDING
# ============================================

class TenantBrand(Base):
    """
    White-label branding configuration per tenant.
    Controls visual customization across platform, emails, and PDFs.
    """
    __tablename__ = "tenant_brands"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), unique=True, nullable=False, index=True)
    
    # Logo
    logo_url = Column(String(500), nullable=True)
    logo_light_url = Column(String(500), nullable=True)  # For dark backgrounds
    favicon_url = Column(String(500), nullable=True)
    
    # Colors
    primary_color = Column(String(20), default="#6366f1")  # Indigo
    secondary_color = Column(String(20), default="#8b5cf6")  # Purple
    accent_color = Column(String(20), default="#22c55e")  # Green
    background_color = Column(String(20), default="#f8fafc")
    text_color = Column(String(20), default="#1e293b")
    
    # Typography
    font_family = Column(String(100), default="Inter")
    heading_font = Column(String(100), nullable=True)
    
    # Email customization
    email_header_html = Column(Text, nullable=True)
    email_footer_html = Column(Text, nullable=True)
    email_primary_color = Column(String(20), nullable=True)
    
    # PDF customization
    pdf_header_html = Column(Text, nullable=True)
    pdf_footer_html = Column(Text, nullable=True)
    pdf_watermark = Column(String(255), nullable=True)
    
    # Custom CSS (advanced)
    custom_css = Column(Text, nullable=True)
    
    # Company info for docs
    company_name = Column(String(100), nullable=True)
    company_address = Column(String(255), nullable=True)
    company_website = Column(String(255), nullable=True)
    support_email = Column(String(100), nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    tenant = relationship("Tenant")


# ============================================
# A/B TESTING ENGINE
# ============================================

class ABTest(Base):
    """
    A/B Test definition.
    Compares two variants (A/B) to optimize a metric.
    """
    __tablename__ = "ab_tests"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=True)  # null = global
    
    name = Column(String(100), nullable=False)
    description = Column(String(500), nullable=True)
    slug = Column(String(50), unique=True, index=True)
    
    # Configuration
    variant_a_config = Column(Text, default="{}")  # JSON
    variant_b_config = Column(Text, default="{}")  # JSON
    traffic_allocation = Column(Integer, default=50)  # % to Variant B
    
    # Status
    is_active = Column(Boolean, default=True)
    start_date = Column(DateTime, default=datetime.utcnow)
    end_date = Column(DateTime, nullable=True)
    
    # Metrics
    target_metric = Column(String(50), nullable=True)  # click_rate, conversion_rate
    
    created_at = Column(DateTime, default=datetime.utcnow)


class ABTestAssignment(Base):
    """
    Tracks which variant a user is assigned to.
    """
    __tablename__ = "ab_test_assignments"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    abtest_id = Column(Integer, ForeignKey("ab_tests.id"), nullable=False, index=True)
    
    variant = Column(String(1), nullable=False)  # 'A' or 'B'
    assigned_at = Column(DateTime, default=datetime.utcnow)


class ABTestResult(Base):
    """
    Tracks conversion events for A/B tests.
    """
    __tablename__ = "ab_test_results"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    abtest_id = Column(Integer, ForeignKey("ab_tests.id"), nullable=False, index=True)
    
    variant = Column(String(1), nullable=False)  # 'A' or 'B'
    metric_type = Column(String(50), nullable=False)  # opened, clicked, converted
    value = Column(Float, default=1.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)


# ============================================
# ANOMALY DETECTION (SPRINT 18)
# ============================================

class Anomaly(Base):
    """
    Detected anomalies in system behavior (Financial/Inventory).
    """
    __tablename__ = "anomalies"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Classification
    domain = Column(String(50), nullable=False)  # cashflow, inventory, security
    category = Column(String(50), nullable=False)  # spike, drop, outlier, pattern
    
    # Details
    description = Column(String(255), nullable=False)
    severity = Column(String(20), default="medium")  # low, medium, high, critical
    score = Column(Float, default=0.0)  # Z-score or probability
    
    # Data context
    metric_name = Column(String(100), nullable=True)
    metric_value = Column(Float, nullable=True)
    expected_value = Column(Float, nullable=True)
    
    # Status
    is_resolved = Column(Boolean, default=False)
    resolution_type = Column(String(50), nullable=True)  # false_positive, acknowledged, fixed
    resolved_at = Column(DateTime, nullable=True)
    resolved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    tenant = relationship("Tenant")














