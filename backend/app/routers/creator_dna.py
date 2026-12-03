from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import CreatorDNAProfile, CreatorPreference, User
from app.schemas import CreatorDNAUpdateRequest, SemanticSearchRequest
from app.security import get_current_user
from app.services.creator_dna_service import (
    generate_or_refresh_creator_dna,
    semantic_search_creator_memory,
    serialize_dna,
)
from app.services.gemini_service import GeminiGenerationError, GeminiNotConfiguredError

router = APIRouter(prefix="/api/creator-dna", tags=["creator-dna"])


@router.get("")
def get_creator_dna(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dna = (
        db.query(CreatorDNAProfile)
        .filter(CreatorDNAProfile.user_id == user.id)
        .order_by(CreatorDNAProfile.version.desc())
        .first()
    )
    if not dna:
        return {"has_dna": False, "profile": None}
    return {"has_dna": True, "profile": serialize_dna(dna)}


@router.post("/generate")
def regenerate_creator_dna(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        profile = generate_or_refresh_creator_dna(db, user_id=user.id)
        return {"ok": True, "profile": profile}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except GeminiNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except GeminiGenerationError as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@router.put("")
def update_creator_dna(
    payload: CreatorDNAUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dna = (
        db.query(CreatorDNAProfile)
        .filter(CreatorDNAProfile.user_id == user.id)
        .order_by(CreatorDNAProfile.version.desc())
        .first()
    )
    if not dna:
        raise HTTPException(status_code=404, detail="No Creator DNA profile found to update.")

    edited_fields = set(dna.user_edited_fields_json or [])

    field_map = {
        "niche": "niche",
        "primary_topics": "primary_topics_json",
        "secondary_topics": "secondary_topics_json",
        "target_audience": "target_audience",
        "preferred_language": "preferred_language",
        "content_format": "content_format",
        "typical_video_duration": "typical_video_duration",
        "communication_style": "communication_style_json",
        "content_patterns": "content_patterns_json",
        "audience_identity": "audience_identity_json",
        "summary": "summary",
    }

    for schema_field, model_field in field_map.items():
        val = getattr(payload, schema_field)
        if val is not None:
            setattr(dna, model_field, val)
            edited_fields.add(schema_field)

    if payload.is_approved is not None:
        dna.is_approved = payload.is_approved
    else:
        dna.is_approved = True

    dna.user_edited_fields_json = sorted(edited_fields)

    # Persist key preferences so future generations respect creator overrides
    if payload.preferred_language is not None:
        pref = (
            db.query(CreatorPreference)
            .filter(CreatorPreference.user_id == user.id, CreatorPreference.key == "preferred_language")
            .first()
        )
        if not pref:
            pref = CreatorPreference(user_id=user.id, key="preferred_language", value_json=payload.preferred_language)
            db.add(pref)
        else:
            pref.value_json = payload.preferred_language

    db.commit()
    db.refresh(dna)
    return {"ok": True, "profile": serialize_dna(dna)}


@router.post("/memory-search")
def search_creator_memory(
    payload: SemanticSearchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    hits = semantic_search_creator_memory(db, user_id=user.id, query=payload.query, limit=payload.limit)
    return {"query": payload.query, "results": hits}
