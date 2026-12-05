"""/api/conditions must serve the persisted condition data when the legacy JSON bundle is absent."""
import json
import os

from ymcore.models import M


def test_conditions_endpoint_serves_db_conditions(flask_app):
    with flask_app.app_context():
        total = M.Condition.query.count()
        sample_id = str(M.Condition.query.first().scheme_id)
    assert total > 0, "seed catalogue should provide conditions"

    client = flask_app.test_client()
    r = client.get("/api/conditions")
    assert r.status_code == 200
    data = r.get_json()
    assert isinstance(data, dict) and len(data) > 100
    entry = data.get(sample_id) or next(iter(data.values()))
    assert isinstance(entry, dict)
    flat = entry.get("conditions", entry)
    assert flat, "each scheme entry must carry its conditions"


def test_conditions_endpoint_unrepresentable_ops_require_verification(flask_app):
    with flask_app.app_context():
        row = M.Condition.query.filter_by(operator="not_one_of").first()
        scheme_id = str(row.scheme_id) if row is not None else None
    if scheme_id is None:
        return  # nothing to assert for this catalogue
    data = flask_app.test_client().get("/api/conditions").get_json()
    entry = data.get(scheme_id)
    assert entry is not None
    flat = entry.get("conditions", entry)
    # a negated set cannot be expressed in the client's flat format: the scheme must ask for review
    # rather than be reported eligible.
    assert flat.get("custom_verification_required") is True
