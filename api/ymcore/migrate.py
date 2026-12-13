"""
Idempotent schema creation and data migrations for the eligibility core.

* Only *new* tables are created; existing tables and data are never altered or deleted.
* `legacy_profiles_v1` imports every user's existing profile columns into the attribute
  repository. Values that cannot be trusted (garbage such as religion="Yes", or zeros that
  the old form produced for blank fields) are NOT imported as facts; they are preserved
  in the attribute history with reason "legacy_invalid" / "legacy_ambiguous".
* `legacy_answers_v1` preserves every old free-form question answer
  (user_profile_attributes, question_answers) in the attribute history. Their field names
  are unstructured labels ("Existing Sanitation Facility, Lack of Toilet Facility"), so they
  are kept for reference but do not influence eligibility.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime

from sqlalchemy import inspect, text

from . import attributes as A
from .attributes import STATIC
from .models import M
from .store import _col

log = logging.getLogger("ymcore.migrate")

# zeros the old form wrote for blank inputs (parseInt('') || 0)
AMBIGUOUS_ZERO = {"annual_income", "annual_family_income", "num_daughters", "num_sons", "num_children", "age",
                  "land_size_acres", "total_family_members", "years_in_state", "exam_percentage"}


def ensure_schema():
    tables = [M.UserAttribute.__table__, M.UserAttributeHistory.__table__, M.AttributeDefinition.__table__,
              M.SchemeRequirementSet.__table__, M.Inference.__table__, M.MatchRun.__table__,
              M.AttributePair.__table__, M.QuestionnaireSheet.__table__, M.CoreMigration.__table__]
    M.db.metadata.create_all(bind=M.db.engine, tables=tables, checkfirst=True)


def _applied(mid: str) -> bool:
    return M.CoreMigration.query.get(mid) is not None


def _record(mid: str, details: dict):
    M.db.session.add(M.CoreMigration(id=mid, applied_at=datetime.utcnow(), details=json.dumps(details)))


def migrate_legacy_profiles() -> dict:
    stats = {"users": 0, "imported": 0, "invalid": 0, "ambiguous": 0, "skipped_existing": 0}
    for user in M.User.query.all():
        stats["users"] += 1
        existing = {r.attr_id for r in M.UserAttribute.query.filter_by(user_id=user.id).all()}
        when = user.created_at or datetime.utcnow()
        disabled = A.decode_column(STATIC["is_disabled"], getattr(user, "disability", None))
        owns_land = A.decode_column(STATIC["owns_agricultural_land"], getattr(user, "own_agricultural_land", None))
        has_dob = bool(A.decode_column(STATIC["date_of_birth"], getattr(user, "dob", None)))
        for attr in STATIC.values():
            col = _col(attr)
            if not col:
                continue
            raw = getattr(user, col, None)
            if raw is None or (isinstance(raw, str) and raw.strip() == ""):
                continue
            if attr.id in existing:
                stats["skipped_existing"] += 1
                continue
            val = A.decode_column(attr, raw)
            reason = None
            if val is None:
                reason = "legacy_invalid"
            elif attr.id in AMBIGUOUS_ZERO and val == 0:
                reason = "legacy_ambiguous"
            elif attr.id == "age" and has_dob:
                continue  # derived from the date of birth
            elif attr.id in ("disability_percentage", "disability_type") and disabled is not True:
                reason = "legacy_ambiguous"
            elif attr.id == "land_size_acres" and owns_land is not True:
                reason = "legacy_ambiguous"
            if reason:
                M.db.session.add(M.UserAttributeHistory(
                    user_id=user.id, attr_id=attr.id, value_json=json.dumps(raw if not isinstance(raw, datetime) else str(raw)),
                    source="legacy_profile", recorded_at=when, replaced_at=datetime.utcnow(), change_reason=reason,
                    context_json=json.dumps({"column": col})))
                stats["invalid" if reason == "legacy_invalid" else "ambiguous"] += 1
                continue
            M.db.session.add(M.UserAttribute(
                user_id=user.id, attr_id=attr.id, value_json=json.dumps(val), data_type=attr.type,
                source="legacy_profile", verification="self_reported", collected_at=when, updated_at=when,
                confirmed_at=when, context_json=json.dumps({"migrated_from_column": col})))
            stats["imported"] += 1
    return stats


def migrate_legacy_answers() -> dict:
    stats = {"user_profile_attributes": 0, "question_answers": 0}
    insp = inspect(M.db.engine)
    tables = set(insp.get_table_names())
    conn = M.db.session
    if "user_profile_attributes" in tables:
        for user_id, field, value, source, answered_at in conn.execute(
                text("SELECT user_id, field, value, source, answered_at FROM user_profile_attributes")).fetchall():
            M.db.session.add(M.UserAttributeHistory(
                user_id=user_id, attr_id=("legacy:" + str(field))[:300], value_json=json.dumps(value),
                source="legacy_answer", recorded_at=_dt(answered_at), replaced_at=datetime.utcnow(),
                change_reason="legacy_unmapped_answer", context_json=json.dumps({"table": "user_profile_attributes",
                                                                                 "original_source": source})))
            stats["user_profile_attributes"] += 1
    if "question_answers" in tables:
        for user_id, qid, field, value, ctx, answered_at in conn.execute(
                text("SELECT user_id, question_id, field, value, context, answered_at FROM question_answers")).fetchall():
            M.db.session.add(M.UserAttributeHistory(
                user_id=user_id, attr_id=("legacy:" + str(field))[:300], value_json=json.dumps(value),
                source="legacy_answer", recorded_at=_dt(answered_at), replaced_at=datetime.utcnow(),
                change_reason="legacy_unmapped_answer",
                context_json=json.dumps({"table": "question_answers", "question_id": qid, "context": ctx})))
            stats["question_answers"] += 1
    return stats


def migrate_post_matric_scholarship_conflict() -> dict:
    """Link the SC post-matric record whose published text bars other scholarships.

    This is a separate catalog row from ID 19, despite its near-identical name.
    Its eligibility text and the disability scholarship's exclusions both prohibit
    concurrent scholarships, so keep the catalog relation reciprocal.
    """
    target = M.Scheme.query.get(3099)
    partner = M.Scheme.query.get(42)
    if not target or not partner:
        return {"updated": 0, "reason": "scheme_record_missing"}

    target_name = (target.name or "").lower().replace("-", "").replace(" ", "")
    partner_name = (partner.name or "").lower().replace("-", "").replace(" ", "")
    if target_name != "postmatricscholarshipforscstudents" or partner_name != "scholarshipsforstudentswithdisabilities":
        return {"updated": 0, "reason": "scheme_identity_mismatch"}
    if "will not hold any other scholarship" not in (target.eligibility or "").lower():
        return {"updated": 0, "reason": "target_exclusion_not_confirmed"}
    if "cannot hold any other scholarship" not in (partner.exclusions or "").lower():
        return {"updated": 0, "reason": "partner_exclusion_not_confirmed"}

    updated = 0
    for scheme, other_id in ((target, partner.id), (partner, target.id)):
        try:
            refs = json.loads(scheme.mutually_exclusive_with or "[]")
        except (TypeError, ValueError):
            return {"updated": updated, "reason": "invalid_existing_conflict_data"}
        if not isinstance(refs, list):
            return {"updated": updated, "reason": "invalid_existing_conflict_data"}
        if not any(str(ref) == str(other_id) for ref in refs):
            refs.append(other_id)
            scheme.mutually_exclusive_with = json.dumps(refs)
            updated += 1
    return {"updated": updated, "scheme_ids": [target.id, partner.id]}


def _dt(v):
    if isinstance(v, datetime):
        return v
    try:
        return datetime.fromisoformat(str(v)) if v else None
    except ValueError:
        return None


MIGRATIONS = [
    ("legacy_profiles_v1", migrate_legacy_profiles),
    ("legacy_answers_v1", migrate_legacy_answers),
    ("post_matric_scholarship_conflict_v1", migrate_post_matric_scholarship_conflict),
]


def run_all() -> dict:
    """Create missing ym_* tables and apply pending data migrations (each in its own transaction)."""
    ensure_schema()
    applied = {}
    for mid, fn in MIGRATIONS:
        if _applied(mid):
            continue
        try:
            stats = fn()
            _record(mid, stats)
            M.db.session.commit()
            applied[mid] = stats
            log.info("ymcore migration %s applied: %s", mid, stats)
        except Exception as e:
            M.db.session.rollback()
            log.exception("ymcore migration %s failed: %s", mid, e)
            applied[mid] = {"error": str(e)}
    return applied
