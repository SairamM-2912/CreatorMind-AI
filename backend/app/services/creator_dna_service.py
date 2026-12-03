import math
import logging
from typing import Any, Optional

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import IS_SQLITE
from app.models import (
    Channel,
    Comment,
    CreatorDNAProfile,
    CreatorMemoryChunk,
    CreatorPreference,
    Transcript,
    Video,
)
from app.services.gemini_service import generate_embedding, generate_structured_json

logger = logging.getLogger(__name__)


class CommunicationStyleSchema(BaseModel):
    tone_of_voice: str
    vocabulary: str
    sentence_structure: str
    storytelling_approach: str
    humour_level: str
    emotional_intensity: str
    preferred_opening_style: str
    preferred_ending_style: str


class ContentPatternsSchema(BaseModel):
    most_frequently_discussed_topics: list[str]
    recurring_themes: list[str]
    popular_content_formats: list[str]
    common_hook_structures: list[str]
    storytelling_patterns: list[str]
    high_engagement_topics: list[str]


class AudienceIdentitySchema(BaseModel):
    frequently_discussed_interests: list[str]
    common_questions: list[str]
    repeated_requests: list[str]
    available_demographics_note: str
    sentiment_patterns: str


class CreatorDNASchema(BaseModel):
    niche: str
    primary_topics: list[str]
    secondary_topics: list[str]
    target_audience: str
    preferred_language: str
    content_format: str
    typical_video_duration: str
    communication_style: CommunicationStyleSchema
    content_patterns: ContentPatternsSchema
    audience_identity: AudienceIdentitySchema
    summary: str = Field(description="Concise 2-3 sentence synthesis of this creator's identity.")


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def index_creator_memory_chunk(
    db: Session,
    user_id: int,
    source_type: str,
    source_id: Optional[int],
    title: str,
    content_text: str,
    metadata: Optional[dict[str, Any]] = None,
) -> CreatorMemoryChunk:
    embedding = generate_embedding(f"{title}\n{content_text}")
    existing = (
        db.query(CreatorMemoryChunk)
        .filter(
            CreatorMemoryChunk.user_id == user_id,
            CreatorMemoryChunk.source_type == source_type,
            CreatorMemoryChunk.source_id == source_id,
        )
        .first()
    )
    if existing:
        existing.title = title[:500]
        existing.content_text = content_text
        if embedding is not None:
            existing.embedding = embedding
        existing.metadata_json = metadata or {}
        db.commit()
        db.refresh(existing)
        return existing

    chunk = CreatorMemoryChunk(
        user_id=user_id,
        source_type=source_type,
        source_id=source_id,
        title=title[:500],
        content_text=content_text,
        embedding=embedding,
        metadata_json=metadata or {},
    )
    db.add(chunk)
    db.commit()
    db.refresh(chunk)
    return chunk


def serialize_dna(dna: CreatorDNAProfile) -> dict[str, Any]:
    return {
        "id": dna.id,
        "version": dna.version,
        "channel_id": dna.channel_id,
        "niche": dna.niche,
        "primary_topics": dna.primary_topics_json,
        "secondary_topics": dna.secondary_topics_json,
        "target_audience": dna.target_audience,
        "preferred_language": dna.preferred_language,
        "content_format": dna.content_format,
        "typical_video_duration": dna.typical_video_duration,
        "communication_style": dna.communication_style_json,
        "content_patterns": dna.content_patterns_json,
        "audience_identity": dna.audience_identity_json,
        "summary": dna.summary,
        "is_approved": dna.is_approved,
        "user_edited_fields": dna.user_edited_fields_json,
        "created_at": dna.created_at,
        "updated_at": dna.updated_at,
    }


def generate_or_refresh_creator_dna(
    db: Session,
    user_id: int,
    channel_id: Optional[int] = None,
) -> dict[str, Any]:
    channel = (
        db.query(Channel).filter(Channel.id == channel_id, Channel.user_id == user_id).first()
        if channel_id
        else db.query(Channel).filter(Channel.user_id == user_id).first()
    )
    if not channel:
        raise ValueError("No synchronised YouTube channel found. Connect and sync your channel first.")

    videos = (
        db.query(Video)
        .filter(Video.channel_id == channel.id)
        .order_by(Video.published_at.desc())
        .limit(20)
        .all()
    )
    comments = (
        db.query(Comment)
        .join(Video, Comment.video_id == Video.id)
        .filter(Video.channel_id == channel.id)
        .order_by(Comment.like_count.desc())
        .limit(40)
        .all()
    )
    transcripts = (
        db.query(Transcript)
        .filter(Transcript.user_id == user_id)
        .order_by(Transcript.created_at.desc())
        .limit(5)
        .all()
    )

    video_summaries = [
        {
            "title": v.title,
            "description": v.description[:300],
            "views": v.view_count,
            "likes": v.like_count,
            "comments": v.comment_count,
            "duration_seconds": v.duration_seconds,
            "is_short": v.is_short,
            "tags": v.tags_json[:8],
        }
        for v in videos
    ]
    comment_texts = [c.text[:200] for c in comments]
    transcript_snippets = [t.content[:600] for t in transcripts]

    prompt = (
        "Analyse the following authorised YouTube channel data and produce a detailed, accurate Creator DNA profile.\n"
        "Only infer from the provided evidence; do not invent unavailable demographics or metrics.\n\n"
        f"Channel Title: {channel.title}\n"
        f"Channel Description: {channel.description}\n"
        f"Country: {channel.country or 'Unknown'}\n"
        f"Subscribers: {'Hidden' if channel.subscriber_count_hidden else channel.subscriber_count}\n"
        f"Total Views: {channel.total_views}\n\n"
        f"Recent Videos ({len(video_summaries)}):\n{video_summaries}\n\n"
        f"Sample Public Comments ({len(comment_texts)}):\n{comment_texts}\n\n"
        f"Uploaded Transcripts ({len(transcript_snippets)}):\n{transcript_snippets}\n"
    )

    dna_data = generate_structured_json(
        db=db,
        user_id=user_id,
        module_name="creator_dna",
        operation="generate_creator_dna",
        prompt=prompt,
        system_instruction=(
            "You are CreatorMind AI's Creative Identity Engine. "
            "Extract an authentic, specific Creator DNA profile grounded strictly in the creator's actual channel data."
        ),
        response_schema=CreatorDNASchema,
        temperature=0.35,
    )

    latest = (
        db.query(CreatorDNAProfile)
        .filter(CreatorDNAProfile.user_id == user_id)
        .order_by(CreatorDNAProfile.version.desc())
        .first()
    )
    next_version = (latest.version + 1) if latest else 1

    profile = CreatorDNAProfile(
        user_id=user_id,
        channel_id=channel.id,
        version=next_version,
        niche=dna_data["niche"],
        primary_topics_json=dna_data["primary_topics"],
        secondary_topics_json=dna_data["secondary_topics"],
        target_audience=dna_data["target_audience"],
        preferred_language=dna_data["preferred_language"],
        content_format=dna_data["content_format"],
        typical_video_duration=dna_data["typical_video_duration"],
        communication_style_json=dna_data["communication_style"],
        content_patterns_json=dna_data["content_patterns"],
        audience_identity_json=dna_data["audience_identity"],
        summary=dna_data["summary"],
        is_approved=False,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)

    # Index Creator DNA + top videos into Creator Memory for semantic retrieval
    index_creator_memory_chunk(
        db=db,
        user_id=user_id,
        source_type="dna",
        source_id=profile.id,
        title=f"Creator DNA v{profile.version} ({profile.niche})",
        content_text=f"{profile.summary}\nTopics: {', '.join(profile.primary_topics_json)}\nAudience: {profile.target_audience}",
        metadata={"version": profile.version},
    )
    for v in videos[:12]:
        index_creator_memory_chunk(
            db=db,
            user_id=user_id,
            source_type="video",
            source_id=v.id,
            title=v.title,
            content_text=f"{v.title}\n{v.description[:600]}\nTags: {', '.join(v.tags_json[:8])}",
            metadata={"views": v.view_count, "youtube_video_id": v.youtube_video_id},
        )

    return serialize_dna(profile)


def semantic_search_creator_memory(
    db: Session,
    user_id: int,
    query: str,
    limit: int = 5,
) -> list[dict[str, Any]]:
    chunks = (
        db.query(CreatorMemoryChunk)
        .filter(CreatorMemoryChunk.user_id == user_id)
        .all()
    )
    if not chunks:
        return []

    query_embedding = generate_embedding(query)

    if not IS_SQLITE and query_embedding is not None:
        try:
            pg_results = (
                db.query(CreatorMemoryChunk)
                .filter(
                    CreatorMemoryChunk.user_id == user_id,
                    CreatorMemoryChunk.embedding.isnot(None),
                )
                .order_by(CreatorMemoryChunk.embedding.cosine_distance(query_embedding))
                .limit(limit)
                .all()
            )
            if pg_results:
                return [
                    {
                        "id": c.id,
                        "source_type": c.source_type,
                        "title": c.title,
                        "content_text": c.content_text[:400],
                        "metadata": c.metadata_json,
                    }
                    for c in pg_results
                ]
        except Exception as exc:
            logger.warning("pgvector query fallback to Python cosine similarity: %s", exc)

    scored: list[tuple[float, CreatorMemoryChunk]] = []
    q_words = set(query.lower().split())
    for c in chunks:
        if query_embedding is not None and isinstance(c.embedding, list):
            score = _cosine_similarity(query_embedding, c.embedding)
        else:
            text_words = set(f"{c.title} {c.content_text}".lower().split())
            overlap = len(q_words & text_words)
            score = overlap / max(len(q_words), 1)
        scored.append((score, c))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [
        {
            "id": c.id,
            "source_type": c.source_type,
            "title": c.title,
            "content_text": c.content_text[:400],
            "similarity_score": round(score, 4),
            "metadata": c.metadata_json,
        }
        for score, c in scored[:limit]
    ]


def retrieve_creator_context(
    db: Session,
    user_id: int,
    query_text: str,
    mode: str = "real",
) -> dict[str, Any]:
    """
    Retrieve personalised Creator DNA + semantic memory context before any AI module runs.
    Strictly isolates demo mode from real account mode.
    """
    if mode == "demo":
        from app.services.demo_service import get_demo_creator_context

        return get_demo_creator_context()

    dna = (
        db.query(CreatorDNAProfile)
        .filter(CreatorDNAProfile.user_id == user_id)
        .order_by(CreatorDNAProfile.version.desc())
        .first()
    )
    channel = db.query(Channel).filter(Channel.user_id == user_id).first()
    prefs = db.query(CreatorPreference).filter(CreatorPreference.user_id == user_id).all()
    memory_hits = semantic_search_creator_memory(db, user_id, query_text, limit=5)

    return {
        "mode": "real",
        "has_dna": dna is not None,
        "dna_version": dna.version if dna else None,
        "dna": serialize_dna(dna) if dna else None,
        "channel_title": channel.title if channel else None,
        "preferences": {p.key: p.value_json for p in prefs},
        "semantic_memory": memory_hits,
    }
