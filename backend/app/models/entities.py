"""Relational SQLAlchemy models for JARVIS WebGrowth AI.

Strict separation: automated test traffic is always flagged with
`is_test_traffic=True` and linked to `browser_test_executions`.
"""
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=False, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    users = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False)
    notification_preferences = Column(
        JSON,
        default=lambda: {
            "downtime_alerts": True,
            "failed_test_alerts": True,
            "seo_alerts": True,
            "traffic_spike_alerts": True,
            "job_completion_alerts": True,
        },
        nullable=False,
    )
    ai_preferences = Column(
        JSON,
        default=lambda: {"provider": "auto", "ollama_model": ""},
        nullable=False,
    )
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    role = relationship("Role", back_populates="users")
    websites = relationship("Website", back_populates="owner", cascade="all, delete-orphan")
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    conversations = relationship("AIConversation", back_populates="user", cascade="all, delete-orphan")


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="refresh_tokens")


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Website(Base):
    __tablename__ = "websites"
    __table_args__ = (
        UniqueConstraint("owner_id", "domain", name="uq_owner_domain"),
        Index("ix_websites_owner_status", "owner_id", "status"),
    )

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    url = Column(String(500), nullable=False)
    domain = Column(String(255), nullable=False, index=True)
    description = Column(Text, default="", nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    is_authorized_for_testing = Column(Boolean, default=False, nullable=False)
    status = Column(String(32), default="unknown", nullable=False)  # online, offline, degraded, unknown
    last_http_status = Column(Integer, nullable=True)
    last_response_time_ms = Column(Float, nullable=True)
    last_checked_at = Column(DateTime(timezone=True), nullable=True)
    tracking_key = Column(String(64), unique=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    owner = relationship("User", back_populates="websites")
    verifications = relationship(
        "WebsiteVerification", back_populates="website", cascade="all, delete-orphan"
    )
    test_jobs = relationship(
        "BrowserTestJob", back_populates="website", cascade="all, delete-orphan"
    )
    traffic_events = relationship(
        "TrafficEvent", back_populates="website", cascade="all, delete-orphan"
    )
    seo_reports = relationship(
        "SEOReport", back_populates="website", cascade="all, delete-orphan"
    )


class WebsiteVerification(Base):
    __tablename__ = "website_verifications"

    id = Column(Integer, primary_key=True, index=True)
    website_id = Column(Integer, ForeignKey("websites.id", ondelete="CASCADE"), nullable=False, index=True)
    method = Column(String(32), nullable=False)  # meta_tag, well_known_file, dns_txt
    token = Column(String(128), nullable=False, unique=True)
    verified = Column(Boolean, default=False, nullable=False)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    last_error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    website = relationship("Website", back_populates="verifications")


class BrowserTestJob(Base):
    __tablename__ = "browser_test_jobs"

    id = Column(Integer, primary_key=True, index=True)
    website_id = Column(Integer, ForeignKey("websites.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(160), nullable=False)
    target_path = Column(String(500), default="/", nullable=False)
    scenario = Column(String(64), default="navigation_check", nullable=False)
    # navigation_check, link_audit, form_validation, performance_load, responsive_viewport
    viewport_width = Column(Integer, default=1280, nullable=False)
    viewport_height = Column(Integer, default=720, nullable=False)
    device_profile = Column(String(64), default="desktop", nullable=False)  # desktop, tablet, mobile
    schedule_cron = Column(String(64), nullable=True)
    timeout_seconds = Column(Integer, default=30, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    config = Column(JSON, default=dict, nullable=False)
    last_run_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    website = relationship("Website", back_populates="test_jobs")
    executions = relationship(
        "BrowserTestExecution", back_populates="job", cascade="all, delete-orphan"
    )


class BrowserTestExecution(Base):
    __tablename__ = "browser_test_executions"
    __table_args__ = (Index("ix_exec_job_created", "job_id", "created_at"),)

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("browser_test_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    website_id = Column(Integer, ForeignKey("websites.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(32), default="queued", nullable=False)
    # queued, running, passed, failed, cancelled, error
    engine = Column(String(32), default="http_isolated_worker", nullable=False)
    is_test_traffic = Column(Boolean, default=True, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_ms = Column(Float, nullable=True)
    http_status = Column(Integer, nullable=True)
    pages_checked = Column(Integer, default=0, nullable=False)
    errors_found = Column(Integer, default=0, nullable=False)
    screenshot_path = Column(String(500), nullable=True)
    logs = Column(JSON, default=list, nullable=False)
    summary = Column(Text, default="", nullable=False)
    cancel_requested = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    job = relationship("BrowserTestJob", back_populates="executions")
    results = relationship(
        "TestResult", back_populates="execution", cascade="all, delete-orphan"
    )


class TestResult(Base):
    __tablename__ = "test_results"

    id = Column(Integer, primary_key=True, index=True)
    execution_id = Column(
        Integer, ForeignKey("browser_test_executions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    check_name = Column(String(160), nullable=False)
    category = Column(String(64), nullable=False)  # availability, navigation, links, forms, performance, security
    status = Column(String(16), nullable=False)  # pass, fail, warn, skipped
    message = Column(Text, default="", nullable=False)
    metric_value = Column(Float, nullable=True)
    metric_unit = Column(String(32), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    execution = relationship("BrowserTestExecution", back_populates="results")


class TrafficEvent(Base):
    __tablename__ = "traffic_events"
    __table_args__ = (
        Index("ix_traffic_website_test_created", "website_id", "is_test_traffic", "created_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    website_id = Column(Integer, ForeignKey("websites.id", ondelete="CASCADE"), nullable=False, index=True)
    execution_id = Column(
        Integer, ForeignKey("browser_test_executions.id", ondelete="SET NULL"), nullable=True
    )
    session_id = Column(String(128), nullable=False, index=True)
    is_test_traffic = Column(Boolean, default=False, nullable=False, index=True)
    data_source = Column(String(32), default="tracker", nullable=False)  # tracker, automated_test, manual_import
    source_channel = Column(String(32), default="direct", nullable=False)
    # organic, referral, social, direct, paid, email, automated_test
    referrer = Column(String(500), default="", nullable=False)
    landing_page = Column(String(500), default="/", nullable=False)
    user_agent = Column(String(500), default="", nullable=False)
    device_category = Column(String(32), default="unknown", nullable=False)  # desktop, mobile, tablet, bot, unknown
    country = Column(String(64), default="Unknown", nullable=False)
    duration_seconds = Column(Float, default=0.0, nullable=False)
    pages_viewed = Column(Integer, default=1, nullable=False)
    is_conversion = Column(Boolean, default=False, nullable=False)
    conversion_event = Column(String(100), nullable=True)
    request_rate_per_min = Column(Float, default=1.0, nullable=False)
    ip_hash = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    website = relationship("Website", back_populates="traffic_events")
    classification = relationship(
        "TrafficClassification", back_populates="traffic_event", uselist=False, cascade="all, delete-orphan"
    )


class TrafficClassification(Base):
    __tablename__ = "traffic_classifications"

    id = Column(Integer, primary_key=True, index=True)
    traffic_event_id = Column(
        Integer, ForeignKey("traffic_events.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    label = Column(String(32), nullable=False, index=True)
    # likely_human, suspicious_automated, known_test_bot, possible_crawler
    confidence_score = Column(Float, nullable=False)  # 0.0 to 1.0
    quality_score = Column(Float, nullable=False)  # 0.0 to 100.0
    is_anomaly = Column(Boolean, default=False, nullable=False)
    model_version = Column(String(64), default="hybrid-sklearn-v1", nullable=False)
    reasons = Column(JSON, default=list, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    traffic_event = relationship("TrafficEvent", back_populates="classification")


class SEOReport(Base):
    __tablename__ = "seo_reports"

    id = Column(Integer, primary_key=True, index=True)
    website_id = Column(Integer, ForeignKey("websites.id", ondelete="CASCADE"), nullable=False, index=True)
    audited_url = Column(String(500), nullable=False)
    overall_score = Column(Integer, default=0, nullable=False)
    title = Column(String(500), nullable=True)
    title_length = Column(Integer, default=0, nullable=False)
    meta_description = Column(Text, nullable=True)
    meta_description_length = Column(Integer, default=0, nullable=False)
    headings_summary = Column(JSON, default=dict, nullable=False)
    images_missing_alt = Column(Integer, default=0, nullable=False)
    total_links = Column(Integer, default=0, nullable=False)
    broken_links = Column(JSON, default=list, nullable=False)
    has_robots_txt = Column(Boolean, default=False, nullable=False)
    has_sitemap_xml = Column(Boolean, default=False, nullable=False)
    response_time_ms = Column(Float, default=0.0, nullable=False)
    page_size_kb = Column(Float, default=0.0, nullable=False)
    keyword_suggestions = Column(JSON, default=list, nullable=False)
    issues = Column(JSON, default=list, nullable=False)
    recommendations = Column(JSON, default=list, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    website = relationship("Website", back_populates="seo_reports")


class AIConversation(Base):
    __tablename__ = "ai_conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    website_id = Column(Integer, ForeignKey("websites.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(200), default="Growth Strategy Session", nullable=False)
    provider = Column(String(32), default="local_analyst", nullable=False)
    model_name = Column(String(100), default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="conversations")
    messages = relationship(
        "AIMessage", back_populates="conversation", cascade="all, delete-orphan", order_by="AIMessage.id"
    )


class AIMessage(Base):
    __tablename__ = "ai_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(
        Integer, ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role = Column(String(16), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    provider_used = Column(String(32), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    conversation = relationship("AIConversation", back_populates="messages")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    website_id = Column(Integer, ForeignKey("websites.id", ondelete="SET NULL"), nullable=True)
    category = Column(String(32), nullable=False)
    # downtime, failed_test, seo_issue, traffic_spike, job_complete, system
    severity = Column(String(16), default="info", nullable=False)  # info, warning, critical
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(64), nullable=False)
    resource_id = Column(String(64), nullable=True)
    ip_address = Column(String(64), nullable=True)
    details = Column(JSON, default=dict, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class SimulationExperiment(Base):
    """Controlled load-test / virtual session experiment (strictly labeled load_test)."""
    __tablename__ = "simulation_experiments"

    id = Column(Integer, primary_key=True, index=True)
    website_id = Column(Integer, ForeignKey("websites.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(160), nullable=False)
    status = Column(String(32), default="queued", nullable=False, index=True)
    # queued, running, paused, completed, stopped, failed
    traffic_type = Column(String(32), default="load_test", nullable=False)  # always load_test
    virtual_session_count = Column(Integer, default=5, nullable=False)
    concurrent_browsers = Column(Integer, default=2, nullable=False)
    test_duration_seconds = Column(Integer, default=15, nullable=False)
    request_rate_per_min = Column(Integer, default=30, nullable=False)
    ramp_up_seconds = Column(Integer, default=2, nullable=False)
    cooldown_seconds = Column(Integer, default=2, nullable=False)
    page_sequence = Column(JSON, default=lambda: ["/"], nullable=False)

    # Measured results (never mixed with real_visitor analytics)
    completed_sessions = Column(Integer, default=0, nullable=False)
    total_requests = Column(Integer, default=0, nullable=False)
    failed_requests = Column(Integer, default=0, nullable=False)
    requests_per_second = Column(Float, default=0.0, nullable=False)
    avg_response_time_ms = Column(Float, default=0.0, nullable=False)
    error_rate_percent = Column(Float, default=0.0, nullable=False)
    status_code_distribution = Column(JSON, default=dict, nullable=False)
    current_page = Column(String(500), default="", nullable=False)
    logs = Column(JSON, default=list, nullable=False)
    control_state = Column(String(16), default="run", nullable=False)  # run, pause, stop

    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
