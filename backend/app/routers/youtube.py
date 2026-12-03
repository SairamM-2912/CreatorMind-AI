from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    BackgroundJob,
    Channel,
    Comment,
    ConnectedYouTubeAccount,
    Transcript,
    User,
    Video,
    VideoAnalyticsSnapshot,
)
from app.schemas import TranscriptUploadRequest
from app.security import get_current_user
from app.services.creator_dna_service import index_creator_memory_chunk
from app.services.youtube_service import run_channel_sync_background

router = APIRouter(prefix="/api/youtube", tags=["youtube"])


@router.post("/sync")
def trigger_channel_sync(
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = (
        db.query(ConnectedYouTubeAccount)
        .filter(ConnectedYouTubeAccount.user_id == user.id, ConnectedYouTubeAccount.status == "connected")
        .first()
    )
    if not account:
        raise HTTPException(
            status_code=400,
            detail="No connected YouTube channel. Connect your YouTube channel first.",
        )

    job = BackgroundJob(
        user_id=user.id,
        job_type="youtube_channel_sync",
        status="pending",
        progress_percent=0,
        message="Queued YouTube channel synchronisation...",
        started_at=datetime.now(timezone.utc),
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    background_tasks.add_task(run_channel_sync_background, user.id, job.id)
    return {"ok": True, "job_id": job.id, "status": job.status}


@router.get("/jobs/{job_id}")
def get_job_status(
    job_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = (
        db.query(BackgroundJob)
        .filter(BackgroundJob.id == job_id, BackgroundJob.user_id == user.id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return {
        "id": job.id,
        "job_type": job.job_type,
        "status": job.status,
        "progress_percent": job.progress_percent,
        "message": job.message,
        "result": job.result_json,
        "error": job.error_message,
        "started_at": job.started_at,
        "completed_at": job.completed_at,
    }


@router.get("/videos")
def list_channel_videos(
    limit: int = Query(default=25, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    channel = db.query(Channel).filter(Channel.user_id == user.id).first()
    if not channel:
        return {"channel": None, "videos": [], "analytics_snapshots": []}

    videos = (
        db.query(Video)
        .filter(Video.channel_id == channel.id)
        .order_by(Video.published_at.desc())
        .limit(limit)
        .all()
    )
    snapshots = (
        db.query(VideoAnalyticsSnapshot)
        .filter(VideoAnalyticsSnapshot.channel_id == channel.id)
        .order_by(VideoAnalyticsSnapshot.captured_at.desc())
        .limit(5)
        .all()
    )
    return {
        "channel": {
            "id": channel.id,
            "youtube_channel_id": channel.youtube_channel_id,
            "title": channel.title,
            "subscriber_count": None if channel.subscriber_count_hidden else channel.subscriber_count,
            "subscriber_count_hidden": channel.subscriber_count_hidden,
            "total_views": channel.total_views,
            "video_count": channel.video_count,
            "last_synced_at": channel.last_synced_at,
        },
        "videos": [
            {
                "id": v.id,
                "youtube_video_id": v.youtube_video_id,
                "title": v.title,
                "description": v.description,
                "published_at": v.published_at,
                "duration_seconds": v.duration_seconds,
                "view_count": v.view_count,
                "like_count": v.like_count,
                "comment_count": v.comment_count,
                "tags": v.tags_json,
                "thumbnail_url": v.thumbnail_url,
                "is_short": v.is_short,
            }
            for v in videos
        ],
        "analytics_snapshots": [
            {
                "id": s.id,
                "period_start": s.period_start,
                "period_end": s.period_end,
                "views": s.views,
                "estimated_minutes_watched": s.estimated_minutes_watched,
                "average_view_duration_seconds": s.average_view_duration_seconds,
                "average_view_percentage": s.average_view_percentage,
                "likes": s.likes,
                "comments": s.comments,
                "subscribers_gained": s.subscribers_gained,
                "subscribers_lost": s.subscribers_lost,
                "data_source": s.data_source,
                "captured_at": s.captured_at,
            }
            for s in snapshots
        ],
    }


@router.get("/videos/{video_id}/comments")
def list_video_comments(
    video_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    video = (
        db.query(Video)
        .join(Channel, Video.channel_id == Channel.id)
        .filter(Video.id == video_id, Channel.user_id == user.id)
        .first()
    )
    if not video:
        raise HTTPException(status_code=404, detail="Video not found.")

    comments = (
        db.query(Comment)
        .filter(Comment.video_id == video.id)
        .order_by(Comment.like_count.desc())
        .limit(50)
        .all()
    )
    return {
        "video_id": video.id,
        "video_title": video.title,
        "comments": [
            {
                "id": c.id,
                "author": c.author_display_name,
                "text": c.text,
                "like_count": c.like_count,
                "published_at": c.published_at,
                "sentiment": c.sentiment,
                "is_question": c.is_question,
            }
            for c in comments
        ],
    }


@router.post("/transcripts")
def upload_transcript(
    payload: TranscriptUploadRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    video: Optional[Video] = None
    if payload.video_id is not None:
        video = (
            db.query(Video)
            .join(Channel, Video.channel_id == Channel.id)
            .filter(Video.id == payload.video_id, Channel.user_id == user.id)
            .first()
        )
        if not video:
            raise HTTPException(status_code=404, detail="Video not found for this user.")

    transcript = Transcript(
        video_id=video.id if video else None,
        user_id=user.id,
        source="user_uploaded",
        language=payload.language,
        content=payload.content,
    )
    db.add(transcript)
    db.commit()
    db.refresh(transcript)

    index_creator_memory_chunk(
        db=db,
        user_id=user.id,
        source_type="transcript",
        source_id=transcript.id,
        title=video.title if video else f"Uploaded Transcript #{transcript.id}",
        content_text=payload.content[:4000],
        metadata={"language": payload.language, "video_id": video.id if video else None},
    )

    return {
        "id": transcript.id,
        "video_id": transcript.video_id,
        "language": transcript.language,
        "source": transcript.source,
        "created_at": transcript.created_at,
    }
