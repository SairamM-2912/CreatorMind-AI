"""
Isolated Demo Mode data.
NEVER mixed with real user account data. Clearly labelled as sample creator data.
"""
from typing import Any

DEMO_CHANNEL: dict[str, Any] = {
    "id": -1,
    "youtube_channel_id": "UC_DEMO_CREATORMIND_01",
    "title": "Aarav Builds (Sample Creator)",
    "description": (
        "Practical AI engineering, indie SaaS breakdowns, and developer productivity workflows "
        "explained clearly for builders in India and worldwide."
    ),
    "thumbnail_url": "https://api.dicebear.com/9.x/initials/svg?seed=AB&backgroundColor=4f46e5",
    "custom_url": "@aaravbuilds_demo",
    "subscriber_count": 48200,
    "subscriber_count_hidden": False,
    "total_views": 2145800,
    "video_count": 74,
    "last_synced_at": "2026-12-01T10:00:00Z",
    "is_demo": True,
}

DEMO_VIDEOS: list[dict[str, Any]] = [
    {
        "id": -101,
        "youtube_video_id": "demo_vid_101",
        "title": "I Built a Micro-SaaS in 48 Hours Using Gemini & FastAPI — Full Architecture",
        "description": "Step-by-step breakdown of building, pricing, and deploying an AI SaaS on Cloud Run.",
        "published_at": "2026-11-24T14:00:00Z",
        "duration_seconds": 842,
        "view_count": 84300,
        "like_count": 4120,
        "comment_count": 286,
        "tags": ["ai saas", "gemini api", "fastapi", "cloud run", "indie hacker"],
        "is_short": False,
    },
    {
        "id": -102,
        "youtube_video_id": "demo_vid_102",
        "title": "Why 90% of AI Wrappers Fail (And What Actually Makes Money in 2026)",
        "description": "Honest post-mortem of 3 AI products and what differentiates workflow tools from wrappers.",
        "published_at": "2026-11-16T14:00:00Z",
        "duration_seconds": 675,
        "view_count": 112400,
        "like_count": 6200,
        "comment_count": 418,
        "tags": ["saas strategy", "ai startup", "product design"],
        "is_short": False,
    },
    {
        "id": -103,
        "youtube_video_id": "demo_vid_103",
        "title": "3 Prompt Engineering Mistakes Slowing Down Your Coding Agent",
        "description": "Quick 55-second breakdown on structured outputs and context budgets.",
        "published_at": "2026-11-10T14:00:00Z",
        "duration_seconds": 55,
        "view_count": 63900,
        "like_count": 3180,
        "comment_count": 94,
        "tags": ["shorts", "prompt engineering", "coding"],
        "is_short": True,
    },
    {
        "id": -104,
        "youtube_video_id": "demo_vid_104",
        "title": "PostgreSQL + pgvector vs Pinecone: Real Cost & Latency Benchmark",
        "description": "Comparing vector search latency and monthly bills for a 100k-document SaaS.",
        "published_at": "2026-11-02T14:00:00Z",
        "duration_seconds": 720,
        "view_count": 51200,
        "like_count": 2490,
        "comment_count": 175,
        "tags": ["pgvector", "postgresql", "vector database", "backend"],
        "is_short": False,
    },
]

DEMO_COMMENTS: list[dict[str, Any]] = [
    {
        "author": "@rohan_dev",
        "text": "Can you do a Hindi/Hinglish version of the FastAPI + Cloud Run deployment guide? My team would love it!",
        "like_count": 48,
        "is_question": True,
    },
    {
        "author": "@neha_codes",
        "text": "Best architecture breakdown on YouTube. How do you handle OAuth token refresh and encryption in production?",
        "like_count": 37,
        "is_question": True,
    },
    {
        "author": "@sam_indie",
        "text": "I tried deploying on Cloud Run but got stuck on CORS and cold starts. Please cover debugging production deployments!",
        "like_count": 29,
        "is_question": False,
    },
    {
        "author": "@vikram_ml",
        "text": "The pgvector benchmark saved us $70/month. More real-world cost comparisons please!",
        "like_count": 64,
        "is_question": False,
    },
    {
        "author": "@tanya_pm",
        "text": "Your hooks in the first 15 seconds are super crisp, though sometimes the mid-video code walkthrough feels a bit rushed.",
        "like_count": 21,
        "is_question": False,
    },
]

DEMO_DNA: dict[str, Any] = {
    "id": -1,
    "version": 1,
    "channel_id": -1,
    "niche": "AI Engineering & Indie SaaS Building",
    "primary_topics": ["AI SaaS Architecture", "Google Gemini API", "FastAPI & PostgreSQL", "Cloud Deployment"],
    "secondary_topics": ["Developer Productivity", "Tech Product Strategy", "Cost Benchmarks"],
    "target_audience": "Software engineers, solo founders, and technical builders (primarily ages 20-34 in India, US, and Europe) shipping AI products.",
    "preferred_language": "English (with occasional Hinglish creator relatability)",
    "content_format": "Deep-dive architecture tutorials (10-14 min) paired with punchy 55s Shorts",
    "typical_video_duration": "11-13 minutes",
    "communication_style": {
        "tone_of_voice": "Direct, pragmatic, builder-to-builder, zero hype",
        "vocabulary": "Technical yet accessible; explains trade-offs with concrete numbers",
        "sentence_structure": "Crisp short sentences for hooks, structured step-by-step explanations in the body",
        "storytelling_approach": "Problem -> Real build/benchmark -> Trade-offs & lessons learned",
        "humour_level": "Light, dry developer humour",
        "emotional_intensity": "Medium-high curiosity, grounded confidence",
        "preferred_opening_style": "Contrarian insight or concrete 48-hour build result in the first 10 seconds",
        "preferred_ending_style": "Actionable takeaway + asking builders what stack they are shipping with",
    },
    "content_patterns": {
        "most_frequently_discussed_topics": ["AI SaaS", "Backend Architecture", "Vector Search", "Cloud Run"],
        "recurring_themes": ["Real production trade-offs", "Cost vs performance", "Shipping fast"],
        "popular_content_formats": ["48-hour build logs", "Benchmark comparisons", "Post-mortems"],
        "common_hook_structures": ["Why X% of Y fail", "I built X in 48 hours", "Real cost breakdown"],
        "storytelling_patterns": ["Architecture diagram first, then live code walkthrough"],
        "high_engagement_topics": ["AI SaaS post-mortems", "Real cost benchmarks"],
    },
    "audience_identity": {
        "frequently_discussed_interests": ["Cloud Run deployment", "OAuth security", "pgvector vs managed vector DBs"],
        "common_questions": ["How do you handle OAuth encryption?", "Can you make a Hindi/Marathi version?"],
        "repeated_requests": ["Production debugging walkthroughs", "Real-world cost comparisons"],
        "available_demographics_note": "Sample demo profile — demographic thresholds simulated only for demo preview.",
        "sentiment_patterns": "Strongly positive on practical benchmarks; constructive requests for slower code pacing and Hindi/Hinglish tutorials.",
    },
    "summary": (
        "Aarav Builds is a pragmatic AI Engineering & Indie SaaS channel known for hype-free architecture breakdowns, "
        "real cost benchmarks, and 48-hour build logs tailored for technical founders."
    ),
    "is_approved": True,
    "user_edited_fields": [],
    "is_demo": True,
}

DEMO_ANALYTICS_SNAPSHOTS: list[dict[str, Any]] = [
    {
        "period_start": "2026-11-03",
        "period_end": "2026-12-01",
        "views": 311800,
        "estimated_minutes_watched": 1496640.0,
        "average_view_duration_seconds": 288.0,
        "average_view_percentage": 46.5,
        "likes": 15990,
        "comments": 973,
        "subscribers_gained": 2480,
        "subscribers_lost": 140,
        "data_source": "demo_sample_data",
    }
]


def get_demo_creator_context() -> dict[str, Any]:
    return {
        "mode": "demo",
        "has_dna": True,
        "dna_version": 1,
        "dna": DEMO_DNA,
        "channel_title": DEMO_CHANNEL["title"],
        "preferences": {"preferred_language": DEMO_DNA["preferred_language"]},
        "semantic_memory": [
            {
                "source_type": "video",
                "title": v["title"],
                "content_text": f"{v['title']} — {v['description']} (Views: {v['view_count']})",
            }
            for v in DEMO_VIDEOS
        ],
    }
