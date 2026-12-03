import json
import logging
from datetime import datetime, timezone
from typing import Any, Optional

from googleapiclient.discovery import build
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.models import (
    AudienceInsight,
    Channel,
    CollaborationMatch,
    Comment,
    ConnectedYouTubeAccount,
    ContentAnalysis,
    DigitalTwinSimulation,
    GeneratedContent,
    Transcript,
    TrendRecord,
    Video,
)
from app.services.creator_dna_service import retrieve_creator_context
from app.services.demo_service import DEMO_COMMENTS, DEMO_VIDEOS
from app.services.gemini_service import generate_structured_json
from app.services.trend_service import fetch_external_trends
from app.services.youtube_service import get_valid_credentials

logger = logging.getLogger(__name__)


def _dna_prompt_block(ctx: dict[str, Any]) -> str:
    dna = ctx.get("dna")
    if not dna:
        return "Creator DNA: Not yet generated. Note this limitation and still provide structured, helpful output."
    return (
        f"CREATOR DNA (Version {ctx.get('dna_version')}, Mode: {ctx.get('mode')}):\n"
        f"- Channel: {ctx.get('channel_title') or 'Creator'}\n"
        f"- Niche: {dna.get('niche')}\n"
        f"- Primary Topics: {dna.get('primary_topics')}\n"
        f"- Target Audience: {dna.get('target_audience')}\n"
        f"- Preferred Language: {dna.get('preferred_language')}\n"
        f"- Communication Style: {json.dumps(dna.get('communication_style'))}\n"
        f"- Content Patterns: {json.dumps(dna.get('content_patterns'))}\n"
        f"- Summary: {dna.get('summary')}\n"
        f"- Relevant Past Content Memory: {json.dumps(ctx.get('semantic_memory', [])[:4])}\n"
    )


# ---------------------------------------------------------------------------
# MODULE 2: TREND-TO-OPPORTUNITY AI
# ---------------------------------------------------------------------------
class TrendOpportunityItem(BaseModel):
    trend_title: str
    source_name: str
    source_url: str
    observed_at: str
    category: str
    relevance_score: float = Field(ge=0, le=100)
    saturation_level: str
    confidence_level: str
    reasoning: str
    suggested_topics: list[str]
    suggested_titles: list[str]
    suggested_hooks: list[str]


class TrendAnalysisResponse(BaseModel):
    opportunities: list[TrendOpportunityItem]


def run_trend_to_opportunity(
    db: Session,
    user_id: int,
    mode: str = "real",
    region: str = "US",
    custom_focus: str = "",
) -> dict[str, Any]:
    raw_trends = fetch_external_trends(region=region, limit=14)
    if not raw_trends:
        raise ValueError(
            "Could not reach external trend sources (Google Trends RSS / Hacker News). "
            "No synthetic trends were fabricated."
        )

    ctx = retrieve_creator_context(db, user_id, f"trends {custom_focus}", mode=mode)
    prompt = (
        f"{_dna_prompt_block(ctx)}\n\n"
        f"User Focus Filter: {custom_focus or 'General channel niche'}\n"
        f"Real External Trend Items Observed:\n{json.dumps(raw_trends, indent=2)}\n\n"
        "Select the 5 most relevant opportunities for this creator. Preserve the exact source_name, source_url, "
        "and observed_at from the input items. Explain why each fits the Creator DNA and compare against past content."
    )

    result = generate_structured_json(
        db=db,
        user_id=user_id,
        module_name="trend_intelligence",
        operation="analyze_trends",
        prompt=prompt,
        system_instruction="You are CreatorMind AI's Trend-to-Opportunity strategist. Never invent sources or dates.",
        response_schema=TrendAnalysisResponse,
        temperature=0.4,
    )

    if mode == "real":
        for op in result.get("opportunities", []):
            try:
                obs_dt = datetime.fromisoformat(op["observed_at"].replace("Z", "+00:00"))
            except Exception:
                obs_dt = datetime.now(timezone.utc)
            db.add(
                TrendRecord(
                    user_id=user_id,
                    source_name=op["source_name"],
                    source_url=op["source_url"],
                    observed_at=obs_dt,
                    title=op["trend_title"],
                    category=op["category"],
                    relevance_score=op["relevance_score"],
                    saturation_level=op["saturation_level"],
                    confidence_level=op["confidence_level"],
                    reasoning=op["reasoning"],
                    suggested_topics_json=op["suggested_topics"],
                    suggested_hooks_json=op["suggested_hooks"],
                    raw_item_json=op,
                )
            )
        db.commit()

    return {"mode": mode, "region": region, "opportunities": result.get("opportunities", [])}


# ---------------------------------------------------------------------------
# MODULE 3: CONTENT X-RAY
# ---------------------------------------------------------------------------
class ContentXRayScores(BaseModel):
    hook_quality: int = Field(ge=1, le=10)
    story_structure: int = Field(ge=1, le=10)
    topic_relevance: int = Field(ge=1, le=10)
    clarity: int = Field(ge=1, le=10)
    pacing: int = Field(ge=1, le=10)
    information_density: int = Field(ge=1, le=10)
    cta_effectiveness: int = Field(ge=1, le=10)


class ContentXRaySchema(BaseModel):
    scores: ContentXRayScores
    strengths: list[str]
    weaknesses: list[str]
    improvement_recommendations: list[str]
    alternative_hooks: list[str]
    suggested_restructuring: list[str]
    assessment_note: str


def run_content_xray(
    db: Session,
    user_id: int,
    mode: str = "real",
    video_id: Optional[int] = None,
    title: str = "",
    transcript_or_script: str = "",
) -> dict[str, Any]:
    actual_metrics: dict[str, Any] = {}
    resolved_title = title.strip()
    resolved_text = transcript_or_script.strip()
    input_type = "script_or_transcript"
    source_ref = "custom"

    if video_id is not None:
        if mode == "demo":
            demo_v = next((v for v in DEMO_VIDEOS if v["id"] == video_id), None)
            if not demo_v:
                raise ValueError("Demo video not found.")
            resolved_title = resolved_title or demo_v["title"]
            resolved_text = resolved_text or f"Title: {demo_v['title']}\nDescription: {demo_v['description']}"
            actual_metrics = {
                "views": demo_v["view_count"],
                "likes": demo_v["like_count"],
                "comments": demo_v["comment_count"],
                "duration_seconds": demo_v["duration_seconds"],
                "source": "demo_sample_data",
            }
            input_type = "youtube_video"
            source_ref = demo_v["youtube_video_id"]
        else:
            video = (
                db.query(Video)
                .join(Channel, Video.channel_id == Channel.id)
                .filter(Video.id == video_id, Channel.user_id == user_id)
                .first()
            )
            if not video:
                raise ValueError("Video not found for this user.")
            resolved_title = resolved_title or video.title
            if not resolved_text:
                tr = (
                    db.query(Transcript)
                    .filter(Transcript.video_id == video.id)
                    .order_by(Transcript.created_at.desc())
                    .first()
                )
                resolved_text = tr.content if tr else f"Title: {video.title}\nDescription: {video.description}"
            actual_metrics = {
                "views": video.view_count,
                "likes": video.like_count,
                "comments": video.comment_count,
                "duration_seconds": video.duration_seconds,
                "source": "youtube_data_api_v3",
            }
            input_type = "youtube_video"
            source_ref = video.youtube_video_id

    if not resolved_title and not resolved_text:
        raise ValueError("Provide a video, title, or transcript/script to analyse.")

    ctx = retrieve_creator_context(db, user_id, resolved_title or resolved_text[:200], mode=mode)
    prompt = (
        f"{_dna_prompt_block(ctx)}\n\n"
        f"Content Title: {resolved_title}\n"
        f"Actual Available Metrics (distinguish from AI estimates): {json.dumps(actual_metrics)}\n"
        f"Content / Transcript / Script:\n{resolved_text[:8000]}\n\n"
        "Perform a Content X-Ray. Clearly separate AI-generated heuristic assessments from actual metrics, "
        "and explicitly note that exact viewer retention curves cannot be known from a script or metadata alone."
    )

    ai_result = generate_structured_json(
        db=db,
        user_id=user_id,
        module_name="content_xray",
        operation="analyze_content",
        prompt=prompt,
        system_instruction="You are CreatorMind AI's Content X-Ray analyst.",
        response_schema=ContentXRaySchema,
        temperature=0.35,
    )

    if mode == "real":
        row = ContentAnalysis(
            user_id=user_id,
            video_id=video_id,
            title=resolved_title or "Untitled Content",
            input_type=input_type,
            source_reference=source_ref,
            scores_json=ai_result["scores"],
            strengths_json=ai_result["strengths"],
            weaknesses_json=ai_result["weaknesses"],
            recommendations_json=ai_result["improvement_recommendations"],
            alternative_hooks_json=ai_result["alternative_hooks"],
            restructuring_json=ai_result["suggested_restructuring"],
            actual_metrics_json=actual_metrics,
            model_used="configured_gemini",
        )
        db.add(row)
        db.commit()

    return {
        "mode": mode,
        "title": resolved_title,
        "actual_metrics": actual_metrics,
        "ai_assessment": ai_result,
    }


# ---------------------------------------------------------------------------
# MODULE 4: SMART CONTENT REPURPOSING
# ---------------------------------------------------------------------------
class RepurposeItem(BaseModel):
    format_type: str
    title: str
    content_text: str


class RepurposeResponseSchema(BaseModel):
    assets: list[RepurposeItem]


def run_content_repurposing(
    db: Session,
    user_id: int,
    mode: str = "real",
    video_id: Optional[int] = None,
    source_text: str = "",
    title: str = "",
    target_formats: Optional[list[str]] = None,
) -> dict[str, Any]:
    formats = target_formats or [
        "youtube_shorts",
        "instagram_reel",
        "instagram_caption",
        "linkedin_post",
        "blog_article",
        "x_post",
        "carousel",
        "short_summary",
    ]
    resolved_title = title.strip()
    resolved_text = source_text.strip()

    if video_id is not None and not resolved_text:
        if mode == "demo":
            dv = next((v for v in DEMO_VIDEOS if v["id"] == video_id), None)
            if dv:
                resolved_title = resolved_title or dv["title"]
                resolved_text = f"{dv['title']}\n\n{dv['description']}"
        else:
            v = (
                db.query(Video)
                .join(Channel, Video.channel_id == Channel.id)
                .filter(Video.id == video_id, Channel.user_id == user_id)
                .first()
            )
            if v:
                resolved_title = resolved_title or v.title
                tr = db.query(Transcript).filter(Transcript.video_id == v.id).first()
                resolved_text = tr.content if tr else f"{v.title}\n\n{v.description}"

    if not resolved_text:
        raise ValueError("Please provide source text, a script, or select a video to repurpose.")

    ctx = retrieve_creator_context(db, user_id, resolved_title or resolved_text[:200], mode=mode)
    prompt = (
        f"{_dna_prompt_block(ctx)}\n\n"
        f"Source Title: {resolved_title}\n"
        f"Source Content:\n{resolved_text[:8000]}\n\n"
        f"Generate tailored, ready-to-publish assets for these formats: {formats}.\n"
        "Every asset MUST match the creator's voice, tone, vocabulary, and audience from Creator DNA."
    )

    res = generate_structured_json(
        db=db,
        user_id=user_id,
        module_name="repurposing",
        operation="repurpose_content",
        prompt=prompt,
        system_instruction="You are CreatorMind AI's Multi-Platform Content Repurposing Engine.",
        response_schema=RepurposeResponseSchema,
        temperature=0.65,
    )

    saved_assets: list[dict[str, Any]] = []
    for asset in res.get("assets", []):
        item_dict = dict(asset)
        if mode == "real":
            row = GeneratedContent(
                user_id=user_id,
                module_name="repurposing",
                source_type="video" if video_id else "text",
                source_reference=str(video_id or "custom"),
                format_type=asset["format_type"],
                language=(ctx.get("dna") or {}).get("preferred_language", "English"),
                title=asset["title"],
                content_text=asset["content_text"],
                dna_version=ctx.get("dna_version"),
            )
            db.add(row)
            db.flush()
            item_dict["id"] = row.id
        saved_assets.append(item_dict)

    if mode == "real":
        db.commit()

    return {"mode": mode, "assets": saved_assets}


# ---------------------------------------------------------------------------
# MODULE 5: AUDIENCE EMOTION MAPPER
# ---------------------------------------------------------------------------
class TopicCluster(BaseModel):
    theme: str
    sentiment: str
    count_estimate: int
    summary: str


class RepComment(BaseModel):
    comment_text: str
    sentiment: str
    insight: str


class AudienceOpportunity(BaseModel):
    topic: str
    why: str


class AudienceMapperSchema(BaseModel):
    sentiment_distribution: dict[str, float]
    topic_clusters: list[TopicCluster]
    frequent_questions: list[str]
    frustrations: list[str]
    repeated_requests: list[str]
    representative_comments: list[RepComment]
    content_opportunities: list[AudienceOpportunity]
    sample_limitation_note: str


def run_audience_emotion_mapper(
    db: Session,
    user_id: int,
    mode: str = "real",
    video_id: Optional[int] = None,
) -> dict[str, Any]:
    if mode == "demo":
        comments_payload = DEMO_COMMENTS
    else:
        q = (
            db.query(Comment)
            .join(Video, Comment.video_id == Video.id)
            .join(Channel, Video.channel_id == Channel.id)
            .filter(Channel.user_id == user_id)
        )
        if video_id is not None:
            q = q.filter(Video.id == video_id)
        rows = q.order_by(Comment.like_count.desc()).limit(60).all()
        if not rows:
            raise ValueError(
                "No public comments found in your synchronised channel data. "
                "Sync your channel or select a video with accessible comments."
            )
        comments_payload = [
            {"author": c.author_display_name, "text": c.text, "like_count": c.like_count}
            for c in rows
        ]

    sample_size = len(comments_payload)
    ctx = retrieve_creator_context(db, user_id, "audience sentiment questions requests", mode=mode)
    prompt = (
        f"{_dna_prompt_block(ctx)}\n\n"
        f"Available Comment Sample (sample_size={sample_size}):\n{json.dumps(comments_payload, indent=2)}\n\n"
        "Map audience sentiment (positive/neutral/negative percentages summing to 100), topic clusters, "
        "frequently asked questions, frustrations, repeated requests, representative examples, and content opportunities. "
        "Explicitly note that this sample may not represent the entire audience."
    )

    res = generate_structured_json(
        db=db,
        user_id=user_id,
        module_name="audience_mapper",
        operation="analyze_audience",
        prompt=prompt,
        system_instruction="You are CreatorMind AI's Audience Emotion Mapper.",
        response_schema=AudienceMapperSchema,
        temperature=0.35,
    )

    if mode == "real":
        channel = db.query(Channel).filter(Channel.user_id == user_id).first()
        db.add(
            AudienceInsight(
                user_id=user_id,
                channel_id=channel.id if channel else None,
                sample_size=sample_size,
                sentiment_distribution_json=res["sentiment_distribution"],
                topic_clusters_json=res["topic_clusters"],
                frequent_questions_json=res["frequent_questions"],
                frustrations_json=res["frustrations"],
                repeated_requests_json=res["repeated_requests"],
                representative_comments_json=res["representative_comments"],
                opportunities_json=res["content_opportunities"],
                disclaimer=res["sample_limitation_note"],
            )
        )
        db.commit()

    return {"mode": mode, "sample_size": sample_size, **res}


# ---------------------------------------------------------------------------
# MODULE 6: CONTENT GAP FINDER
# ---------------------------------------------------------------------------
class GapRecommendation(BaseModel):
    topic_title: str
    category: str
    priority: str
    why_recommended: str
    evidence_source: str


class ContentGapSchema(BaseModel):
    missing_categories: list[str]
    uncovered_questions: list[str]
    series_opportunities: list[str]
    recommendations: list[GapRecommendation]


def run_content_gap_finder(
    db: Session,
    user_id: int,
    mode: str = "real",
    focus_area: str = "",
) -> dict[str, Any]:
    ctx = retrieve_creator_context(db, user_id, f"content gaps {focus_area}", mode=mode)
    if mode == "demo":
        videos_summary = [{"title": v["title"], "views": v["view_count"]} for v in DEMO_VIDEOS]
        questions = [c["text"] for c in DEMO_COMMENTS if c.get("is_question")]
    else:
        channel = db.query(Channel).filter(Channel.user_id == user_id).first()
        videos = (
            db.query(Video).filter(Video.channel_id == channel.id).order_by(Video.published_at.desc()).limit(25).all()
            if channel
            else []
        )
        videos_summary = [{"title": v.title, "views": v.view_count} for v in videos]
        q_rows = (
            db.query(Comment)
            .join(Video, Comment.video_id == Video.id)
            .filter(Video.channel_id == channel.id, Comment.is_question.is_(True))
            .limit(20)
            .all()
            if channel
            else []
        )
        questions = [c.text for c in q_rows]

    prompt = (
        f"{_dna_prompt_block(ctx)}\n\n"
        f"Focus Area: {focus_area or 'Full channel strategy'}\n"
        f"Existing Videos: {json.dumps(videos_summary)}\n"
        f"Audience Questions: {json.dumps(questions)}\n\n"
        "Identify missing topic categories, uncovered audience questions, content series opportunities, "
        "and prioritised video recommendations with clear evidence-based reasoning."
    )

    res = generate_structured_json(
        db=db,
        user_id=user_id,
        module_name="content_gap",
        operation="find_gaps",
        prompt=prompt,
        system_instruction="You are CreatorMind AI's Content Gap Strategist.",
        response_schema=ContentGapSchema,
        temperature=0.45,
    )
    return {"mode": mode, **res}


# ---------------------------------------------------------------------------
# MODULE 7: AI HOOK DOCTOR
# ---------------------------------------------------------------------------
class HookRubricScores(BaseModel):
    curiosity: int = Field(ge=1, le=10)
    clarity: int = Field(ge=1, le=10)
    emotional_impact: int = Field(ge=1, le=10)
    relevance: int = Field(ge=1, le=10)
    content_connection: int = Field(ge=1, le=10)


class AlternativeHookItem(BaseModel):
    style: str
    hook_text: str
    heuristic_score: float = Field(ge=1, le=10)
    rationale: str


class HookDoctorSchema(BaseModel):
    original_opening_diagnosis: str
    original_rubric_scores: HookRubricScores
    alternative_hooks: list[AlternativeHookItem] = Field(min_length=5, max_length=5)
    rubric_disclaimer: str


def run_hook_doctor(
    db: Session,
    user_id: int,
    mode: str = "real",
    title: str = "",
    topic: str = "",
    script_or_transcript: str = "",
) -> dict[str, Any]:
    ctx = retrieve_creator_context(db, user_id, f"{title} {topic}", mode=mode)
    prompt = (
        f"{_dna_prompt_block(ctx)}\n\n"
        f"Video Title: {title}\n"
        f"Topic: {topic}\n"
        f"Script / Transcript / Opening:\n{script_or_transcript[:5000]}\n\n"
        "Diagnose the opening hook using the 5-dimension heuristic rubric (curiosity, clarity, emotional_impact, "
        "relevance, content_connection). Generate exactly 5 alternative hooks covering: curiosity-driven, "
        "suspense-driven, question-based, direct fact-based, and creator-signature style. "
        "Explicitly state in rubric_disclaimer that scores are heuristic quality assessments, not guaranteed engagement predictions."
    )

    res = generate_structured_json(
        db=db,
        user_id=user_id,
        module_name="hook_doctor",
        operation="analyze_hooks",
        prompt=prompt,
        system_instruction="You are CreatorMind AI's AI Hook Doctor.",
        response_schema=HookDoctorSchema,
        temperature=0.6,
    )
    return {"mode": mode, **res}


# ---------------------------------------------------------------------------
# MODULE 8: MULTILINGUAL CREATOR STUDIO
# ---------------------------------------------------------------------------
class MultilingualSchema(BaseModel):
    target_language: str
    localised_title: str
    adapted_script: str
    voice_friendly_notes: list[str]
    regional_expressions_used: list[str]
    captions_or_subtitles: list[str]
    tone_preservation_note: str


def run_multilingual_studio(
    db: Session,
    user_id: int,
    mode: str = "real",
    source_text: str = "",
    title: str = "",
    source_language: str = "English",
    target_language: str = "Hindi",
    include_captions: bool = True,
) -> dict[str, Any]:
    ctx = retrieve_creator_context(db, user_id, title or source_text[:200], mode=mode)
    prompt = (
        f"{_dna_prompt_block(ctx)}\n\n"
        f"Source Language: {source_language}\n"
        f"Target Language: {target_language}\n"
        f"Original Title: {title}\n"
        f"Original Script / Text:\n{source_text[:6000]}\n"
        f"Include Captions: {include_captions}\n\n"
        "Adapt (do NOT literally word-for-word translate) this content into natural, voice-friendly "
        f"{target_language}, preserving the creator's personality, humour, and intent from Creator DNA."
    )

    res = generate_structured_json(
        db=db,
        user_id=user_id,
        module_name="multilingual_studio",
        operation="adapt_language",
        prompt=prompt,
        system_instruction="You are CreatorMind AI's Multilingual Adaptation Studio.",
        response_schema=MultilingualSchema,
        temperature=0.5,
    )

    if mode == "real":
        db.add(
            GeneratedContent(
                user_id=user_id,
                module_name="multilingual_studio",
                source_type="script",
                format_type="adapted_script",
                language=target_language,
                title=res["localised_title"],
                content_text=res["adapted_script"],
                structured_json=res,
                dna_version=ctx.get("dna_version"),
            )
        )
        db.commit()

    return {"mode": mode, **res}


# ---------------------------------------------------------------------------
# MODULE 9: CREATOR COLLABORATION MATCHER
# ---------------------------------------------------------------------------
class CollabReasoningSchema(BaseModel):
    compatibility_score: float = Field(ge=0, le=100)
    match_reasons: list[str]
    shared_topics: list[str]
    suggested_collab_idea: str


def run_collaboration_matcher(
    db: Session,
    user_id: int,
    mode: str = "real",
    niche_query: str = "",
    language: str = "",
    max_results: int = 6,
) -> dict[str, Any]:
    ctx = retrieve_creator_context(db, user_id, niche_query or "collaboration", mode=mode)
    dna = ctx.get("dna") or {}
    query = niche_query.strip() or dna.get("niche") or "technology creator"

    if mode == "demo":
        # Clearly labelled demo sample profiles (never presented as live YouTube API results)
        sample_candidates = [
            {
                "channel_id": "UC_DEMO_PARTNER_1",
                "title": "CodeWithMeera (Demo Profile)",
                "thumbnail_url": "https://api.dicebear.com/9.x/initials/svg?seed=CM&backgroundColor=7c3aed",
                "subscriber_count": 54000,
                "language": "English / Hindi",
                "topics": ["Full-Stack TypeScript", "System Design", "Developer Careers"],
                "compatibility_score": 89.0,
                "match_reasons": [
                    "Complementary audience: frontend/full-stack devs who want AI backend patterns",
                    "Similar channel scale (demo sample)",
                ],
                "data_source": "demo_sample_data",
            },
            {
                "channel_id": "UC_DEMO_PARTNER_2",
                "title": "CloudCraft India (Demo Profile)",
                "thumbnail_url": "https://api.dicebear.com/9.x/initials/svg?seed=CC&backgroundColor=0ea5e9",
                "subscriber_count": 38500,
                "language": "English",
                "topics": ["Google Cloud Run", "DevOps", "Cost Optimisation"],
                "compatibility_score": 84.0,
                "match_reasons": [
                    "Direct overlap on Cloud Run deployment & cost benchmarks",
                    "High potential for joint architecture teardown",
                ],
                "data_source": "demo_sample_data",
            },
        ]
        return {
            "mode": "demo",
            "query": query,
            "matches": sample_candidates,
            "note": "Demo Mode: showing clearly labelled sample collaborator profiles. Connect YouTube in Real Mode to discover real public channels via YouTube Data API v3.",
        }

    # Real Mode: use authenticated YouTube Data API v3 public search
    account = (
        db.query(ConnectedYouTubeAccount)
        .filter(ConnectedYouTubeAccount.user_id == user_id, ConnectedYouTubeAccount.status == "connected")
        .first()
    )
    if not account:
        raise ValueError(
            "Connect your YouTube channel first to search publicly available creator profiles via YouTube Data API v3."
        )

    creds = get_valid_credentials(db, account)
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)

    search_resp = youtube.search().list(
        part="snippet",
        q=query,
        type="channel",
        maxResults=max_results,
    ).execute()
    channel_ids = [
        it["snippet"]["channelId"]
        for it in search_resp.get("items", [])
        if it.get("snippet", {}).get("channelId")
    ]
    if not channel_ids:
        return {"mode": "real", "query": query, "matches": [], "note": "No public channels matched that query."}

    ch_resp = youtube.channels().list(
        part="snippet,statistics",
        id=",".join(channel_ids),
    ).execute()

    my_channel = db.query(Channel).filter(Channel.user_id == user_id).first()
    matches: list[dict[str, Any]] = []

    for ch in ch_resp.get("items", []):
        cid = ch["id"]
        if my_channel and cid == my_channel.youtube_channel_id:
            continue
        snip = ch.get("snippet", {})
        stats = ch.get("statistics", {})
        sub_hidden = bool(stats.get("hiddenSubscriberCount", False))
        sub_count = None if sub_hidden else int(stats.get("subscriberCount", 0))
        thumbs = snip.get("thumbnails", {})
        thumb = (thumbs.get("medium") or thumbs.get("default") or {}).get("url")

        eval_prompt = (
            f"{_dna_prompt_block(ctx)}\n\n"
            f"Candidate Public Channel:\n"
            f"- Title: {snip.get('title')}\n"
            f"- Description: {snip.get('description', '')[:500]}\n"
            f"- Country: {snip.get('country', 'Unknown')}\n"
            f"- Public Subscribers: {'Hidden' if sub_hidden else sub_count}\n"
            f"- Requested Language Filter: {language or 'Any'}\n\n"
            "Evaluate collaboration compatibility using ONLY this public metadata. "
            "Do not claim access to their private analytics."
        )
        reasoning = generate_structured_json(
            db=db,
            user_id=user_id,
            module_name="collaboration_matcher",
            operation="score_collaborator",
            prompt=eval_prompt,
            system_instruction="You are CreatorMind AI's Collaboration Compatibility Analyst.",
            response_schema=CollabReasoningSchema,
            temperature=0.35,
        )

        row = CollaborationMatch(
            user_id=user_id,
            target_channel_id=cid,
            target_channel_title=snip.get("title", "Unknown"),
            target_thumbnail_url=thumb,
            target_subscriber_count=sub_count,
            target_language=language or snip.get("defaultLanguage"),
            target_topics_json=reasoning["shared_topics"],
            compatibility_score=reasoning["compatibility_score"],
            match_reasons_json=reasoning["match_reasons"],
            data_source="youtube_data_api_v3",
        )
        db.add(row)
        db.flush()
        matches.append(
            {
                "id": row.id,
                "channel_id": cid,
                "title": row.target_channel_title,
                "thumbnail_url": thumb,
                "subscriber_count": sub_count,
                "language": row.target_language,
                "topics": row.target_topics_json,
                "compatibility_score": row.compatibility_score,
                "match_reasons": row.match_reasons_json,
                "suggested_collab_idea": reasoning["suggested_collab_idea"],
                "data_source": "youtube_data_api_v3",
                "is_saved": row.is_saved,
            }
        )

    db.commit()
    return {
        "mode": "real",
        "query": query,
        "matches": matches,
        "note": "Public channel data retrieved via YouTube Data API v3. Private analytics of other creators are never accessed.",
    }


# ---------------------------------------------------------------------------
# MODULE 10: CREATOR DIGITAL TWIN
# ---------------------------------------------------------------------------
class StrategySnapshot(BaseModel):
    summary: str
    cadence_and_format: str
    audience_fit: str


class DigitalTwinSchema(BaseModel):
    current_strategy: StrategySnapshot
    alternative_strategy: StrategySnapshot
    potential_advantages: list[str]
    potential_disadvantages: list[str]
    resource_requirements: list[str]
    historical_evidence: list[str]
    simulation_disclaimer: str


def run_digital_twin_simulation(
    db: Session,
    user_id: int,
    mode: str = "real",
    scenario_prompt: str = "",
) -> dict[str, Any]:
    ctx = retrieve_creator_context(db, user_id, scenario_prompt, mode=mode)
    prompt = (
        f"{_dna_prompt_block(ctx)}\n\n"
        f"Hypothetical Strategy Scenario:\n{scenario_prompt}\n\n"
        "Run a Creator Digital Twin strategy simulation comparing the creator's current strategy against this "
        "hypothetical scenario. Ground historical_evidence in their actual past content/DNA. "
        "Explicitly state in simulation_disclaimer that this is an experimental scenario simulation, not guaranteed future performance."
    )

    res = generate_structured_json(
        db=db,
        user_id=user_id,
        module_name="digital_twin",
        operation="simulate_strategy",
        prompt=prompt,
        system_instruction="You are CreatorMind AI's Creator Digital Twin Simulation Engine.",
        response_schema=DigitalTwinSchema,
        temperature=0.45,
    )

    if mode == "real":
        channel = db.query(Channel).filter(Channel.user_id == user_id).first()
        db.add(
            DigitalTwinSimulation(
                user_id=user_id,
                channel_id=channel.id if channel else None,
                scenario_prompt=scenario_prompt,
                current_strategy_json=res["current_strategy"],
                alternative_strategy_json=res["alternative_strategy"],
                advantages_json=res["potential_advantages"],
                disadvantages_json=res["potential_disadvantages"],
                resource_requirements_json=res["resource_requirements"],
                historical_evidence_json=res["historical_evidence"],
                disclaimer=res["simulation_disclaimer"],
            )
        )
        db.commit()

    return {"mode": mode, "scenario_prompt": scenario_prompt, **res}
