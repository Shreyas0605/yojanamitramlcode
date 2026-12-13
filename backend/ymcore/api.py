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
        if session.get("user_type") != "admin" or not (session.get("admin_id") or session.get("user_id")):
            return jsonify({"error": "admin_only"}), 403
        try:
            return fn(*args, **kwargs)
        except store.ProfileValidationError as e:
            M.db.session.rollback()
            return jsonify({"error": "validation_failed", "errors": e.errors}), 400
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
        body = request.get_json(silent=True)
        if body is None:
            # malformed/absent JSON must not look like a successful no-op save
            return jsonify({"error": "validation_failed", "errors": {"body": "Expected a JSON object"}}), 400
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

    # ------------------------------------------------------------------ admin user questionnaires
    def _admin_target(user_id):
        target = M.User.query.get(user_id)
        if target is None:
            return None
        return target

    @bp.get("/admin/users/<int:user_id>/questionnaire")
    @require_admin
    def admin_user_questionnaire(user_id):
        user = _admin_target(user_id)
        if user is None:
            return jsonify({"error": "user_not_found"}), 404
        matches = pipeline.run_matches(user, sync_budget_s=0, allow_llm=False, question_limit=None)
        from . import sheets as _sheets
        return jsonify({"user": {"id": user.id, "member_id": _sheets.member_id(user),
                                  "name": user.name, "email": user.email},
                        "questions": matches.get("questionnaire", {}).get("questions", []),
                        "summary": matches.get("summary", {})})

    @bp.post("/admin/users/<int:user_id>/answers")
    @require_admin
    def admin_feed_user_answers(user_id):
        user = _admin_target(user_id)
        if user is None:
            return jsonify({"error": "user_not_found"}), 404
        body = request.get_json(silent=True) or {}
        answers = body.get("answers") or []
        if not isinstance(answers, list) or not answers:
            return jsonify({"error": "validation_failed", "message": "Provide at least one answer."}), 400
        current = pipeline.run_matches(user, sync_budget_s=0, allow_llm=False, question_limit=None)
        allowed = {q["attribute"] for q in (current.get("questionnaire", {}).get("questions") or [])}
        if not allowed:
            return jsonify({"error": "no_open_questions", "message": "This user's current profile has no unanswered match questions."}), 409
        if any(not isinstance(a, dict) or a.get("attribute") not in allowed for a in answers):
            return jsonify({"error": "invalid_answer", "message": "One or more answers are not part of this user's current questionnaire."}), 400
        seen = [a["attribute"] for a in answers]
        if len(seen) != len(set(seen)):
            return jsonify({"error": "invalid_answer", "message": "Each question can be answered only once per submission."}), 400
        saved = pipeline.submit_answers(user, answers, source="questionnaire",
                                        context={"via": "admin_portal", "admin_id": session.get("admin_id") or session.get("user_id")})
        matches = pipeline.run_matches(user, sync_budget_s=0, allow_llm=False, question_limit=None)
        return jsonify({"ok": True, "saved": saved, "summary": matches.get("summary", {}),
                        "questions": matches.get("questionnaire", {}).get("questions", [])})

    @bp.post("/admin/users/<int:user_id>/sheets")
    @require_admin
    def admin_create_user_sheet(user_id):
        user = _admin_target(user_id)
        if user is None:
            return jsonify({"error": "user_not_found"}), 404
        from . import sheets as _sheets
        body = request.get_json(silent=True) or {}
        try:
            return jsonify(_sheets.create_sheet(user, scope=body.get("scope", "matches"),
                                                scheme_id=body.get("scheme_id")))
        except _sheets.SheetError as e:
            return jsonify({"error": "sheet_error", "message": str(e)}), 400

    @bp.get("/admin/users/<int:user_id>/sheets/<code>/page/<int:page>.png")
    @require_admin
    def admin_user_sheet_page(user_id, code, page):
        from flask import Response
        from . import sheets as _sheets
        user = _admin_target(user_id)
        row = _sheets.get_sheet(user, code) if user else None
        if row is None:
            return jsonify({"error": "not_found"}), 404
        try:
            png = _sheets.page_image(row, user, page - 1)
        except _sheets.SheetError:
            return jsonify({"error": "not_found"}), 404
        return Response(png, mimetype="image/png", headers={"Cache-Control": "private, max-age=3600"})

    @bp.post("/admin/users/<int:user_id>/sheets/scan")
    @require_admin
    def admin_scan_user_sheets(user_id):
        from . import omr, sheets as _sheets
        user = _admin_target(user_id)
        if user is None:
            return jsonify({"error": "user_not_found"}), 404
        files = request.files.getlist("files") or ([request.files["file"]] if request.files.get("file") else [])
        if not files:
            return jsonify({"error": "validation_failed", "message": "Choose one or more answer-sheet images."}), 400
        if len(files) > 20:
            return jsonify({"error": "validation_failed", "message": "Upload at most 20 pages at a time."}), 400
        results, saved_any = [], False
        for f in files:
            data = f.stream.read(15 * 1024 * 1024 + 1)
            if len(data) > 15 * 1024 * 1024:
                results.append({"filename": f.filename, "error": "File exceeds the 15 MB limit."})
                continue
            try:
                result = _sheets.scan(user, data, code=request.form.get("code") or None)
                result["filename"] = f.filename
                saved_any = saved_any or bool(result.get("saved"))
                results.append(result)
            except _sheets.SheetError as e:
                results.append({"filename": f.filename, "error": str(e)})
            except omr.AlignmentError as e:
                results.append({"filename": f.filename, "error": str(e)})
            except llm.LLMUnavailable as e:
                results.append({"filename": f.filename, "error": "Handwriting transcription is unavailable right now.",
                                "detail": str(e)[:200]})
        matches = pipeline.run_matches(user, sync_budget_s=0, allow_llm=False, question_limit=None) if saved_any else None
        return jsonify({"user_id": user.id, "member_id": _sheets.member_id(user), "results": results,
                        "summary": matches.get("summary") if matches else None,
                        "questions": matches.get("questionnaire", {}).get("questions", []) if matches else None})

    @bp.post("/admin/questionnaire-sheets/bulk-scan")
    @require_admin
    def admin_bulk_scan_sheets():
        from . import omr, sheets as _sheets
        files = request.files.getlist("files")
        if not files:
            return jsonify({"error": "validation_failed", "message": "Choose one or more answer-sheet images."}), 400
        if len(files) > 50:
            return jsonify({"error": "validation_failed", "message": "Upload at most 50 pages per batch."}), 400
        results, changed_user_ids, total_bytes = [], set(), 0
        for f in files:
            data = f.stream.read(15 * 1024 * 1024 + 1)
            total_bytes += len(data)
            if len(data) > 15 * 1024 * 1024 or total_bytes > 100 * 1024 * 1024:
                results.append({"filename": f.filename, "error": "The file or batch exceeds its size limit."})
                continue
            try:
                _, _, code, _ = omr.align(data)
                row = M.QuestionnaireSheet.query.get(code)
                if row is None:
                    raise _sheets.SheetError(f"Unrecognized questionnaire sheet code {code}.")
                user = _admin_target(row.user_id)
                if user is None:
                    raise _sheets.SheetError("The sheet's user account no longer exists.")
                result = _sheets.scan(user, data, code=code)
                result.update({"filename": f.filename, "user_id": user.id, "member_id": _sheets.member_id(user),
                               "user_name": user.name})
                if result.get("saved"):
                    changed_user_ids.add(user.id)
                results.append(result)
            except _sheets.SheetError as e:
                results.append({"filename": f.filename, "error": str(e)})
            except omr.AlignmentError as e:
                results.append({"filename": f.filename, "error": str(e)})
            except llm.LLMUnavailable as e:
                results.append({"filename": f.filename, "error": "Handwriting transcription is unavailable right now.",
                                "detail": str(e)[:200]})
        summaries = {}
        for uid in sorted(changed_user_ids):
            user = _admin_target(uid)
            if user:
                match = pipeline.run_matches(user, sync_budget_s=0, allow_llm=False, question_limit=None)
                summaries[str(uid)] = match.get("summary", {})
        return jsonify({"results": results, "affected_users": len(changed_user_ids), "summaries": summaries})

    @bp.get("/admin/users/<int:user_id>/eligible-schemes")
    @require_admin
    def admin_user_eligible_schemes(user_id):
        user = _admin_target(user_id)
        if user is None:
            return jsonify({"error": "user_not_found"}), 404
        matches = pipeline.run_matches(user, sync_budget_s=0, allow_llm=False, question_limit=None)
        schemes = []
        for item in matches.get("eligible", []):
            detail = pipeline.scheme_detail(user, int(item["id"]), analyse=False, question_limit=None) or {}
            docs = detail.get("documents") or []
            requirements = [{"name": str(d.get("name") or "").strip(), "mandatory": bool(d.get("mandatory", True)),
                             "status": d.get("status", "unknown")} for d in docs if d.get("name")]
            if not requirements:
                raw = detail.get("documents_required") or ""
                requirements = [{"name": part.strip(" •-\t") , "mandatory": True, "status": "unknown"}
                                for part in str(raw).replace("\r", "").split("\n") if part.strip(" •-\t")]
            schemes.append({"id": item["id"], "name": item["name"], "category": item.get("category"),
                            "description": item.get("description") or detail.get("summary") or "",
                            "documents": requirements, "application_link": detail.get("application_link")})
        from . import sheets as _sheets
        return jsonify({"user": {"id": user.id, "member_id": _sheets.member_id(user),
                                  "name": user.name, "email": user.email},
                        "summary": matches.get("summary", {}), "eligible_schemes": schemes})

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
