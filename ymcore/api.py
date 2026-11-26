"""
Flask blueprint: /api/v2/*

User endpoints act only on the logged-in user (session['user_id'] with user_type 'user');
user ids are never taken from the request, which guarantees per-user data isolation.
"""
from __future__ import annotations

import logging
import threading
from functools import wraps

from flask import Blueprint, jsonify, request, session

from . import attributes as A
from . import extraction, llm, pipeline, store
from .attributes import REGISTRY
from .models import M

log = logging.getLogger("ymcore.api")

_user_locks: dict[int, threading.Lock] = {}
_locks_guard = threading.Lock()


def _lock_for(uid: int) -> threading.Lock:
    with _locks_guard:
        return _user_locks.setdefault(uid, threading.Lock())


def current_user():
    uid = session.get("user_id")
    if not uid or session.get("user_type", "user") != "user":
        return None
    return M.User.query.get(uid)


def require_user(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = current_user()
        if user is None:
            return jsonify({"error": "not_authenticated", "message": "Please log in."}), 401
        try:
            return fn(user, *args, **kwargs)
        except store.ProfileValidationError as e:
            M.db.session.rollback()
            return jsonify({"error": "validation_failed", "errors": e.errors}), 400
        except Exception:
            M.db.session.rollback()
            log.exception("api error in %s", fn.__name__)
            return jsonify({"error": "server_error", "message": "Something went wrong. Please try again."}), 500
    return wrapper


def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id") or session.get("user_type") != "admin":
            return jsonify({"error": "admin_only"}), 403
        try:
            return fn(*args, **kwargs)
        except Exception as e:
            M.db.session.rollback()
            log.exception("admin api error")
            return jsonify({"error": "server_error", "message": str(e)[:300]}), 500
    return wrapper


def _account(user) -> dict:
    return {"id": user.id, "name": user.name, "email": user.email, "mobile": user.mobile}


def _profile_payload(user, snap=None) -> dict:
    snap = snap or store.snapshot(user)
    out = snap.public()
    out["account"] = _account(user)
    return out


def create_blueprint(app) -> Blueprint:
    bp = Blueprint("ymcore", __name__, url_prefix="/api/v2")
    extraction.QUEUE.init_app(app)
    try:
        pipeline.install_invalidation_hooks(M.db)
    except Exception as e:  # pragma: no cover - defensive
        log.warning("could not install index invalidation hooks: %s", e)

    def _warm():
        try:
            with app.app_context():
                pipeline.INDEX.ensure()
                M.db.session.remove()
        except Exception as e:  # warm-up is best effort
            log.info("index warm-up skipped: %s", e)

    import os as _os
    if _os.getenv("YM_WARM_INDEX", "1") == "1":
        threading.Timer(2.0, _warm).start()

    # ------------------------------------------------------------------ catalogue
    @bp.get("/attributes")
    def attributes_catalogue():
        store.refresh_registry()
        return jsonify({"attributes": [a.public() for a in REGISTRY.all()]})

    # ------------------------------------------------------------------ profile
    @bp.get("/profile")
    @require_user
    def get_profile(user):
        return jsonify(_profile_payload(user))

    @bp.route("/profile", methods=["PUT", "PATCH", "POST"])
    @require_user
    def put_profile(user):
        body = request.get_json(silent=True) or {}
        acct = body.get("account") or {}
        errors = {}
        if "name" in acct:
            name = (acct.get("name") or "").strip()
            if not name:
                errors["name"] = "Name cannot be empty"
            elif len(name) > 100:
                errors["name"] = "Name is too long"
        if "mobile" in acct and acct.get("mobile"):
            mob = "".join(ch for ch in str(acct["mobile"]) if ch.isdigit() or ch == "+")
            if len(mob.lstrip("+")) < 10 or len(mob) > 15:
                errors["mobile"] = "Enter a valid mobile number"
        if errors:
            return jsonify({"error": "validation_failed", "errors": errors}), 400
        values = body.get("attributes") or {}
        if not isinstance(values, dict):
            return jsonify({"error": "validation_failed", "errors": {"attributes": "must be an object"}}), 400
        # account fields are applied in the same transaction as the attributes
        if "name" in acct:
            user.name = acct["name"].strip()
        if "mobile" in acct:
            user.mobile = ("".join(ch for ch in str(acct["mobile"] or "") if ch.isdigit() or ch == "+") or None)
        result = store.set_attributes(user, values, source="profile", confirm=body.get("confirm") or [],
                                      context={"via": "edit_profile"})
        return jsonify({"ok": True, "result": result, "profile": _profile_payload(user)})

    @bp.get("/profile/history")
    @require_user
    def profile_history(user):
        return jsonify({"history": store.history(user)})

    # ------------------------------------------------------------------ matches
    @bp.post("/matches")
    @require_user
    def run_matches(user):
        body = request.get_json(silent=True) or {}
        lock = _lock_for(user.id)
        if not lock.acquire(blocking=False):
            return jsonify({"error": "busy", "message": "A match run is already in progress."}), 409
        try:
            budget = min(max(float(body.get("sync_budget_s", 20)), 0), 45)
            res = pipeline.run_matches(user, sync_budget_s=budget, exclude=body.get("exclude") or [])
            return jsonify(res)
        finally:
            lock.release()

    @bp.get("/matches")
    @require_user
    def get_matches(user):
        # Always current: deterministic re-evaluation with cached analysis (no waiting on the LLM)
        res = pipeline.run_matches(user, sync_budget_s=0, allow_llm=False,
                                   exclude=[e for e in (request.args.get("exclude") or "").split(",") if e])
        return jsonify(res)

    @bp.get("/matches/progress")
    @require_user
    def matches_progress(user):
        return jsonify(pipeline.progress(user))

    @bp.post("/answers")
    @require_user
    def answers(user):
        body = request.get_json(silent=True) or {}
        ctx = body.get("context") or {}
        source = "strict_audit" if ctx.get("mode") == "strict_audit" else "questionnaire"
        ans = body.get("answers") or []
        context = {"mode": source, "scheme_ids": ctx.get("scheme_ids") or [],
                   "questions": [{"attribute": a.get("attribute"), "question": a.get("question")}
                                 for a in ans if isinstance(a, dict)][:50]}
        result = pipeline.submit_answers(user, ans, source=source, context=context)
        out = {"ok": True, "result": result}
        rerun = body.get("rerun", "full")
        if ctx.get("scheme_id"):
            # answers given while looking at one scheme: return that scheme's updated verdict
            out["scheme"] = pipeline.scheme_detail(user, int(ctx["scheme_id"]), analyse=False)
            rerun = rerun if body.get("rerun") else False
        if rerun and source == "questionnaire":
            # "fast": deterministic re-evaluation only (used after every single answer so that
            # questions made unnecessary disappear immediately); "full": also runs analysis + inference
            fast = rerun == "fast"
            lock = _lock_for(user.id)
            if lock.acquire(timeout=30):
                try:
                    out["matches"] = pipeline.run_matches(user, sync_budget_s=0 if fast else 8, allow_llm=not fast,
                                                          exclude=body.get("exclude") or [])
                finally:
                    lock.release()
        return jsonify(out)

    # ------------------------------------------------------------------ schemes
    @bp.get("/schemes/<int:scheme_id>/eligibility")
    @require_user
    def scheme_eligibility(user, scheme_id):
        analyse = request.args.get("analyse") in ("1", "true", "yes")
        r = pipeline.scheme_detail(user, scheme_id, analyse=analyse)
        if r is None:
            return jsonify({"error": "not_found"}), 404
        return jsonify(r)

    @bp.get("/schemes/search")
    def scheme_search():
        return jsonify({"results": pipeline.search_schemes(request.args.get("q", ""), limit=8)})

    # ------------------------------------------------------------------ instant strict audit
    @bp.post("/strict-audit/start")
    @require_user
    def strict_audit_start(user):
        body = request.get_json(silent=True) or {}
        sid = body.get("scheme_id")
        if not sid:
            sid, hits = pipeline.pick_scheme(body.get("query") or "")
            if not hits:
                return jsonify({"error": "not_found", "message": "No scheme matched that name."}), 404
            if sid is None:
                return jsonify({"multiple": True, "schemes": hits})
        try:
            wait_s = min(max(float(body.get("wait_s", 45)), 0.0), 60.0)
        except (TypeError, ValueError):
            wait_s = 45.0
        r = pipeline.scheme_detail(user, int(sid), analyse=True, wait_s=wait_s)
        if r is None:
            return jsonify({"error": "not_found"}), 404
        return jsonify(r)

    @bp.post("/strict-audit/answer")
    @require_user
    def strict_audit_answer(user):
        body = request.get_json(silent=True) or {}
        sid = int(body.get("scheme_id") or 0)
        if not sid:
            return jsonify({"error": "scheme_id required"}), 400
        result = pipeline.submit_answers(user, body.get("answers") or [], source="strict_audit",
                                         context={"mode": "strict_audit", "scheme_ids": [sid]})
        r = pipeline.scheme_detail(user, sid, analyse=False)
        return jsonify({"ok": True, "result": result, "scheme": r})

    # ------------------------------------------------------------------ printable answer sheets
    @bp.post("/sheets")
    @require_user
    def create_sheet(user):
        from . import sheets
        body = request.get_json(silent=True) or {}
        try:
            return jsonify(sheets.create_sheet(user, scope=body.get("scope", "matches"), scheme_id=body.get("scheme_id")))
        except sheets.SheetError as e:
            return jsonify({"error": "sheet_error", "message": str(e)}), 400

    @bp.get("/sheets/<code>")
    @require_user
    def get_sheet(user, code):
        from . import sheets
        row = sheets.get_sheet(user, code)
        if row is None:
            return jsonify({"error": "not_found"}), 404
        return jsonify(sheets.sheet_payload(row, user))

    @bp.get("/sheets/<code>/page/<int:page>.png")
    @require_user
    def sheet_page(user, code, page):
        from flask import Response
        from . import sheets
        row = sheets.get_sheet(user, code)
        if row is None:
            return jsonify({"error": "not_found"}), 404
        try:
            png = sheets.page_image(row, user, page - 1)
        except sheets.SheetError:
            return jsonify({"error": "not_found"}), 404
        return Response(png, mimetype="image/png", headers={"Cache-Control": "private, max-age=3600"})

    @bp.get("/sheets")
    @require_user
    def list_sheets(user):
        rows = (M.QuestionnaireSheet.query.filter_by(user_id=user.id)
                .order_by(M.QuestionnaireSheet.created_at.desc()).limit(10).all())
        import json as _json
        return jsonify({"sheets": [{"code": r.code, "scope": r.scope, "created_at": r.created_at.isoformat() + "Z",
                                    "questions": len(_json.loads(r.items_json)),
                                    "scanned": bool(r.scans_json and r.scans_json != "[]")} for r in rows]})

    @bp.post("/sheets/scan")
    @require_user
    def scan_sheet(user):
        from . import sheets
        f = request.files.get("file")
        if f is None or not f.filename:
            return jsonify({"error": "validation_failed", "message": "Please choose a photo of the filled sheet."}), 400
        data = f.read()
        if len(data) > 15 * 1024 * 1024:
            return jsonify({"error": "validation_failed", "message": "The file is too large (max 15 MB)."}), 400
        try:
            res = sheets.scan(user, data, code=request.form.get("code") or None)
        except sheets.SheetError as e:
            return jsonify({"error": "sheet_error", "message": str(e)}), 400
        except llm.LLMUnavailable as e:
            return jsonify({"error": "scan_unavailable",
                            "message": "We couldn't read the sheet right now. Please try again in a few minutes.",
                            "detail": str(e)[:300]}), 503
        if res["saved"]:
            res["matches"] = pipeline.run_matches(user, sync_budget_s=0, allow_llm=False)
        return jsonify(res)

    # ------------------------------------------------------------------ admin
    @bp.post("/admin/requirements/extract")
    @require_admin
    def admin_extract():
        body = request.get_json(silent=True) or {}
        if not llm.available():
            return jsonify({"error": "llm_unavailable", "llm": llm.stats()}), 503
        ids = body.get("scheme_ids") or []
        if body.get("all"):
            q = M.Scheme.query.filter(M.Scheme.is_active.is_(True)).with_entities(M.Scheme.id)
            done = {r.scheme_id for r in M.SchemeRequirementSet.query.filter_by(status="ok").with_entities(
                M.SchemeRequirementSet.scheme_id)}
            ids = [r.id for r in q if body.get("force") or r.id not in done]
        ids = [int(i) for i in ids][: int(body.get("limit") or 5000)]
        n = extraction.QUEUE.submit(ids)
        return jsonify({"queued": n, "status": extraction.QUEUE.status()})

    @bp.get("/admin/requirements/status")
    @require_admin
    def admin_status():
        RS = M.SchemeRequirementSet
        ok = M.db.session.query(M.db.func.count(M.db.func.distinct(RS.scheme_id))).filter(RS.status == "ok").scalar()
        failed = M.db.session.query(M.db.func.count(RS.id)).filter(RS.status == "failed").scalar()
        return jsonify({"queue": extraction.QUEUE.status(), "schemes_with_requirement_sets": ok,
                        "failed_attempts": failed, "dynamic_attributes": len(REGISTRY.dynamic()),
                        "llm": llm.stats()})

    @bp.get("/health")
    def health():
        return jsonify({"ok": True, "llm": {"available": llm.available(), "enabled": llm.enabled()},
                        "queue": extraction.QUEUE.status()})

    return bp
