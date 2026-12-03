from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, EmailStr, Field


# --- Auth ---
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=150)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthStatusOut(BaseModel):
    authenticated: bool
    user: Optional[UserOut] = None
    google_oauth_configured: bool
    gemini_configured: bool
    gemini_model: str


# --- YouTube Connection & Channel ---
class ConnectionStatusOut(BaseModel):
    connected: bool
    status: str
    google_oauth_configured: bool
    google_account_email: Optional[str] = None
    scopes: list[str] = []
    requested_permissions_explanation: list[dict[str, str]] = []
    last_sync_at: Optional[datetime] = None
    last_error: Optional[str] = None
    channel: Optional[dict[str, Any]] = None


class TranscriptUploadRequest(BaseModel):
    video_id: Optional[int] = None
    language: str = "en"
    content: str = Field(min_length=10)


# --- Creator DNA ---
class CreatorDNAUpdateRequest(BaseModel):
    niche: Optional[str] = None
    primary_topics: Optional[list[str]] = None
    secondary_topics: Optional[list[str]] = None
    target_audience: Optional[str] = None
    preferred_language: Optional[str] = None
    content_format: Optional[str] = None
    typical_video_duration: Optional[str] = None
    communication_style: Optional[dict[str, Any]] = None
    content_patterns: Optional[dict[str, Any]] = None
    audience_identity: Optional[dict[str, Any]] = None
    summary: Optional[str] = None
    is_approved: Optional[bool] = None


class SemanticSearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    limit: int = Field(default=5, ge=1, le=20)


# --- Module 2: Trend-to-Opportunity ---
class TrendAnalyzeRequest(BaseModel):
    mode: Literal["real", "demo"] = "real"
    region: str = "US"
    custom_focus: str = ""


# --- Module 3: Content X-Ray ---
class ContentXRayRequest(BaseModel):
    mode: Literal["real", "demo"] = "real"
    video_id: Optional[int] = None
    title: str = ""
    transcript_or_script: str = ""


# --- Module 4: Smart Content Repurposing ---
class RepurposeRequest(BaseModel):
    mode: Literal["real", "demo"] = "real"
    video_id: Optional[int] = None
    source_text: str = ""
    title: str = ""
    target_formats: list[str] = Field(
        default_factory=lambda: [
            "youtube_shorts",
            "instagram_reel",
            "instagram_caption",
            "linkedin_post",
            "blog_article",
            "x_post",
            "carousel",
            "short_summary",
        ]
    )


class UpdateGeneratedContentRequest(BaseModel):
    title: Optional[str] = None
    content_text: str


# --- Module 5: Audience Emotion Mapper ---
class AudienceAnalyzeRequest(BaseModel):
    mode: Literal["real", "demo"] = "real"
    video_id: Optional[int] = None


# --- Module 6: Content Gap Finder ---
class ContentGapRequest(BaseModel):
    mode: Literal["real", "demo"] = "real"
    focus_area: str = ""


# --- Module 7: AI Hook Doctor ---
class HookDoctorRequest(BaseModel):
    mode: Literal["real", "demo"] = "real"
    title: str = Field(min_length=2)
    topic: str = ""
    script_or_transcript: str = ""


# --- Module 8: Multilingual Creator Studio ---
class MultilingualRequest(BaseModel):
    mode: Literal["real", "demo"] = "real"
    source_text: str = Field(min_length=5)
    title: str = ""
    source_language: str = "English"
    target_language: str = "Hindi"
    include_captions: bool = True


# --- Module 9: Creator Collaboration Matcher ---
class CollabSearchRequest(BaseModel):
    mode: Literal["real", "demo"] = "real"
    niche_query: str = ""
    language: str = ""
    max_results: int = Field(default=6, ge=1, le=15)


class CollabSaveRequest(BaseModel):
    notes: str = ""
    is_saved: bool = True


# --- Module 10: Creator Digital Twin ---
class DigitalTwinRequest(BaseModel):
    mode: Literal["real", "demo"] = "real"
    scenario_prompt: str = Field(min_length=5, max_length=1000)
