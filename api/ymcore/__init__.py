"""
YojanaMitra eligibility core.

A self-contained, evidence-based eligibility engine:

    User profile + dynamically collected attributes (attribute store)
        + scheme requirements (structured conditions + AI-extracted requirement sets)
        -> deterministic three-valued evaluation
        -> evidence-checked contextual inference (LLM)
        -> classification (eligible / possible / ineligible)
        -> unified questionnaire
        -> permanent attribute storage -> re-evaluation

Modules
-------
attributes    canonical attribute registry, value normalisation, profile form schema
models        SQLAlchemy models (bound to the app's `db` at start-up)
store         the centralised user attribute repository (read snapshot / write)
logic         three-valued comparison and requirement-tree evaluation
structured    converts legacy `conditions` rows into requirement trees
extraction    LLM requirement extraction from the full scheme text (validated)
inference     evidence-checked contextual inference of unknown attributes
questionnaire unified, deduplicated, dependency-aware question generation
pipeline      orchestration: Find My Matches, per-scheme audit, Instant Strict Audit
llm           provider abstraction (Gemini primary, NVIDIA fallback), JSON validation
api           Flask blueprint exposing /api/v2/*
migrate       idempotent schema + data migrations
"""

CORE_VERSION = "2.0.0"
