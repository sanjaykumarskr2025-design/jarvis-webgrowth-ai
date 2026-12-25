"""Pydantic v2 validation schemas for all JARVIS WebGrowth AI API contracts."""
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ─── Auth ───────────────────────────────────────────────────────────────────
class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., min_length=10)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=8, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    notification_preferences: Optional[Dict[str, bool]] = None
    ai_preferences: Optional[Dict[str, Any]] = None


class UserResponse(ORMBase):
    id: int
    email: EmailStr
    full_name: str
    is_active: bool
    role: str
    notification_preferences: Dict[str, bool] = {}
    ai_preferences: Dict[str, Any] = {}
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse


# ─── Websites ───────────────────────────────────────────────────────────────
class WebsiteCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    url: str = Field(..., min_length=8, max_length=500)
    description: str = Field("", max_length=1000)
    is_authorized_for_testing: bool = Field(
        False,
        description="Explicitly confirm you own or are authorized to test this website.",
    )


class WebsiteUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=120)
    description: Optional[str] = Field(None, max_length=1000)
    is_authorized_for_testing: Optional[bool] = None


class WebsiteResponse(ORMBase):
    id: int
    owner_id: int
    name: str
    url: str
    domain: str
    description: str
    is_verified: bool
    is_authorized_for_testing: bool
    status: str
    last_http_status: Optional[int]
    last_response_time_ms: Optional[float]
    last_checked_at: Optional[datetime]
    tracking_key: str
    created_at: datetime
    updated_at: datetime


class VerificationInitRequest(BaseModel):
    method: str = Field("meta_tag", pattern="^(meta_tag|well_known_file|dns_txt)$")


class VerificationResponse(ORMBase):
    id: int
    website_id: int
    method: str
    token: str
    verified: bool
    verified_at: Optional[datetime]
    last_error: Optional[str]
    instructions: str = ""


# ─── Browser Automation ─────────────────────────────────────────────────────
class BrowserTestJobCreate(BaseModel):
    website_id: int
    name: str = Field(..., min_length=2, max_length=160)
    target_path: str = Field("/", max_length=500)
    scenario: str = Field(
        "navigation_check",
        pattern="^(navigation_check|link_audit|form_validation|performance_load|responsive_viewport)$",
    )
    viewport_width: int = Field(1280, ge=320, le=3840)
    viewport_height: int = Field(720, ge=320, le=2160)
    device_profile: str = Field("desktop", pattern="^(desktop|tablet|mobile)$")
    schedule_cron: Optional[str] = Field(None, max_length=64)
    timeout_seconds: int = Field(30, ge=5, le=120)


class BrowserTestJobResponse(ORMBase):
    id: int
    website_id: int
    website_name: str = ""
    website_domain: str = ""
    name: str
    target_path: str
    scenario: str
    viewport_width: int
    viewport_height: int
    device_profile: str
    schedule_cron: Optional[str]
    timeout_seconds: int
    is_active: bool
    last_run_at: Optional[datetime]
    created_at: datetime


class TestResultResponse(ORMBase):
    id: int
    check_name: str
    category: str
    status: str
    message: str
    metric_value: Optional[float]
    metric_unit: Optional[str]


class ExecutionResponse(ORMBase):
    id: int
    job_id: int
    website_id: int
    status: str
    engine: str
    is_test_traffic: bool
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_ms: Optional[float]
    http_status: Optional[int]
    pages_checked: int
    errors_found: int
    logs: List[Dict[str, Any]]
    summary: str
    cancel_requested: bool
    created_at: datetime
    results: List[TestResultResponse] = []


# ─── Traffic Intelligence ───────────────────────────────────────────────────
class TrafficIngestRequest(BaseModel):
    tracking_key: str = Field(..., min_length=8, max_length=64)
    session_id: str = Field(..., min_length=4, max_length=128)
    source_channel: str = Field(
        "direct", pattern="^(organic|referral|social|direct|paid|email)$"
    )
    referrer: str = Field("", max_length=500)
    landing_page: str = Field("/", max_length=500)
    user_agent: str = Field("", max_length=500)
    device_category: str = Field("unknown", pattern="^(desktop|mobile|tablet|bot|unknown)$")
    country: str = Field("Unknown", max_length=64)
    duration_seconds: float = Field(0.0, ge=0.0, le=86400.0)
    pages_viewed: int = Field(1, ge=1, le=500)
    is_conversion: bool = False
    conversion_event: Optional[str] = Field(None, max_length=100)
    request_rate_per_min: float = Field(1.0, ge=0.1, le=10000.0)


class TrafficClassificationResponse(ORMBase):
    label: str
    confidence_score: float
    quality_score: float
    is_anomaly: bool
    model_version: str
    reasons: List[str]


class TrafficEventResponse(ORMBase):
    id: int
    website_id: int
    session_id: str
    is_test_traffic: bool
    data_source: str
    source_channel: str
    referrer: str
    landing_page: str
    device_category: str
    country: str
    duration_seconds: float
    pages_viewed: int
    is_conversion: bool
    conversion_event: Optional[str]
    request_rate_per_min: float
    created_at: datetime
    classification: Optional[TrafficClassificationResponse] = None


# ─── SEO ────────────────────────────────────────────────────────────────────
class SEOAuditRequest(BaseModel):
    website_id: int
    path: str = Field("/", max_length=500)


class SEOReportResponse(ORMBase):
    id: int
    website_id: int
    audited_url: str
    overall_score: int
    title: Optional[str]
    title_length: int
    meta_description: Optional[str]
    meta_description_length: int
    headings_summary: Dict[str, int]
    images_missing_alt: int
    total_links: int
    broken_links: List[Dict[str, Any]]
    has_robots_txt: bool
    has_sitemap_xml: bool
    response_time_ms: float
    page_size_kb: float
    keyword_suggestions: List[Dict[str, Any]]
    issues: List[Dict[str, Any]]
    recommendations: List[Dict[str, Any]]
    created_at: datetime


# ─── AI Assistant ───────────────────────────────────────────────────────────
class AIChatRequest(BaseModel):
    conversation_id: Optional[int] = None
    website_id: Optional[int] = None
    message: str = Field(..., min_length=2, max_length=4000)
    provider: str = Field("auto", pattern="^(auto|ollama|cloud|local_analyst)$")


class AIMessageResponse(ORMBase):
    id: int
    role: str
    content: str
    provider_used: Optional[str]
    created_at: datetime


class AIConversationResponse(ORMBase):
    id: int
    website_id: Optional[int]
    title: str
    provider: str
    model_name: str
    created_at: datetime
    updated_at: datetime
    messages: List[AIMessageResponse] = []


# ─── Notifications ──────────────────────────────────────────────────────────
class NotificationResponse(ORMBase):
    id: int
    website_id: Optional[int]
    category: str
    severity: str
    title: str
    message: str
    is_read: bool
    created_at: datetime


# ─── Admin / Audit ──────────────────────────────────────────────────────────
class AdminRoleUpdate(BaseModel):
    role_name: str = Field(..., pattern="^(admin|user|analyst)$")


class AdminStatusUpdate(BaseModel):
    is_active: bool


class AuditLogResponse(ORMBase):
    id: int
    user_id: Optional[int]
    action: str
    resource_type: str
    resource_id: Optional[str]
    ip_address: Optional[str]
    details: Dict[str, Any]
    created_at: datetime
