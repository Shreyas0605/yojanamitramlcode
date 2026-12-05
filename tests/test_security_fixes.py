"""Security regression tests for upload isolation, IDOR, session separation, and auth hardening."""
import sys
from unittest.mock import patch
from werkzeug.security import generate_password_hash

from ymcore.models import M


def _model(name):
    return {c.__name__: c for c in M.db.Model.__subclasses__()}[name]


def _make_user(email, name="Test User", password="Password123!"):
    user = M.User(
        name=name,
        email=email,
        password_hash=generate_password_hash(password),
    )
    M.db.session.add(user)
    M.db.session.commit()
    return user


def _make_admin(email, password="AdminPassword123!"):
    admin = _model("Admin")(
        email=email,
        password_hash=generate_password_hash(password),
    )
    M.db.session.add(admin)
    M.db.session.commit()
    return admin


def _make_center(email, center_name, password="CenterPassword123!"):
    user = _make_user(email, name=center_name, password=password)
    access = _model("LocalAdminAccess")(
        user_id=user.id,
        center_name=center_name,
        status="approved",
    )
    M.db.session.add(access)
    M.db.session.commit()
    return user, access


def test_upload_folder_outside_static_and_uploads_route_blocked(flask_app):
    assert not flask_app.config["UPLOAD_FOLDER"].replace("\\", "/").startswith("static/")
    client = flask_app.test_client()
    resp = client.get("/uploads/documents/any_file.pdf")
    assert resp.status_code == 403


def test_test_notifications_requires_admin(flask_app):
    with flask_app.app_context():
        u = _make_user("notif_target@example.com")
        uid, uemail = u.id, u.email

    client = flask_app.test_client()
    assert client.get(f"/api/test-notifications?email={uemail}").status_code == 403

    with client.session_transaction() as sess:
        sess["user_id"] = uid
        sess["user_type"] = "user"
    assert client.get(f"/api/test-notifications?email={uemail}").status_code == 403


def test_admin_login_does_not_collide_with_user_id_session(flask_app):
    with flask_app.app_context():
        u = _make_user("victim_user@example.com", name="Victim")
        admin = _make_admin("sec_admin@example.com", password="AdminPassword123!")
        uid, admin_id, admin_email = u.id, admin.id, admin.email

    client = flask_app.test_client()
    resp = client.post("/api/login", json={"email": admin_email, "password": "AdminPassword123!"})
    assert resp.status_code == 200

    with client.session_transaction() as sess:
        assert sess.get("user_type") == "admin"
        assert sess.get("admin_id") == admin_id
        assert "user_id" not in sess

    assert client.get("/api/profile").status_code == 401
    assert client.get("/api/documents").status_code == 401
    assert client.get(f"/api/view-document/{uid}").status_code == 401


def test_center_idor_blocks_other_users_and_other_centers(flask_app):
    with flask_app.app_context():
        _, center_a = _make_center("center_a@example.com", "Center A")
        _, center_b = _make_center("center_b@example.com", "Center B")
        standalone_user = _make_user("standalone@example.com", name="Standalone")
        own_ben = _make_user("own_ben@example.com", name="Own Ben")
        other_ben = _make_user("other_ben@example.com", name="Other Ben")
        M.db.session.add(_model("CenterActivity")(local_admin_id=center_a.id, user_id=own_ben.id, action="user_registered"))
        M.db.session.add(_model("CenterActivity")(local_admin_id=center_b.id, user_id=other_ben.id, action="user_registered"))
        M.db.session.commit()

        center_a_user_id = center_a.user_id
        center_a_id = center_a.id
        own_member = f"YM-{own_ben.id:06d}"
        other_member = f"YM-{other_ben.id:06d}"
        standalone_member = f"YM-{standalone_user.id:06d}"

    client = flask_app.test_client()
    with client.session_transaction() as sess:
        sess["user_id"] = center_a_user_id
        sess["user_type"] = "user"
        sess["local_admin_id"] = center_a_id

    # Own beneficiary succeeds
    assert client.get(f"/api/v2/center/users/{own_member}/profile").status_code == 200

    # Other center's beneficiary and standalone user are blocked (404)
    for forbidden_member in (other_member, standalone_member):
        assert client.get(f"/api/v2/center/users/{forbidden_member}/profile").status_code == 404
        assert client.put(f"/api/v2/center/users/{forbidden_member}/profile", json={"account": {"name": "Hacked"}}).status_code == 404
        assert client.get(f"/api/v2/center/users/{forbidden_member}/questionnaire").status_code == 404
        assert client.get(f"/api/v2/center/users/{forbidden_member}/eligible-schemes").status_code == 404


def test_admin_and_local_admin_logins_are_rate_limited(flask_app):
    client = flask_app.test_client()

    for _ in range(5):
        r = client.post("/api/admin/login", json={"email": "rl_admin@example.com", "password": "wrong"})
        assert r.status_code == 401
    assert client.post("/api/admin/login", json={"email": "rl_admin@example.com", "password": "wrong"}).status_code == 429

    for _ in range(5):
        r = client.post("/api/local-admin/login", json={"email": "rl_local@example.com", "password": "wrong"})
        assert r.status_code == 401
    assert client.post("/api/local-admin/login", json={"email": "rl_local@example.com", "password": "wrong"}).status_code == 429


def test_google_auth_requires_verified_email_and_clears_prior_session(flask_app):
    client = flask_app.test_client()
    with client.session_transaction() as sess:
        sess["admin_id"] = 999
        sess["user_type"] = "admin"

    with patch("google.oauth2.id_token.verify_oauth2_token", return_value={"email": "unverified@example.com", "email_verified": False}):
        resp = client.post("/api/auth/google", json={"credential": "fake"})
        assert resp.status_code == 401

    with patch("google.oauth2.id_token.verify_oauth2_token", return_value={"email": "VerifiedUser@example.com", "email_verified": True, "name": "Verified"}):
        resp = client.post("/api/auth/google", json={"credential": "fake"})
        assert resp.status_code == 200

    with client.session_transaction() as sess:
        assert "admin_id" not in sess
        assert sess.get("user_type") == "user"
        assert sess.get("user_id") is not None
