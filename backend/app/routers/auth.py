import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response, status
from fastapi.responses import RedirectResponse
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import (
    Channel,
    ConnectedYouTubeAccount,
    OAuthCredential,
    User,
)
from app.schemas import (
    AuthStatusOut,
    ConnectionStatusOut,
    LoginRequest,
    RegisterRequest,
    UserOut,
)
from app.security import (
    SESSION_COOKIE_NAME,
    SESSION_MAX_AGE_SECONDS,
    create_session_token,
    encrypt_secret,
    get_current_user,
    get_current_user_optional,
    hash_password,
    verify_password,
)

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter(prefix="/api/auth", tags=["auth"])

YOUTUBE_READONLY_SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]

SCOPE_EXPLANATIONS = [
    {
        "scope": "youtube.readonly",
        "title": "YouTube Channel & Video Metadata (Read-Only)",
        "description": "Reads your channel profile, published video titles, descriptions, public stats, and accessible comments. Never uploads, edits, or deletes videos.",
    },
    {
        "scope": "yt-analytics.readonly",
        "title": "YouTube Analytics Reports (Read-Only)",
        "description": "Reads authorised channel performance metrics (views, watch time, average view duration, subscriber changes) where available.",
    },
    {
        "scope": "userinfo.email",
        "title": "Google Account Email",
        "description": "Displays which Google account is connected so you can verify or disconnect it anytime.",
    },
]


def _set_session_cookie(response: Response, user_id: int) -> None:
    token = create_session_token(user_id)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.is_production,
        max_age=SESSION_MAX_AGE_SECONDS,
        path="/",
    )


def _oauth_state_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(settings.SESSION_SECRET, salt="google-oauth-state")


def _build_oauth_flow(state: Optional[str] = None) -> Flow:
    client_config = {
        "web": {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [settings.GOOGLE_REDIRECT_URI],
        }
    }
    flow = Flow.from_client_config(
        client_config,
        scopes=YOUTUBE_READONLY_SCOPES,
        state=state,
    )
    flow.redirect_uri = settings.GOOGLE_REDIRECT_URI
    return flow


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, response: Response, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip() or payload.email.split("@")[0],
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    _set_session_cookie(response, user.id)
    return user


@router.post("/login", response_model=UserOut)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled.")

    _set_session_cookie(response, user.id)
    return user


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    return {"ok": True, "message": "Signed out."}


@router.get("/status", response_model=AuthStatusOut)
def auth_status(user: Optional[User] = Depends(get_current_user_optional)):
    return AuthStatusOut(
        authenticated=user is not None,
        user=UserOut.model_validate(user) if user else None,
        google_oauth_configured=settings.google_oauth_configured,
        gemini_configured=settings.gemini_configured,
        gemini_model=settings.GEMINI_MODEL,
    )


@router.get("/youtube/status", response_model=ConnectionStatusOut)
def youtube_connection_status(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = (
        db.query(ConnectedYouTubeAccount)
        .filter(ConnectedYouTubeAccount.user_id == user.id)
        .order_by(ConnectedYouTubeAccount.id.desc())
        .first()
    )
    if not account:
        return ConnectionStatusOut(
            connected=False,
            status="disconnected",
            google_oauth_configured=settings.google_oauth_configured,
            requested_permissions_explanation=SCOPE_EXPLANATIONS,
        )

    channel = (
        db.query(Channel)
        .filter(Channel.user_id == user.id, Channel.account_id == account.id)
        .first()
    )
    channel_dict = None
    if channel:
        channel_dict = {
            "id": channel.id,
            "youtube_channel_id": channel.youtube_channel_id,
            "title": channel.title,
            "description": channel.description,
            "thumbnail_url": channel.thumbnail_url,
            "custom_url": channel.custom_url,
            "subscriber_count": None if channel.subscriber_count_hidden else channel.subscriber_count,
            "subscriber_count_hidden": channel.subscriber_count_hidden,
            "total_views": channel.total_views,
            "video_count": channel.video_count,
            "last_synced_at": channel.last_synced_at,
        }

    return ConnectionStatusOut(
        connected=account.status == "connected",
        status=account.status,
        google_oauth_configured=settings.google_oauth_configured,
        google_account_email=account.google_account_email,
        scopes=account.scopes_json or [],
        requested_permissions_explanation=SCOPE_EXPLANATIONS,
        last_sync_at=account.last_sync_at,
        last_error=account.last_error,
        channel=channel_dict,
    )


@router.get("/google/start")
def google_oauth_start(user: User = Depends(get_current_user)):
    if not settings.google_oauth_configured:
        raise HTTPException(
            status_code=503,
            detail=(
                "Google OAuth is not configured on this server. "
                "Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in environment variables, "
                "or use Demo Mode to explore the platform."
            ),
        )

    state = _oauth_state_serializer().dumps({"uid": user.id})
    flow = _build_oauth_flow(state=state)
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    return {"auth_url": auth_url, "scopes": YOUTUBE_READONLY_SCOPES}


@router.get("/google/callback")
def google_oauth_callback(
    background_tasks: BackgroundTasks,
    code: Optional[str] = Query(default=None),
    state: Optional[str] = Query(default=None),
    error: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    frontend_redirect = f"{settings.FRONTEND_URL.rstrip('/')}/?oauth="

    if error:
        return RedirectResponse(url=f"{frontend_redirect}error&reason={error}")

    if not code or not state:
        return RedirectResponse(url=f"{frontend_redirect}error&reason=missing_code_or_state")

    if not settings.google_oauth_configured:
        return RedirectResponse(url=f"{frontend_redirect}error&reason=oauth_not_configured")

    try:
        state_data = _oauth_state_serializer().loads(state, max_age=600)
        user_id = int(state_data["uid"])
    except (BadSignature, SignatureExpired, KeyError, ValueError):
        return RedirectResponse(url=f"{frontend_redirect}error&reason=invalid_state")

    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    if not user:
        return RedirectResponse(url=f"{frontend_redirect}error&reason=user_not_found")

    try:
        flow = _build_oauth_flow(state=state)
        flow.fetch_token(code=code)
        creds = flow.credentials

        # Fetch Google user email
        google_email = None
        try:
            oauth2_svc = build("oauth2", "v2", credentials=creds, cache_discovery=False)
            user_info = oauth2_svc.userinfo().get().execute()
            google_email = user_info.get("email")
        except Exception as exc:
            logger.warning("Could not fetch Google userinfo email: %s", exc)

        # Upsert connected YouTube account
        account = (
            db.query(ConnectedYouTubeAccount)
            .filter(ConnectedYouTubeAccount.user_id == user.id)
            .first()
        )
        if not account:
            account = ConnectedYouTubeAccount(user_id=user.id)
            db.add(account)
            db.flush()

        account.google_account_email = google_email
        account.scopes_json = list(creds.scopes or YOUTUBE_READONLY_SCOPES)
        account.status = "connected"
        account.last_error = None

        cred_row = (
            db.query(OAuthCredential)
            .filter(OAuthCredential.account_id == account.id)
            .first()
        )
        if not cred_row:
            cred_row = OAuthCredential(
                account_id=account.id,
                encrypted_access_token=encrypt_secret(creds.token or ""),
                encrypted_refresh_token=encrypt_secret(creds.refresh_token or ""),
            )
            db.add(cred_row)
        else:
            cred_row.encrypted_access_token = encrypt_secret(creds.token or "")
            if creds.refresh_token:
                cred_row.encrypted_refresh_token = encrypt_secret(creds.refresh_token)

        expiry = creds.expiry
        if expiry and expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)
        cred_row.token_expiry = expiry
        cred_row.scopes_json = list(creds.scopes or YOUTUBE_READONLY_SCOPES)

        db.commit()

        # Trigger automatic channel synchronisation + Creator DNA generation in background
        from app.services.youtube_service import run_channel_sync_background

        background_tasks.add_task(run_channel_sync_background, user.id)

        return RedirectResponse(url=f"{frontend_redirect}connected")
    except Exception as exc:
        logger.exception("Google OAuth callback failed: %s", exc)
        return RedirectResponse(url=f"{frontend_redirect}error&reason=token_exchange_failed")


@router.post("/youtube/disconnect")
def disconnect_youtube(
    delete_channel_data: bool = Query(default=True),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    accounts = (
        db.query(ConnectedYouTubeAccount)
        .filter(ConnectedYouTubeAccount.user_id == user.id)
        .all()
    )
    for acc in accounts:
        db.delete(acc)

    if delete_channel_data:
        channels = db.query(Channel).filter(Channel.user_id == user.id).all()
        for ch in channels:
            db.delete(ch)

    db.commit()
    return {
        "ok": True,
        "message": "YouTube channel disconnected and credentials removed."
        + (" Synchronised channel data was deleted." if delete_channel_data else ""),
    }


@router.delete("/account")
def delete_user_account(
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.delete(user)
    db.commit()
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    return {"ok": True, "message": "Account and all associated data permanently deleted."}
