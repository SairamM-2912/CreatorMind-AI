from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    AIUsageLog,
    AudienceInsight,
    Channel,
    CollaborationMatch,
    ContentAnalysis,
    CreatorDNAProfile,
    DigitalTwinSimulation,
    GeneratedContent,
    TrendRecord,
    User,
    Video,
    VideoAnalyticsSnapshot,
)
from app.schemas import (
    AudienceAnalyzeRequest,
    CollabSaveRequest,
    CollabSearchRequest,
    ContentGapRequest,
    ContentXRayRequest,
    DigitalTwinRequest,
    HookDoctorRequest,
    MultilingualRequest,
    RepurposeRequest,
    TrendAnalyzeRequest,
    UpdateGeneratedContentRequest,
)
from app.security import get_current_user
from app.services.creator_dna_service import serialize_dna
from app.services.demo_service import (
    DEMO_ANALYTICS_SNAPSHOTS,
    DEMO_CHANNEL,
    DEMO_DNA,
    DEMO_VIDEOS,
)
from app.services.gemini_service import GeminiGenerationError, GeminiNotConfiguredError
from app.services.media_service import inspect_uploaded_media
from app.services.modules_service import (
    run_audience_emotion_mapper,
    run_collaboration_matcher,
    run_content_gap_finder,
    run_content_repurposing,
    run_content_xray,
    run_digital_twin_simulation,
    run_hook_doctor,
    run_multilingual_studio,
    run_trend_to_opportunity,
)

router = APIRouter(prefix="/api/modules", tags=["modules"])


def _handle_ai_call(fn):
    try:
        return fn()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except GeminiNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except GeminiGenerationError as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@router.get("/overview")
def get_overview(
    mode: str = Query(default="real"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if mode == "demo":
        return {
            "mode": "demo",
            "channel": DEMO_CHANNEL,
            "videos": DEMO_VIDEOS,
            "analytics_snapshots": DEMO_ANALYTICS_SNAPSHOTS,
            "creator_dna": DEMO_DNA,
            "recent_ai_activity": [],
            "recent_trends": [],
        }

    channel = db.query(Channel).filter(Channel.user_id == user.id).first()
    videos = (
        db.query(Video)
        .filter(Video.channel_id == channel.id)
        .order_by(Video.published_at.desc())
        .limit(10)
        .all()
        if channel
        else []
    )
    snapshots = (
        db.query(VideoAnalyticsSnapshot)
        .filter(VideoAnalyticsSnapshot.channel_id == channel.id)
        .order_by(VideoAnalyticsSnapshot.captured_at.desc())
        .limit(3)
        .all()
        if channel
        else []
    )
    dna = (
        db.query(CreatorDNAProfile)
        .filter(CreatorDNAProfile.user_id == user.id)
        .order_by(CreatorDNAProfile.version.desc())
        .first()
    )
    usage = (
        db.query(AIUsageLog)
        .filter(AIUsageLog.user_id == user.id)
        .order_by(AIUsageLog.created_at.desc())
        .limit(8)
        .all()
    )
    trends = (
        db.query(TrendRecord)
        .filter(TrendRecord.user_id == user.id)
        .order_by(TrendRecord.created_at.desc())
        .limit(5)
        .all()
    )

    return {
        "mode": "real",
        "channel": {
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
        if channel
        else None,
        "videos": [
            {
                "id": v.id,
                "youtube_video_id": v.youtube_video_id,
                "title": v.title,
                "published_at": v.published_at,
                "duration_seconds": v.duration_seconds,
                "view_count": v.view_count,
                "like_count": v.like_count,
                "comment_count": v.comment_count,
                "thumbnail_url": v.thumbnail_url,
                "is_short": v.is_short,
            }
            for v in videos
        ],
        "analytics_snapshots": [
            {
                "period_start": s.period_start,
                "period_end": s.period_end,
                "views": s.views,
                "estimated_minutes_watched": s.estimated_minutes_watched,
                "average_view_duration_seconds": s.average_view_duration_seconds,
                "average_view_percentage": s.average_view_percentage,
                "subscribers_gained": s.subscribers_gained,
                "subscribers_lost": s.subscribers_lost,
                "data_source": s.data_source,
            }
            for s in snapshots
        ],
        "creator_dna": serialize_dna(dna) if dna else None,
        "recent_ai_activity": [
            {
                "id": u.id,
                "module_name": u.module_name,
                "operation": u.operation,
                "model_name": u.model_name,
                "total_tokens": u.total_tokens,
                "latency_ms": u.latency_ms,
                "status": u.status,
                "created_at": u.created_at,
            }
            for u in usage
        ],
        "recent_trends": [
            {
                "id": t.id,
                "title": t.title,
                "source_name": t.source_name,
                "relevance_score": t.relevance_score,
                "observed_at": t.observed_at,
            }
            for t in trends
        ],
    }


# Module 2: Trend Intelligence
@router.post("/trends/analyze")
def analyze_trends(
    payload: TrendAnalyzeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _handle_ai_call(
        lambda: run_trend_to_opportunity(
            db, user.id, mode=payload.mode, region=payload.region, custom_focus=payload.custom_focus
        )
    )


@router.get("/trends/history")
def trend_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(TrendRecord)
        .filter(TrendRecord.user_id == user.id)
        .order_by(TrendRecord.created_at.desc())
        .limit(20)
        .all()
    )
    return {
        "items": [
            {
                "id": r.id,
                "trend_title": r.title,
                "source_name": r.source_name,
                "source_url": r.source_url,
                "observed_at": r.observed_at,
                "category": r.category,
                "relevance_score": r.relevance_score,
                "saturation_level": r.saturation_level,
                "confidence_level": r.confidence_level,
                "reasoning": r.reasoning,
                "suggested_topics": r.suggested_topics_json,
                "suggested_hooks": r.suggested_hooks_json,
            }
            for r in rows
        ]
    }


# Module 3: Content X-Ray
@router.post("/xray/analyze")
def analyze_content_xray(
    payload: ContentXRayRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _handle_ai_call(
        lambda: run_content_xray(
            db,
            user.id,
            mode=payload.mode,
            video_id=payload.video_id,
            title=payload.title,
            transcript_or_script=payload.transcript_or_script,
        )
    )


@router.post("/xray/inspect-media")
async def inspect_media(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
):
    data = await file.read()
    if len(data) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Uploaded media exceeds 25 MB limit.")
    return inspect_uploaded_media(data, file.filename or "upload.mp4")


@router.get("/xray/history")
def xray_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(ContentAnalysis)
        .filter(ContentAnalysis.user_id == user.id)
        .order_by(ContentAnalysis.created_at.desc())
        .limit(15)
        .all()
    )
    return {
        "items": [
            {
                "id": r.id,
                "title": r.title,
                "input_type": r.input_type,
                "scores": r.scores_json,
                "strengths": r.strengths_json,
                "weaknesses": r.weaknesses_json,
                "recommendations": r.recommendations_json,
                "actual_metrics": r.actual_metrics_json,
                "created_at": r.created_at,
            }
            for r in rows
        ]
    }


# Module 4: Smart Content Repurposing
@router.post("/repurpose/generate")
def generate_repurposed(
    payload: RepurposeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _handle_ai_call(
        lambda: run_content_repurposing(
            db,
            user.id,
            mode=payload.mode,
            video_id=payload.video_id,
            source_text=payload.source_text,
            title=payload.title,
            target_formats=payload.target_formats,
        )
    )


@router.get("/repurpose/history")
def repurpose_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(GeneratedContent)
        .filter(GeneratedContent.user_id == user.id, GeneratedContent.module_name == "repurposing")
        .order_by(GeneratedContent.created_at.desc())
        .limit(30)
        .all()
    )
    return {
        "items": [
            {
                "id": r.id,
                "format_type": r.format_type,
                "title": r.title,
                "content_text": r.content_text,
                "is_edited": r.is_edited,
                "created_at": r.created_at,
            }
            for r in rows
        ]
    }


@router.put("/repurpose/{content_id}")
def update_repurposed_content(
    content_id: int,
    payload: UpdateGeneratedContentRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(GeneratedContent)
        .filter(GeneratedContent.id == content_id, GeneratedContent.user_id == user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Generated content item not found.")
    if payload.title is not None:
        row.title = payload.title
    row.content_text = payload.content_text
    row.is_edited = True
    db.commit()
    return {"ok": True, "id": row.id, "title": row.title, "content_text": row.content_text}


# Module 5: Audience Emotion Mapper
@router.post("/audience/analyze")
def analyze_audience(
    payload: AudienceAnalyzeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _handle_ai_call(
        lambda: run_audience_emotion_mapper(db, user.id, mode=payload.mode, video_id=payload.video_id)
    )


@router.get("/audience/history")
def audience_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(AudienceInsight)
        .filter(AudienceInsight.user_id == user.id)
        .order_by(AudienceInsight.created_at.desc())
        .limit(10)
        .all()
    )
    return {
        "items": [
            {
                "id": r.id,
                "sample_size": r.sample_size,
                "sentiment_distribution": r.sentiment_distribution_json,
                "topic_clusters": r.topic_clusters_json,
                "frequent_questions": r.frequent_questions_json,
                "frustrations": r.frustrations_json,
                "repeated_requests": r.repeated_requests_json,
                "disclaimer": r.disclaimer,
                "created_at": r.created_at,
            }
            for r in rows
        ]
    }


# Module 6: Content Gap Finder
@router.post("/gaps/analyze")
def analyze_gaps(
    payload: ContentGapRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _handle_ai_call(
        lambda: run_content_gap_finder(db, user.id, mode=payload.mode, focus_area=payload.focus_area)
    )


# Module 7: AI Hook Doctor
@router.post("/hooks/analyze")
def analyze_hooks(
    payload: HookDoctorRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _handle_ai_call(
        lambda: run_hook_doctor(
            db,
            user.id,
            mode=payload.mode,
            title=payload.title,
            topic=payload.topic,
            script_or_transcript=payload.script_or_transcript,
        )
    )


# Module 8: Multilingual Creator Studio
@router.post("/multilingual/adapt")
def adapt_multilingual(
    payload: MultilingualRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _handle_ai_call(
        lambda: run_multilingual_studio(
            db,
            user.id,
            mode=payload.mode,
            source_text=payload.source_text,
            title=payload.title,
            source_language=payload.source_language,
            target_language=payload.target_language,
            include_captions=payload.include_captions,
        )
    )


# Module 9: Creator Collaboration Matcher
@router.post("/collaborations/search")
def search_collaborations(
    payload: CollabSearchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _handle_ai_call(
        lambda: run_collaboration_matcher(
            db,
            user.id,
            mode=payload.mode,
            niche_query=payload.niche_query,
            language=payload.language,
            max_results=payload.max_results,
        )
    )


@router.get("/collaborations/saved")
def list_saved_collaborations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(CollaborationMatch)
        .filter(CollaborationMatch.user_id == user.id, CollaborationMatch.is_saved.is_(True))
        .order_by(CollaborationMatch.created_at.desc())
        .all()
    )
    return {
        "items": [
            {
                "id": r.id,
                "channel_id": r.target_channel_id,
                "title": r.target_channel_title,
                "thumbnail_url": r.target_thumbnail_url,
                "subscriber_count": r.target_subscriber_count,
                "language": r.target_language,
                "topics": r.target_topics_json,
                "compatibility_score": r.compatibility_score,
                "match_reasons": r.match_reasons_json,
                "data_source": r.data_source,
                "is_saved": r.is_saved,
                "notes": r.notes,
            }
            for r in rows
        ]
    }


@router.put("/collaborations/{match_id}")
def update_collaboration_match(
    match_id: int,
    payload: CollabSaveRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(CollaborationMatch)
        .filter(CollaborationMatch.id == match_id, CollaborationMatch.user_id == user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Collaboration match not found.")
    row.is_saved = payload.is_saved
    row.notes = payload.notes
    db.commit()
    return {"ok": True, "id": row.id, "is_saved": row.is_saved, "notes": row.notes}


# Module 10: Creator Digital Twin
@router.post("/digital-twin/simulate")
def simulate_digital_twin(
    payload: DigitalTwinRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _handle_ai_call(
        lambda: run_digital_twin_simulation(db, user.id, mode=payload.mode, scenario_prompt=payload.scenario_prompt)
    )


@router.get("/digital-twin/history")
def digital_twin_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(DigitalTwinSimulation)
        .filter(DigitalTwinSimulation.user_id == user.id)
        .order_by(DigitalTwinSimulation.created_at.desc())
        .limit(10)
        .all()
    )
    return {
        "items": [
            {
                "id": r.id,
                "scenario_prompt": r.scenario_prompt,
                "current_strategy": r.current_strategy_json,
                "alternative_strategy": r.alternative_strategy_json,
                "potential_advantages": r.advantages_json,
                "potential_disadvantages": r.disadvantages_json,
                "resource_requirements": r.resource_requirements_json,
                "historical_evidence": r.historical_evidence_json,
                "simulation_disclaimer": r.disclaimer,
                "created_at": r.created_at,
            }
            for r in rows
        ]
    }


@router.get("/usage")
def get_ai_usage_logs(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(AIUsageLog)
        .filter(AIUsageLog.user_id == user.id)
        .order_by(AIUsageLog.created_at.desc())
        .limit(30)
        .all()
    )
    return {
        "items": [
            {
                "id": r.id,
                "module_name": r.module_name,
                "model_name": r.model_name,
                "operation": r.operation,
                "prompt_tokens": r.prompt_tokens,
                "completion_tokens": r.completion_tokens,
                "total_tokens": r.total_tokens,
                "latency_ms": r.latency_ms,
                "status": r.status,
                "created_at": r.created_at,
            }
            for r in rows
        ]
    }
