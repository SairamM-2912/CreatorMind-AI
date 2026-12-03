from fastapi import APIRouter

from app.services.demo_service import (
    DEMO_ANALYTICS_SNAPSHOTS,
    DEMO_CHANNEL,
    DEMO_COMMENTS,
    DEMO_DNA,
    DEMO_VIDEOS,
)

router = APIRouter(prefix="/api/demo", tags=["demo"])


@router.get("/workspace")
def get_demo_workspace():
    """
    Returns strictly isolated Demo Mode sample creator data.
    Never mixed with real user accounts.
    """
    return {
        "mode": "demo",
        "banner": "Demo Mode Active — Exploring with sample creator 'Aarav Builds'. Real account data is completely separate.",
        "channel": DEMO_CHANNEL,
        "videos": DEMO_VIDEOS,
        "comments": DEMO_COMMENTS,
        "analytics_snapshots": DEMO_ANALYTICS_SNAPSHOTS,
        "creator_dna": DEMO_DNA,
    }
