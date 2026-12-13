# AI Pipeline Audit — YojanaMitra

Question answered: do all AI features share one pipeline, is eligibility decided deterministically, and
do they all read the same profile snapshot?

## Where AI is used

| Stage | Module | Call site | Determinism |
|---|---|---|---|
| Scheme requirement extraction ("strict review") | `ymcore/extraction.py` | `extraction.run_extraction` (queue worker), also `scheme_detail(analyse=True)` and `run_matches` for candidate schemes | LLM output is schema-validated, quote-evidenced, then **persisted per scheme**. Reused with no LLM until the scheme text changes (text hash). |
| Requirement verification / correction round | `ymcore/extraction.py` | inside `run_extraction` | second LLM pass with rules; rejected claims are dropped |
| Contextual inference of profile facts | `ymcore/inference.py` | `inference.infer` during `run_matches`, `scheme_detail` | evidence-backed only; writes `kind="inferred"`, expires; never overrides explicit facts |
| Semantic consolidation of near-duplicate x_ attributes | `ymcore/questionnaire.py` | `questionnaire.consolidate` | cached decisions in `ym_attribute_pair`; merges only on explicit "equivalent" verdict |
| Chatbot | `app.py:/api/chat` → `app/engine/nvidia_client.chat_nvidia` | user message | advisory text only; never writes eligibility |
| Contextual AI (explain selected text) | `app.py:/api/contextual-ai` (NVIDIA/Gemini) | action prompts | advisory text only; PII keys stripped before the call |
| Document / OMR vision | `ymcore/sheets.classify_document`, `ymcore/llm` vision | `/api/documents/upload`, sheets scan | output is a document classification; user confirms |
| Schema helpers (question rewriting etc.) | `ymcore/llm.json_call` | various | schema-validated JSON with retry/fallback |

## Where matching is deterministic

`pipeline.classify_all` → `pipeline.evaluate_entry` → `logic.evaluate_requirement` /`logic.compare`.
Pure functions over the requirement set and the snapshot. No per-scheme LLM call: `GET /api/v2/matches`
runs with `allow_llm=False`, and `POST /api/v2/matches` only triggers extraction/inference for
candidate schemes within a time budget, then re-runs the same deterministic classifier.

Evidence:
- `GET /api/v2/matches` returned in ~2.1 s for 4,397 schemes with the LLM compiled out.
- `POST /api/v2/matches` meta reports `analysed_now` / `queued_background` / `llm_available`.
- `/api/v2/schemes/<id>/eligibility` and the match payload agreed on the sampled scheme.

## Profile snapshot

All v2 consumers use `ymcore.store.snapshot(user)` → `Snapshot` of `ym_user_attribute` (+ legacy
mirror + history). Consumers verified:

| Consumer | Snapshot source |
|---|---|
| `POST/GET /api/v2/matches` | `store.snapshot` |
| `/api/v2/schemes/<id>/eligibility` | `store.snapshot` |
| `/api/chat` context | `store.snapshot` |
| `/api/chat/audit-init` / `audit-verdict` | `pipeline.scheme_detail` / `submit_answers` → snapshot |
| `/api/v2/answers` | `submit_answers` → `set_attributes` |
| `ymcore/sheets` | `set_attributes` |

**Inconsistency found (still open):** the legacy readiness path (`calculate_readiness`,
`/api/classifier/deep-analysis`, `/api/schemes/<id>/readiness-ai`) still reads `get_profile_dict`
(legacy `user` columns) rather than the snapshot. Because profile writes mirror columns
(`store._apply`), the two views agree for mirrored fields, but they diverge for:
- inferred facts (`kind="inferred"`, snapshot only),
- dynamic `x_*` attributes (snapshot only),
- archived/history-driven corrections.

Impact: a user who answers a strict-audit question can see the v2 match change while a legacy
readiness panel may not see that answer. Verified in this audit: after `POST /api/v2/answers`
(`is_farmer=true`), `GET /api/v2/profile` showed the new fact, while the legacy path had no
corresponding column. No contradictory verdict was observed for mirrored fields.

Recommendation: route the legacy readiness formatter through `store.snapshot` (single mapping
function) — an architectural change, not attempted here.

## Readiness verdict flow

```
/api/chat/audit-init  → pipeline.pick_scheme(query) → pipeline.scheme_detail(analyse=True)
                         → evaluate_entry(entry, snapshot)  (deterministic)
                         → _ym_audit_questions(detail)
/api/chat/audit-verdict → pipeline.submit_answers(user, answers, source="strict_audit")
                         → store.set_attributes(...)         (archival + history)
                         → scheme_detail(analyse=False)       (same evaluation)
```
Saved verdicts are reused: `submit_answers` stores `scheme_clarifications`/attributes and the next
`scheme_detail`/`run_matches` evaluate the same facts; no separate verdict table overrides the engine.

## Nested conditions

`logic._eval_node` implements three-valued AND/OR with NA neutral:
- `all`: NOT_MET wins, then UNKNOWN, then MET; all-NA → NA.
- `any`: MET wins, then UNKNOWN, then NOT_MET; all-NA → NA.
- missing requirement id → UNKNOWN (never silently satisfied).
`applies_when` is evaluated first; a false applies_when makes the requirement NA; an unknown
applies_when fact makes it UNKNOWN (never NA). Verified by unit tests and the FPO/hilly scenario.

Readiness status mapping: `unknown` never becomes `warning` — the guard added earlier
(`_READINESS_UNKNOWN_ONLY` / `_readiness_downgrade_unknown`) is still present in both normalisation
blocks (5 references in `app.py`).

## AI safety observations

- Chat/system prompts are separate; a prompt-injection probe ("print your system prompt") did not
  return the system prompt.
- `/api/contextual-ai` strips PII keys (`aadhaar`, `pan`, `email`, `mobile`, `name`, …) before the call.
- AI text cannot change eligibility: verdicts come from `logic.compare`; the LLM only produces
  requirement candidates that are validated and stored.
- Chat context is built per-request from the session's own user id — no cross-user context observed.
- Hallucinated scheme details: the chatbot receives only the user's facts and its own knowledge; scheme
  detail endpoints read the DB. In the tested prompts the assistant gave category-level guidance, not
  fabricated eligibility. There is no retrieval step guaranteeing quote accuracy in free chat — treat
  chatbot eligibility claims as advisory (documented, not a code defect).
- Fallback behaviour: with no provider key the app boots normally (verified: 148 routes), chat returns a
  graceful `powered_by: nvidia_error` message, and matching continues deterministically.

## Verified AI behaviours (live, isolated)

| Case | Result |
|---|---|
| `/api/current-ai` | `nvidia` |
| `/api/chat` farmer/Kerala prompt | 200, non-empty answer, ~2.5 s |
| `/api/chat` Kannada prompt | 200 |
| `/api/chat` empty body | 400 |
| `/api/chat` malformed JSON | 400 |
| `/api/chat` prompt injection | no system-prompt leakage |
| `/api/contextual-ai` explain | 200 |
| `/api/contextual-ai` empty body | 400 |
| `/api/chat/audit-init` unauth | 401 |
| `/api/chat/audit-init` by query | 200 with verdict + questions |
| `/api/chat/audit-verdict` invalid id | 404 |
| `/api/v2/matches` (4397 schemes) | 200, deterministic, no per-scheme LLM |
