import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal
from app.models import (
    BackgroundJob,
    Channel,
    Comment,
    ConnectedYouTubeAccount,
    OAuthCredential,
    Video,
    VideoAnalyticsSnapshot,
)
from app.security import decrypt_secret, encrypt_secret

logger = logging.getLogger(__name__)
settings = get_settings()

_DURATION_RE = re.compile(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?")


def parse_iso8601_duration(duration_str: Optional[str]) -> Optional[int]:
    if not duration_str:
        return None
    match = _DURATION_RE.match(duration_str)
    if not match:
        return None
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    return hours * 3600 + minutes * 60 + seconds


def parse_yt_datetime(dt_str: Optional[str]) -> Optional[datetime]:
    if not dt_str:
        return None
    try:
        return datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
    except ValueError:
        return None


def get_valid_credentials(db: Session, account: ConnectedYouTubeAccount) -> Credentials:
    cred_row: Optional[OAuthCredential] = account.credential
    if not cred_row:
        raise ValueError("No OAuth credentials stored for this YouTube account.")

    access_token = decrypt_secret(cred_row.encrypted_access_token)
    refresh_token = decrypt_secret(cred_row.encrypted_refresh_token)

    creds = Credentials(
        token=access_token,
        refresh_token=refresh_token or None,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
        scopes=cred_row.scopes_json or None,
    )
    if cred_row.token_expiry:
        creds.expiry = cred_row.token_expiry.replace(tzinfo=None)

    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        cred_row.encrypted_access_token = encrypt_secret(creds.token or "")
        if creds.expiry:
            cred_row.token_expiry = creds.expiry.replace(tzinfo=timezone.utc)
        db.commit()

    return creds


def sync_youtube_channel_for_user(db: Session, user_id: int, job_id: Optional[int] = None) -> dict[str, Any]:
    job = db.query(BackgroundJob).filter(BackgroundJob.id == job_id).first() if job_id else None

    def update_job(status: str, progress: int, msg: str, result: Optional[dict] = None, err: Optional[str] = None):
        if not job:
            return
        job.status = status
        job.progress_percent = progress
        job.message = msg
        if result is not None:
            job.result_json = result
        if err is not None:
            job.error_message = err
        if status in ("completed", "failed"):
            job.completed_at = datetime.now(timezone.utc)
        db.commit()

    account = (
        db.query(ConnectedYouTubeAccount)
        .filter(ConnectedYouTubeAccount.user_id == user_id, ConnectedYouTubeAccount.status == "connected")
        .first()
    )
    if not account:
        msg = "No connected YouTube account found."
        update_job("failed", 100, msg, err=msg)
        raise ValueError(msg)

    try:
        update_job("running", 10, "Refreshing Google OAuth credentials...")
        creds = get_valid_credentials(db, account)

        youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
        update_job("running", 25, "Fetching authorised channel metadata...")

        ch_resp = youtube.channels().list(
            part="snippet,statistics,contentDetails",
            mine=True,
        ).execute()
        items = ch_resp.get("items", [])
        if not items:
            raise ValueError("No YouTube channel associated with the authorised Google account.")

        ch_data = items[0]
        yt_ch_id = ch_data["id"]
        snippet = ch_data.get("snippet", {})
        stats = ch_data.get("statistics", {})
        content_details = ch_data.get("contentDetails", {})
        uploads_playlist_id = content_details.get("relatedPlaylists", {}).get("uploads")

        channel = (
            db.query(Channel)
            .filter(Channel.user_id == user_id, Channel.youtube_channel_id == yt_ch_id)
            .first()
        )
        if not channel:
            channel = Channel(user_id=user_id, account_id=account.id, youtube_channel_id=yt_ch_id, title="")
            db.add(channel)

        sub_hidden = bool(stats.get("hiddenSubscriberCount", False))
        channel.account_id = account.id
        channel.title = snippet.get("title", "Untitled Channel")
        channel.description = snippet.get("description", "")
        thumbs = snippet.get("thumbnails", {})
        channel.thumbnail_url = (thumbs.get("high") or thumbs.get("medium") or thumbs.get("default") or {}).get("url")
        channel.custom_url = snippet.get("customUrl")
        channel.subscriber_count_hidden = sub_hidden
        channel.subscriber_count = None if sub_hidden else int(stats.get("subscriberCount", 0))
        channel.total_views = int(stats.get("viewCount", 0)) if "viewCount" in stats else None
        channel.video_count = int(stats.get("videoCount", 0)) if "videoCount" in stats else None
        channel.country = snippet.get("country")
        channel.published_at = parse_yt_datetime(snippet.get("publishedAt"))
        channel.raw_metadata_json = ch_data
        channel.last_synced_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(channel)

        synced_videos: list[Video] = []
        if uploads_playlist_id:
            update_job("running", 45, "Fetching recent published videos...")
            pl_resp = youtube.playlistItems().list(
                part="contentDetails",
                playlistId=uploads_playlist_id,
                maxResults=25,
            ).execute()
            video_ids = [
                it["contentDetails"]["videoId"]
                for it in pl_resp.get("items", [])
                if it.get("contentDetails", {}).get("videoId")
            ]

            if video_ids:
                vid_resp = youtube.videos().list(
                    part="snippet,statistics,contentDetails",
                    id=",".join(video_ids),
                ).execute()
                for v_item in vid_resp.get("items", []):
                    vid_id = v_item["id"]
                    v_snip = v_item.get("snippet", {})
                    v_stat = v_item.get("statistics", {})
                    v_cd = v_item.get("contentDetails", {})
                    dur_sec = parse_iso8601_duration(v_cd.get("duration"))
                    v_thumbs = v_snip.get("thumbnails", {})
                    thumb_url = (v_thumbs.get("high") or v_thumbs.get("medium") or v_thumbs.get("default") or {}).get("url")

                    vid_row = (
                        db.query(Video)
                        .filter(Video.channel_id == channel.id, Video.youtube_video_id == vid_id)
                        .first()
                    )
                    if not vid_row:
                        vid_row = Video(channel_id=channel.id, youtube_video_id=vid_id, title="")
                        db.add(vid_row)

                    vid_row.title = v_snip.get("title", "Untitled Video")
                    vid_row.description = v_snip.get("description", "")
                    vid_row.published_at = parse_yt_datetime(v_snip.get("publishedAt"))
                    vid_row.duration_seconds = dur_sec
                    vid_row.view_count = int(v_stat["viewCount"]) if "viewCount" in v_stat else None
                    vid_row.like_count = int(v_stat["likeCount"]) if "likeCount" in v_stat else None
                    vid_row.comment_count = int(v_stat["commentCount"]) if "commentCount" in v_stat else None
                    vid_row.tags_json = v_snip.get("tags", [])
                    vid_row.thumbnail_url = thumb_url
                    vid_row.is_short = bool(dur_sec is not None and dur_sec <= 62)
                    db.flush()
                    synced_videos.append(vid_row)
                db.commit()

        # Fetch accessible public comments for top 8 recent videos
        update_job("running", 65, "Fetching accessible public comments...")
        comments_synced = 0
        for vid_row in synced_videos[:8]:
            try:
                c_resp = youtube.commentThreads().list(
                    part="snippet",
                    videoId=vid_row.youtube_video_id,
                    maxResults=25,
                    order="relevance",
                    textFormat="plainText",
                ).execute()
                for c_item in c_resp.get("items", []):
                    top = c_item.get("snippet", {}).get("topLevelComment", {})
                    c_id = top.get("id")
                    c_snip = top.get("snippet", {})
                    if not c_id:
                        continue
                    existing_c = (
                        db.query(Comment)
                        .filter(Comment.video_id == vid_row.id, Comment.youtube_comment_id == c_id)
                        .first()
                    )
                    if not existing_c:
                        existing_c = Comment(
                            video_id=vid_row.id,
                            youtube_comment_id=c_id,
                            text=c_snip.get("textDisplay", ""),
                        )
                        db.add(existing_c)
                    existing_c.author_display_name = c_snip.get("authorDisplayName", "")
                    existing_c.text = c_snip.get("textDisplay", "")
                    existing_c.like_count = int(c_snip.get("likeCount", 0))
                    existing_c.published_at = parse_yt_datetime(c_snip.get("publishedAt"))
                    existing_c.is_question = "?" in existing_c.text
                    comments_synced += 1
                db.commit()
            except HttpError as exc:
                # Comments may be disabled on some videos; skip gracefully
                logger.info("Skipping comments for video %s: %s", vid_row.youtube_video_id, exc)

        # Fetch YouTube Analytics API report (28 days) where authorised
        update_job("running", 80, "Fetching authorised YouTube Analytics report...")
        analytics_synced = False
        try:
            yt_analytics = build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)
            end_date = datetime.now(timezone.utc).date()
            start_date = end_date - timedelta(days=28)
            report = yt_analytics.reports().query(
                ids="channel==MINE",
                startDate=start_date.isoformat(),
                endDate=end_date.isoformat(),
                metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,comments,subscribersGained,subscribersLost",
            ).execute()
            rows = report.get("rows", [])
            if rows:
                r = rows[0]
                snap = VideoAnalyticsSnapshot(
                    channel_id=channel.id,
                    video_id=None,
                    period_start=start_date.isoformat(),
                    period_end=end_date.isoformat(),
                    views=int(r[0]) if len(r) > 0 and r[0] is not None else None,
                    estimated_minutes_watched=float(r[1]) if len(r) > 1 and r[1] is not None else None,
                    average_view_duration_seconds=float(r[2]) if len(r) > 2 and r[2] is not None else None,
                    average_view_percentage=float(r[3]) if len(r) > 3 and r[3] is not None else None,
                    likes=int(r[4]) if len(r) > 4 and r[4] is not None else None,
                    comments=int(r[5]) if len(r) > 5 and r[5] is not None else None,
                    subscribers_gained=int(r[6]) if len(r) > 6 and r[6] is not None else None,
                    subscribers_lost=int(r[7]) if len(r) > 7 and r[7] is not None else None,
                    data_source="youtube_analytics_api",
                    raw_report_json=report,
                )
                db.add(snap)
                db.commit()
                analytics_synced = True
        except Exception as exc:
            logger.warning("YouTube Analytics API query unavailable or restricted: %s", exc)

        account.last_sync_at = datetime.now(timezone.utc)
        account.last_error = None
        db.commit()

        # Generate or refresh Creator DNA
        update_job("running", 90, "Generating Creator DNA from synchronised channel data...")
        from app.services.creator_dna_service import generate_or_refresh_creator_dna

        dna_result = generate_or_refresh_creator_dna(db, user_id=user_id, channel_id=channel.id)

        result = {
            "channel_id": channel.id,
            "channel_title": channel.title,
            "videos_synced": len(synced_videos),
            "comments_synced": comments_synced,
            "analytics_synced": analytics_synced,
            "dna_version": dna_result.get("version") if dna_result else None,
        }
        update_job("completed", 100, "Channel sync and Creator DNA generation completed.", result=result)
        return result

    except Exception as exc:
        logger.exception("Channel sync failed for user %s: %s", user_id, exc)
        account.last_error = str(exc)
        db.commit()
        update_job("failed", 100, "Channel sync failed.", err=str(exc))
        raise


def run_channel_sync_background(user_id: int, job_id: Optional[int] = None) -> None:
    db = SessionLocal()
    try:
        if job_id is None:
            job = BackgroundJob(
                user_id=user_id,
                job_type="youtube_channel_sync",
                status="pending",
                progress_percent=0,
                message="Queued channel synchronisation...",
                started_at=datetime.now(timezone.utc),
            )
            db.add(job)
            db.commit()
            db.refresh(job)
            job_id = job.id
        sync_youtube_channel_for_user(db, user_id=user_id, job_id=job_id)
    except Exception:
        pass
    finally:
        db.close()
