"""
SQLAlchemy models for the eligibility core.

The Flask app owns the `db` object, so models are created by `define_models(db)`
which is called once from app.py (after the legacy models are defined, before
`db.create_all()`). The resulting classes are exposed on the module-level `M`
namespace so that the rest of ymcore can use them.
"""
from __future__ import annotations

from datetime import datetime
from types import SimpleNamespace

M = SimpleNamespace(db=None, User=None, Scheme=None, Condition=None)


def define_models(db, User, Scheme, Condition):
    """Create the ym_* model classes on the app's SQLAlchemy instance (idempotent)."""
    if M.db is db and getattr(M, "UserAttribute", None) is not None:
        return M

    class UserAttribute(db.Model):
        """Current value of one canonical attribute for one user (the attribute repository)."""
        __tablename__ = "ym_user_attribute"
        __table_args__ = (db.UniqueConstraint("user_id", "attr_id", name="uq_ym_user_attr"),)

        id = db.Column(db.Integer, primary_key=True)
        user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
        attr_id = db.Column(db.String(160), nullable=False)
        value_json = db.Column(db.Text, nullable=False)
        data_type = db.Column(db.String(16), nullable=False)
        source = db.Column(db.String(32), nullable=False)          # profile | questionnaire | strict_audit | document | legacy_profile | ...
        verification = db.Column(db.String(24), nullable=False, default="self_reported")
        collected_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
        updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
        confirmed_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
        valid_until = db.Column(db.DateTime, nullable=True)
        context_json = db.Column(db.Text, nullable=True)

    class UserAttributeHistory(db.Model):
        """Previous / invalidated values. Nothing a user ever told us is silently discarded."""
        __tablename__ = "ym_user_attribute_history"

        id = db.Column(db.Integer, primary_key=True)
        user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
        attr_id = db.Column(db.String(300), nullable=False)
        value_json = db.Column(db.Text, nullable=True)
        source = db.Column(db.String(32), nullable=True)
        verification = db.Column(db.String(24), nullable=True)
        recorded_at = db.Column(db.DateTime, nullable=True)
        replaced_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
        change_reason = db.Column(db.String(40), nullable=False)
        context_json = db.Column(db.Text, nullable=True)

    class AttributeDefinition(db.Model):
        """Dynamic attributes discovered from scheme text (shared across all users and schemes)."""
        __tablename__ = "ym_attribute_definition"

        id = db.Column(db.String(160), primary_key=True)
        label = db.Column(db.String(300), nullable=False)
        data_type = db.Column(db.String(16), nullable=False)
        question = db.Column(db.Text, nullable=False)
        category = db.Column(db.String(40), nullable=True)
        options_json = db.Column(db.Text, nullable=True)
        unit = db.Column(db.String(40), nullable=True)
        min_value = db.Column(db.Float, nullable=True)
        max_value = db.Column(db.Float, nullable=True)
        ttl_days = db.Column(db.Integer, nullable=True)
        help = db.Column(db.Text, nullable=True)
        merged_into = db.Column(db.String(160), nullable=True)
        created_from_scheme_id = db.Column(db.Integer, nullable=True)
        usage_count = db.Column(db.Integer, nullable=False, default=0)
        created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

        def as_row(self) -> dict:
            import json
            return {
                "id": self.id, "label": self.label, "data_type": self.data_type, "question": self.question,
                "category": self.category, "options": json.loads(self.options_json or "[]"), "unit": self.unit,
                "min_value": self.min_value, "max_value": self.max_value, "ttl_days": self.ttl_days,
                "help": self.help, "merged_into": self.merged_into,
            }

    class SchemeRequirementSet(db.Model):
        """AI-extracted, evidence-validated requirement set for one version of a scheme's text."""
        __tablename__ = "ym_scheme_requirements"

        id = db.Column(db.Integer, primary_key=True)
        scheme_id = db.Column(db.Integer, db.ForeignKey("scheme.id", ondelete="CASCADE"), nullable=False, index=True)
        text_hash = db.Column(db.String(64), nullable=False, index=True)
        version = db.Column(db.Integer, nullable=False, default=1)
        status = db.Column(db.String(16), nullable=False)          # ok | incomplete | failed
        requirements_json = db.Column(db.Text, nullable=True)
        logic_json = db.Column(db.Text, nullable=True)
        documents_json = db.Column(db.Text, nullable=True)
        review_json = db.Column(db.Text, nullable=True)            # verdicts on legacy structured conditions
        notes_json = db.Column(db.Text, nullable=True)             # admin notes, rejected items
        summary = db.Column(db.Text, nullable=True)
        provider = db.Column(db.String(32), nullable=True)
        model = db.Column(db.String(120), nullable=True)
        error = db.Column(db.Text, nullable=True)
        created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    class Inference(db.Model):
        """Evidence-backed inference of an attribute from other facts (never a confirmed attribute)."""
        __tablename__ = "ym_inference"
        __table_args__ = (db.UniqueConstraint("user_id", "attr_id", name="uq_ym_inference"),)

        id = db.Column(db.Integer, primary_key=True)
        user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
        attr_id = db.Column(db.String(160), nullable=False)
        status = db.Column(db.String(16), nullable=False)          # inferred | unknown
        value_json = db.Column(db.Text, nullable=True)
        evidence_json = db.Column(db.Text, nullable=True)
        explanation = db.Column(db.Text, nullable=True)
        fingerprint = db.Column(db.String(64), nullable=False)
        provider = db.Column(db.String(32), nullable=True)
        created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    class MatchRun(db.Model):
        """Result of one Find My Matches evaluation (re-used only while the fingerprints match)."""
        __tablename__ = "ym_match_run"

        id = db.Column(db.Integer, primary_key=True)
        user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
        profile_fp = db.Column(db.String(64), nullable=False)
        requirements_fp = db.Column(db.String(64), nullable=False)
        status = db.Column(db.String(16), nullable=False, default="complete")
        summary_json = db.Column(db.Text, nullable=True)
        results_json = db.Column(db.Text, nullable=True)
        questionnaire_json = db.Column(db.Text, nullable=True)
        created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    class AttributePair(db.Model):
        """Remembered semantic-equivalence decisions between two dynamic attributes."""
        __tablename__ = "ym_attribute_pair"

        pair_key = db.Column(db.String(330), primary_key=True)   # "<a>|<b>" with a < b
        equivalent = db.Column(db.Boolean, nullable=False)
        reason = db.Column(db.Text, nullable=True)
        provider = db.Column(db.String(32), nullable=True)
        decided_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    class QuestionnaireSheet(db.Model):
        """A printable answer sheet: the exact questions/option letters printed, for reliable scanning."""
        __tablename__ = "ym_questionnaire_sheet"

        code = db.Column(db.String(16), primary_key=True)          # printed on the sheet, e.g. YMS-7K3QX9
        user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
        scope = db.Column(db.String(40), nullable=False, default="matches")   # matches | scheme:<id>
        items_json = db.Column(db.Text, nullable=False)
        scans_json = db.Column(db.Text, nullable=True)
        created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    class CoreMigration(db.Model):
        __tablename__ = "ym_migration"

        id = db.Column(db.String(80), primary_key=True)
        applied_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
        details = db.Column(db.Text, nullable=True)

    M.db = db
    M.User = User
    M.Scheme = Scheme
    M.Condition = Condition
    M.UserAttribute = UserAttribute
    M.UserAttributeHistory = UserAttributeHistory
    M.AttributeDefinition = AttributeDefinition
    M.SchemeRequirementSet = SchemeRequirementSet
    M.Inference = Inference
    M.MatchRun = MatchRun
    M.AttributePair = AttributePair
    M.QuestionnaireSheet = QuestionnaireSheet
    M.CoreMigration = CoreMigration
    return M
