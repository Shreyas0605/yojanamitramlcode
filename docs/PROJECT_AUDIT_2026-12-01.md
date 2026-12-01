# YojanaMitra: audit of extraction coverage, attributes and AI in matching (2026-12-01)

This audit is investigation only: no code, configuration or live data was changed. Statistics come from a
read-only snapshot of the local database (`instance/yojanamitra.db`). The snapshot was loaded into the
matching engine's own index, `pipeline.INDEX.ensure()`, with every AI provider disabled. Code claims are cited
as file:line. Production runs on PostgreSQL on Render/Vercel, and its database was not accessible from this
machine. Wherever a figure concerns production, this report says so.

---

## A. Project health snapshot (local database, 4,235 active schemes)

| Measure | Schemes | % of active | Source |
|---|---|---|---|
| Scheme records | 4,249 (4,235 active, 14 inactive) | – | `scheme`, `is_active` |
| Summary conditions stored (legacy structured fields) | 4,232 | 99.9% | `conditions` (20,693 rows; all 40 field names map to registry attributes) |
| **Complete current rule set** (can decide *eligible*) | **564** | **13.3%** | `ym_scheme_requirements`: status `ok`, version `ym-req-v3`, `text_hash` equals the current text |
| Partial rule set (review required, never *eligible*) | 257 | 6.1% | same table, status `incomplete` |
| Failed only | 7 | 0.2% | same table, status `failed` |
| **No current rule set** | **3,407** | **80.4%** | these have only old-version (v2) sets, which the engine ignores |
| Rule set with attribute-linked requirements | 815 | 19.2% | 564 complete minus 6 with none, plus 257 partial |
| Complete set where **every** requirement is on a registered attribute | 215 | 5.1% | requirement attribute resolves to the code registry or `ym_attribute_definition` |
| **Matching-ready**: all three verdicts possible without real-time AI | **564** | **13.3%** | engine `basis = guidelines` |
| Evaluated by the engine at all | 4,235 | 100% | 4,218 have summary conditions, which can **reject** but never **confirm** |

The engine's own classification of the 4,235 schemes:

| Basis | Schemes | Meaning |
|---|---|---|
| guidelines | 564 | complete rules |
| incomplete | 257 | review required |
| pending | 3,414 | summary conditions only |

## B. Extraction coverage analysis

**Requirements in the 821 current rule sets: 8,105 in total.**

| Kind | Count | % |
|---|---|---|
| Custom `x_…` attribute (registered in `ym_attribute_definition`) | 3,877 | 47.8% |
| Verbatim condition question (`__condition__`) | 2,480 | 30.6% |
| Standard registry attribute (`ymcore/attributes.py`, 105 attributes) | 1,468 | 18.1% |
| Document / acquirable requirement | 280 | 3.5% |

* **Who the requirement is about** (`subject`): applicant 7,482; household 377; other person 135; child 56;
  parent 35; spouse 20.
* **Nature:** objective 7,025, procedural 668, subjective 412.
* **Flags:**
  * acquirable 914;
  * optional (`mandatory=false`) 185;
  * conditional (`applies_when`) 215;
  * `needs_review` 0.
* **Nested logic:** 343 schemes have logic trees three or more levels deep.

**Attribute registry**

* **Size:** 105 standard attributes (in code) and **7,125 custom definitions** (in the database), created
  from 2,160 distinct schemes.
* **Consolidation has never merged anything:** `merged_into` is NULL on all 7,125.
* **`usage_count` is 0 on every row:** the field is never maintained.
* **Linked to rules:** 3,418 custom attributes are referenced by current rule sets. That is about 1.1
  references per attribute, so there is **almost no cross-scheme reuse**.
* **3,707 (52%) are not referenced by any current rule set.** Most come from the earlier extraction version,
  whose sets the engine no longer reads.

**Requirements not turned into attributes**

* **Verbatim questions:** 2,480 requirements (30.6%). The engine evaluates them deterministically from the
  user's yes/no answer. They are keyed by a hash of the text, so they are reusable only when two schemes use
  identical wording.
* **The 3,414 schemes with no current rule set:** their conditions exist only as free text plus the 40
  summary fields.

## C. Find My Matches: execution path (desktop and mobile use the same current engine)

1. **Frontend:**
   * **Desktop:** the button at `static/dashboard.html:5003` calls `YM.matches.run()` (`static/js/ym-core.js:459-485`).
   * **Mobile:** `mobileFindMatches` (`static/mobile_home.js:415`).
   * **Request:** both send **`POST /api/v2/matches`**. They poll `GET /api/v2/matches/progress` every 8 s, then
     `GET /api/v2/matches`. Page load uses `GET /api/v2/matches`.
2. **Route:** `ymcore/api.py:152-164` `run_matches`.
   * A per-user lock returns 409 while a run is in progress.
   * `sync_budget_s` is 20 s by default (0–45).
   * The GET variant (`api.py:166-172`) runs with `allow_llm=False`.
3. **Index:** `pipeline.INDEX.ensure()` (`ymcore/pipeline.py:98-162`). For each active scheme it combines:
   * the summary conditions (`build_structured`);
   * the newest rule set whose `text_hash` matches;
   * `extraction.combine`.
4. **Profile:** `store.snapshot(user)` (`ymcore/store.py:431-539`).
   * It reads only `ym_user_attribute`, including questionnaire answers and verbatim-condition (`x_cond_*`)
     answers.
   * It adds facts **derived** from other answers (e.g. age from date of birth, BPL from ration card) and
     **inferred** facts cached in `ym_inference`.
   * Stale facts (TTL) and conflicting facts are marked unusable.
5. **Classify:** `classify_all` → `evaluate_entry` (`pipeline.py:262-399`). This is deterministic three-valued
   logic (`ymcore/logic.py`).
   * Results are MET / NOT_MET / UNKNOWN / NA.
   * Missing or unusable facts → UNKNOWN.
   * AND/OR trees use Kleene logic; `applies_when` makes a requirement NA when it does not apply.
6. **AI step (POST only, when a provider is available)** (`pipeline.py:469-504`):
   1. Queue rule extraction for up to 150 schemes per run (`YM_MAX_EXTRACT_PER_RUN`) and **wait up to 20 s**.
   2. **`inference.infer`** runs blocking: up to 2 batches, each an infer call plus a verify call, with a 90 s
      timeout.
   3. **`questionnaire.consolidate`** runs blocking: it merges similar custom attributes, and that changes the
      **shared** registry for all users.
   4. Reclassify.
7. **Finish:** `_finish` (`pipeline.py:511-559`).
   * `questionnaire.build` asks only for unknown facts, never answered or derivable ones.
   * Results are sorted and the run is saved to `ym_match_run`.
   * JSON is returned: summary, eligible / possible / ineligible lists, and the questionnaire.
   * **There are no match percentages.** Mobile reads `row.matchPercentage`, which the API never sends
     (`mobile_home.js:133`).

**Outcome rules** (`pipeline.py:262-351`)

| Situation | Verdict |
|---|---|
| Any mandatory requirement NOT_MET | **ineligible** |
| Complete rules, something unknown | **possible** (information needed) |
| Complete rules, all met | **eligible** |
| Incomplete or pending rules | **possible** at best (review required / analysis pending); **never eligible** |

**Common fields** (`ymcore/structured.py:30-45`, `logic.py:144-333`)

| Field | How it is evaluated |
|---|---|
| state | enum `in` (several states → OR) |
| district | free text: a mismatch gives *unknown*, **never rejects** |
| caste/category | `in` / `not_in`; OBC accepts OBC-II; NT/VJNT/DNC give *unknown* |
| income | numeric, against `annual_family_income`; a slab answer is compared as an interval |
| gender | enum |
| age | numeric; derived from date of birth when available |
| occupation | mapped to yes/no flags, OR-grouped |
| education | ordered enum |

**Hard, soft and acquirable**

| Kind | Effect |
|---|---|
| Hard (mandatory) | decides the verdict |
| Soft (optional) | marked NA |
| Acquirable | a label only: shown as "You can fix this" (`ym-core.js:1336`); it does not change the verdict |
| Subjective and verbatim | become yes/no condition questions, **only when the scheme's rule set is complete** |

**Legacy matching endpoints** (`/api/classify`, `/api/check-eligibility`, `/api/deep-eligibility-search`,
`/api/classifier/deep-analysis`, `readiness-reclassify`, …) still exist in `app.py`, but no live page calls
them.

## D. AI involvement matrix

| Operation | Where | Provider / model | Trigger | During Find My Matches? | Stored / reused |
|---|---|---|---|---|---|
| Rule extraction: extract → correct → verify → repair | `ymcore/extraction.py:1139-1264` | ymcore chain: NVIDIA → Gemini → Claude → NVIDIA-alt. **Production: `nemotron-3.5-bolt-e4b`** (`render.yaml:18-19`, read at `llm.py:205`); locally the default `nemotron-3.5-super` (120B) | queued by POST matches, scheme details, answers with full rerun, answer sheets, admin re-extract, `scripts/build_requirement_sets.py` | **Yes, indirectly:** queued; the request waits up to 20 s | `ym_scheme_requirements`; reused until the text changes |
| New custom attributes | from the extraction output (`extraction.py:712-739`) | same | same | same | `ym_attribute_definition` |
| Profile-fact inference + verification | `ymcore/inference.py:74, 125-204` | ymcore chain | POST matches; scheme details for a "possible" scheme | **Yes, blocking** | `ym_inference`; reused as "inferred" facts |
| Attribute consolidation | `ymcore/questionnaire.py:252-315` | ymcore chain | POST matches; answer sheets | **Yes, blocking** | `ym_attribute_pair`, `merged_into` (0 merges locally) |
| Readiness Analysis | `app.py:3109-3324` → `app/engine/ai_router.py:60` → `nvidia_client.py:243` | legacy NVIDIA, `YM_NVIDIA_MODEL` → bolt-e4b | "Readiness Analysis" button: `POST /api/schemes/<id>/readiness-ai` | No | **Not stored**; LLM score 0–100 |
| Readiness re-evaluate | `app.py:4594-4676` | none (no AI) | "Submit Answers & Re-evaluate" | No | `scheme_clarifications` (`RECORDED`); **matching never reads it** |
| Answer-sheet handwriting, document OCR | `ymcore/sheets.py:213-235, 459-469` | ymcore chain (vision) | uploads and scans | No | `ym_user_attribute`; used by later matching |
| Chatbot, contextual assistant, translation | `app.py:5871, 4682, 2877` | legacy NVIDIA (Gemini fallback for translation) | user actions | No | translation cached in `scheme_translation`; others not stored |
| Admin approval extraction | `app.py:6141` → `app/pipeline/extractor.py:245-330` | **Gemini directly** (`GEMINI_API_KEY`), `gemini-flash-latest` | approve / approve-all | No | replaces `conditions`. **On failure the scheme is deactivated** (`app/pipeline/processor.py:211-222`); all 14 inactive local schemes carry this flag |
| Weekly scraping | `scheme_scraper.py:301` (`_groq_extract`) | Groq `llama-3.1-70b` | Sundays 02:00, or admin trigger | No | `pending_scheme`. **Effectively off:** no `GROQ_API_KEY` in `.env` or `render.yaml` |
| Questionnaire generation, OMR bubbles, final classification | `questionnaire.build`, `omr.py`, `evaluate_entry` | **no AI** | – | – | – |

**Verdict: matching is not purely deterministic.**
* The final verdict is computed deterministically.
* But `POST /api/v2/matches` waits up to 20 s for AI rule extraction, and it runs AI fact inference and
  attribute merging while the request is open.
* `GET /api/v2/matches` and the progress refreshes use no AI.

## E. Complex condition handling: real examples from the database

| Condition | What is stored | Coverage across active schemes |
|---|---|---|
| Child or widow of a deceased employee | Scheme 3115 (RPF scholarship) → `x_ward_or_widow_of_ex_rpf_rpsf_personnel_died_in_harness_…` is_true (a custom yes/no; one OR branch, `mandatory:false`) | 11 schemes mention it: 3 complete, 2 review, **6 no rules** |
| Construction worker | Scheme 311 → `is_construction_worker` is_true (standard) | 388 mention it: 19 complete, 5 review, **364 no rules** |
| Family member is a serving/ex-serviceman or military widow (exclusion) | Scheme 309 → verbatim condition, `subject: household` | 62 mention ex-servicemen: 5 complete, 6 review, **51 no rules** |
| Course at a recognised institution | Scheme 316 → `x_studying_in_recognised_he_institution_cg_commerce_arts_science` | found in 73 current sets |
| Disability certificate | Scheme 264 → `has_disability_certificate` is_true, `acquirable: true` | 19 mention it: 4 complete, **15 no rules** |
| First-generation graduate | – | 3 mention it, **none has a rule set** |
| Parent is a government employee | Scheme 140 → verbatim condition ("Group C/D parents only") | 9 mention it: 0 complete, 1 review, **8 no rules** |
| Another family member | Scheme 178 → `x_grandparent_is_goa_resident`, `subject: other` | 14 such sets |
| Nested logic | Scheme 824 (Farm Machinery Bank) → `all[ all[ any[ any[R1, V1], R2 ], R3…R14 ], U1 ], DOC` | 343 schemes with depth 3+ |

**Answers to the eight questions**

1. **Are such conditions extracted into rules?** Yes, **but only for the 821 schemes that have a current rule
   set**.
2. **Are they structured logical expressions?** Yes: AND/OR trees plus conditional rules.
3. **Can the engine evaluate AND/OR and nested groups?** Yes, deterministically.
4. **Are family members in the profile?** Only partly:
   * The registry has `father_occupation`, `mother_occupation`, `govt_employee_in_family`,
     `family_member_income_tax_payer` and `num_children`.
   * Other people's conditions become custom yes/no questions or verbatim questions.
   * The `subject` field is evaluated specially only for "child" (no children means not met).
5. **Can the questionnaire ask follow-up questions?** Yes. It asks for missing facts, and for verbatim
   conditions in complete sets.
6. **What happens when information is unavailable?** The scheme becomes *possible* (unknown), never *eligible*.
7. **Can it tell eligible, possibly eligible and ineligible apart?** Yes, plus "review required".
8. **Deterministic or AI?** Evaluation is deterministic. AI is used only to create the rules (and inferred
   facts), not to judge.

## F. Architecture gaps, ranked by impact on matching accuracy

1. **80.6% of active schemes (3,414) have no current rule set.** They can never be shown as *eligible*;
   they're evaluated on 40 summary fields only. Every POST Find My Matches tries to extract up to 150 of them,
   with AI, while the user waits. This is the main bottleneck.
2. **Production extracts with `nemotron-3.5-bolt-e4b`** (`render.yaml:18-19`). All accuracy figures (100% /
   90.9% recall) were measured with `nemotron-3.5-super` (120B). Production's extraction quality is
   **unvalidated**.
3. **The production database gets no rule sets at deploy.** `data/scheme_catalog.json.gz` holds 4,411 schemes
   and summary conditions only, so every fresh deployment starts at 0% rule coverage.
4. **Find My Matches blocks on AI.** It waits up to 20 s, then runs inference and consolidation, with
   Gunicorn's timeout at 120 s. Consolidation also rewrites the **shared** attribute registry inside a
   user's request.
5. **Admin approval depends on Gemini and deactivates schemes on failure.** The local Gemini key is dead;
   whether production's works is unverified. All 14 inactive local schemes were switched off this way.
6. **Custom attributes are not consolidated.** 7,125 definitions, 0 merges, about 1.1 uses each, and 52%
   unused. 30.6% of requirements are verbatim questions that can't be reused across schemes, so users get
   more questions than needed.
7. **Readiness Analysis is disconnected:**
   * It reads the legacy profile columns, not the current answers, documents or verbatim answers.
   * It stores nothing.
   * Its re-evaluate answers (`scheme_clarifications`) are never used by matching.
8. **District is free text:** a mismatch never rejects.
9. **Family members are not modelled** beyond a few registry fields. Conditions about parents or spouses
   become one-off custom questions.
10. **Smaller issues:**
    * Mobile shows a "% match" field the API never provides.
    * Scraper AI is off (no Groq key), and one scraper crashes on the `progress_callback` argument
      (`scheme_scraper.py:877`).
    * Several legacy AI routes and fallbacks are dead code. Some Gemini fallbacks would raise `NameError`.

**Verified safe behaviours:**
* Unknown information is **not** treated as eligible.
* Incomplete or pending rule sets never produce *eligible*.
* The engine reports exactly which facts it needs.

## G. Overall assessment

1. **Usable deterministic rules:** 564 of 4,235 active schemes (**13.3%**) are complete. Another 257 (6.1%)
   are partial and need review.
2. **Attribute coverage:**
   * 815 schemes (**19.2%**) have attribute-linked rules.
   * Only 215 (**5.1%**) have complete rules entirely on registered attributes.
   * Summary fields exist for 99.6%, but can only reject.
3. **Evaluated without real-time AI:** all 4,235 can be evaluated by the GET path, which uses no AI. Only
   **564** can reach a full eligible / possible / ineligible decision. The other 3,671 can only be rejected
   or left "possible".
4. **Does Find My Matches invoke AI?** **Yes, the POST does.** It queues rule extraction and waits up to
   20 s, and it runs fact inference and attribute merging. The verdict itself is computed deterministically.
5. **Special and nested conditions:** they are stored as custom yes/no attributes or verbatim questions inside
   AND/OR trees with conditional requirements, and evaluated deterministically. This applies only to the
   ~19% of schemes that have current rules.
6. **The biggest bottleneck is rule coverage:** most schemes have never been through the current extraction.
   Making it worse:
   * the free NVIDIA tier's speed limits bulk processing;
   * production uses an unvalidated small model;
   * production receives no pre-built rule sets.

**Work in progress (not part of the audit's figures):** a historical backfill is running on a separate
working copy (`backfill/work.db`). It uses the validated 120B model and leaves the live database untouched.
Its results will reach production through the export/import step you approved.
