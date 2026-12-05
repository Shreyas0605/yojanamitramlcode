# Codex runbook: maintain the MyScheme questionnaire dataset

## 1. Scope and access

Use the managed **MyScheme Eligibility Questionnaires Notte Function**. Do not reconstruct or download its implementation. Your job is to call it, persist results, discover new catalogue entries, validate them, and merge them without losing the supplied baseline.

- Notte Function ID: `8b227803-3d83-48c4-a906-2e0e2a17f7d4`
- Console: https://anything.notte.cc/personal/functions/8b227803-3d83-48c4-a906-2e0e2a17f7d4
- Website: https://www.myscheme.gov.in/
- Visibility: private; the invoking account/workspace needs access.
- Prerequisite: the Notte CLI is installed and authenticated for that workspace. Use the supported workspace authentication flow; do not print credentials or embed them in scripts, datasets, prompts, or logs. A permission error is not a reason to create a replacement or bypass access.
- Runs read public data. They do not submit questionnaire answers for final decisions, applications, or fabricated personal profiles. Stop if the site refuses access, presents a challenge, or rate-limits repeated calls. Do not solve or bypass access restrictions for this workflow.

The archive is a snapshot, not a background updater. The Notte Function must be called again to discover or extract future additions. It does not write back to the delivered SQLite database.

## 2. Preserve and initialize

1. Keep `MyScheme_questionnaire_extraction.zip` unchanged as the original baseline. Keep this recovery ZIP separately. Verify `baseline_preservation.json` if auditing the original files.
2. Work in a new dated directory or a copy of the merged database, never the original database.
3. Load `merged_schemes.json`, `merged_questionnaires.json`, and `scheme_question_counts_and_confirmation.json`.
4. Build `known_slugs` from **all 5,209 scheme rows**, including rows with zero extracted questions. Do not define “known” as just successful questionnaires, or every future scan will incorrectly treat missing questionnaires as newly added schemes.
5. Build a canonical ID index from non-null `scheme_id`. Use canonical scheme ID when available; otherwise use slug. `search_id` is a separate catalogue identifier and must not be assumed to be the canonical scheme ID.
6. Initialize a local durable job ledger. Useful fields are: job ID, operation, slug, canonical ID, queued/running/complete/partial/not-located/failed, attempt count, first/last attempt, next retry time, run ID, tested function version, selected language, schema fingerprint, output location, and last error. Save the queue before starting requests.
7. Keep `unresolved_slugs` in a separate scheduled retry queue. They are not “new additions.” Use `newly_complete_slugs` to avoid needlessly repeating completed recoveries.

## 3. Discover newly added schemes: catalogue only

The catalogue is live, offset-based and not ordered by creation date. There is no supported `added_since` argument. You need to enumerate lightweight catalogue records, **not re-extract all existing questionnaires**.

First page:

```sh
notte functions run \
  --function-id 8b227803-3d83-48c4-a906-2e0e2a17f7d4 \
  --vars '{"mode":"catalog","slugs":[],"start":0,"limit":100,"language":"en","throttle_seconds":0.5}' \
  --no-stream -o json > catalog_page_0000.run.json
```

For each successful page:

1. Save the full run envelope before parsing it.
2. Normalize the response using section 6.
3. Deduplicate `schemes` by slug and persist the page transactionally.
4. Read `checkpoint.next_start` and use that as the next `start`; do not advance by the number of deduplicated rows yourself.
5. Continue until `checkpoint.catalog_exhausted` is true. An unusually empty page or a non-advancing cursor before exhaustion is a condition to investigate, not proof of completeness.
6. Record every `coverage.catalog_total_observations` value. Totals can change mid-scan and need not equal the number of distinct records you observed.
7. Run a second lightweight catalogue pass and union the results if the catalogue changed during pagination, or if counts disagree. Deduplicate, do not double count. Two passes are still not a transactionally consistent snapshot, so keep any discrepancy explicit.
8. Set `new_slugs = discovered_slugs - known_slugs`. Queue questionnaire extraction for these only.

Do not infer that a missing entry was deleted from a single scan. If a new slug later resolves to an already known canonical scheme ID, record a slug/URL alias and reconcile identity; do not blindly duplicate the scheme or infer aliases from similar names.

## 4. Extract only the new schemes

Use `recover` mode for new schemes. It can retrieve a published questionnaire even if the scheme detail record fails, and can try the alternate verified English/Hindi source language. It also handles contextual requiredness, optional skip transitions, and equivalent-future-state merging.

Example for one known representative slug; replace the list with actual newly discovered slugs:

```sh
notte functions run \
  --function-id 8b227803-3d83-48c4-a906-2e0e2a17f7d4 \
  --vars '{"mode":"recover","slugs":["rtif"],"language":"en","max_states":20000,"throttle_seconds":0.5}' \
  --no-stream -o json > new_scheme.run.json
```

- Use JSON `--vars`, especially for list arguments. Do not pass a list as a comma-separated scalar.
- Recommended operational batch: 1–5 explicit slugs; maximum 100. Large batches increase response size and make whole-batch retries wasteful.
- Make calls serially initially. If you add concurrency, throttle the aggregate workload, not just individual workers. Do not respond to 429 with more workers.
- An explicit-slug technical failure raises an error for the named item. If a multi-slug run fails, split the batch into individual jobs and preserve any earlier successfully stored jobs. Do not replace existing data with zero questions because a call failed.
- A classified not-found questionnaire is a normal structured result, distinct from an execution error.
- The first complete preferred-language questionnaire can end language fallback early. `checked_languages` is the actual list checked, not an assurance both were always fetched. This is not an all-languages translation collector.

For a bounded catalogue-based extraction batch, set `slugs: []`, `mode: recover`, and specify `start` and `limit`. That mode may return per-item `failed_items`. For ongoing maintenance, explicit new-slug jobs are easier to audit and avoid accidentally reprocessing existing schemes.

## 5. Supported arguments

| Argument | Default | Operational guidance |
|---|---|---|
| `mode` | `extract` | Prefer `recover` for new/incomplete questionnaires. `catalog` lists identifiers without fetching questionnaire details. |
| `slugs` | `["rtif"]` | Explicit list, maximum 100. `[]` enables catalogue pagination. In `catalog` mode catalogue records are used regardless of this list. |
| `start` | `0` | Non-negative catalogue offset. Explicit-slug calls do not advance it. |
| `limit` | `20` | Catalogue-mode maximum 6,000; 100 per page recommended. For catalogue-based `extract`/`recover`, maximum 100; 5–20 recommended. Not a limit on explicit `slugs`. |
| `language` | `en` | Supported preferred languages: `en`, `hi`. Recovery can select the alternate original language. Preserve the selected language and original wording. |
| `max_states` | `2000` | 1–20,000. Prefer 20,000 for recovery. This limits unique exploration states, not questions or terminal combinations. |
| `throttle_seconds` | `0.2` | 0.1–5 seconds between reads; 0.5–1 is a conservative starting point. |
| `completed_slugs` | `[]` | Optional skip list for this operation only. Do not pass all baseline completed slugs while intentionally retrying those same schemes. External ledgers are simpler for new-slug jobs. |

No arguments runs RTIF as a small demonstration. There is no URL, date-range, raw answer submission, final eligibility evaluation, browser-verification, or durable-storage argument.

## 6. Normalize run envelopes and handle large results

CLI output is a **run envelope**, not necessarily the extraction response directly.

1. Save the envelope, run ID, run status and `function_version`.
2. Check the reported error and terminal status. Do not assume a stored envelope contains a successful response just because it is valid JSON.
3. Read `result`. Some CLI/SDK versions return a JSON object; others return a JSON-encoded string. Parse a string once, or use an object as-is. The normalized extraction response has `schemes`, `coverage`, `checkpoint`, `failed_items`, and `limitations`.
4. If result data is stored by reference, download the result payload through the supported service interface. The public SDK operation is `functions.download_run_payload(function_id, run_id, "result")`. Do not mistake a reference, empty envelope, or missing inline result for an empty questionnaire. Use the console if your SDK version differs, or consult its public documentation.
5. Keep the downloaded normalized result alongside the envelope, with a content hash.

Long-running job pattern:

```sh
notte functions run \
  --function-id 8b227803-3d83-48c4-a906-2e0e2a17f7d4 \
  --vars '{"mode":"recover","slugs":["rtif"],"max_states":20000}' \
  --no-wait -o json > started.run.json
```

Read the returned run identifier, then substitute it below:

```sh
notte functions run-metadata \
  --function-id 8b227803-3d83-48c4-a906-2e0e2a17f7d4 \
  --run-id REPLACE_WITH_RETURNED_RUN_ID \
  --wait --wait-timeout 10m --no-stream -o json > completed.run.json
```

Interrupting the CLI does not necessarily stop the deployed run. After a local interruption, resume polling the saved run ID rather than blindly launching the same job again. `--timeout` limits an API request, while `--wait-timeout` controls how long the CLI waits. Use `notte functions run-stop --help` if you explicitly need to cancel a run you own.

## 7. Validate before merging

For each returned scheme:

- Verify returned slug equals the requested slug. Preserve a recovered `scheme_id` and selected language.
- Deduplicate questions using canonical scheme identity plus original `question_id`; if canonical identity is unavailable, use slug plus question ID.
- Verify options do not repeat the same typed original value. Preserve labels and values separately. Do not treat boolean `false`, integer `0`, and string `"false"` as the same answer.
- Validate parent/trigger/revealed question references and conditional rules. Record cycles, conflicting definitions and unreachable original values without repairing them silently.
- Respect source order: questions may be concurrent, not a simple linked list. For recovered records, `exploration.state_graph` records visible order, next unanswered question, contextual required IDs, and transitions.
- Preserve `alternative_definitions`, tooltips, reference links, language variants, and unresolved issues when present.
- Use `questionnaire_audit` as a convenient typed count/check summary. In catalogue-only mode its question count is **null**, not zero. Runtime `browser_checked` is false because this Notte Function does not replay a browser. The delivered inventory separately incorporates the recorded browser evidence from this project.
- A complete supported questionnaire requires `questionnaire.status == "complete_finite_questionnaire"` AND `exploration.finite_state_exploration_complete == true`. Do not promote a result merely because `reachable_paths_complete` is true: unreachable published definitions can still make the overall questionnaire partial.
- `terminal_path_samples` are capped at 20. This is a sample limit, not the terminal-path count. `terminal_state_count` can be much larger. Read `terminal_count_exact`, `terminal_samples_truncated`, `state_graph_truncated`, `unverified_question_ids`, and `unresolved` together.
- State graphs are capped at 1,000 serialized nodes. A graph export can be truncated even if the internal supported exploration completed. Do not claim the delivered graph contains every node in that case.
- The extracted question total includes published but unreachable definitions. Store reachable-question count separately. Do not invent hidden contents to fill missing branches.

For representative new structures, use normal public browser interactions without submitting applications or final eligibility evaluations. Record what was actually displayed and which branches you tested. Never set `browser_checked` true from an HTTP definition read or simulation alone.

Regression: RTIF should retain five questions and six supported terminal paths. The historical final-submit server error is not a verified eligibility result; no such result is expected from this Notte Function.

## 8. Merge safely and update confirmation/count inventory

1. Persist each normalized response and ledger outcome before advancing the job cursor. Use a temporary output plus atomic rename or a database transaction.
2. Keep existing successful records. Stage replacements and apply them only after validation. An upstream error, missing language variant, or zero-question result must never erase a previously recovered questionnaire automatically.
3. For a genuine new scheme, insert its metadata even if no questionnaire is located. Keep a zero extracted question count with an explicit uncertainty reason; do not assert “the scheme has no questions.”
4. For existing records, preserve history by run ID, timestamp, selected language, schema fingerprint and source status. Changes to published definitions should produce a versioned record, not an unlogged overwrite.
5. Count primary questions once per scheme/question ID. Do not inflate totals by adding translated versions or duplicate contextual titles. Count primary answer-option branches once per typed original option; optional skips are separate state transitions, not fabricated answer options.
6. Update an inventory with scheme ID/slug/name/URL, question count, reachable question count, branch count, status, selected language, timestamps, checks performed, and exact confirmation scope. A definition-only check is not browser confirmation. Final eligibility remains unverified.
7. Check JSON parsing, SQLite `PRAGMA integrity_check`, foreign references, duplicate identities and JSON/database totals. Commit only after these pass.
8. Generate a new dated ZIP. Include the new inventory, merged JSON/database, deltas, ledger, retry checkpoint and coverage report. Do not overwrite either delivered baseline archive.

## 9. Retry and scheduling policy

- Connection failures, timeouts, 429 and 5xx: allow the Notte Function's bounded retries, then retry the individual job later with exponential backoff and jitter; respect Retry-After when supplied. Keep a finite attempt budget.
- 401/403, CAPTCHA or explicit refusal: stop automated escalation and report the access problem. Do not rotate identities, bypass authentication or solve restrictions for this task.
- Classified missing questionnaire: do not retry immediately in a tight loop. Keep it unresolved and revisit on a slower schedule or after a definition/site change.
- Partial due to state limit: retry with `max_states: 20000` if lower before. If still partial, retain that fact; do not claim completeness or invent a larger supported limit.
- Partial due to a source condition mismatch: preserve the original. Retry later or inspect the normal public UI; do not rewrite the rule to force a successful outcome.
- Suggested routine: daily/weekly catalogue scan, extraction of new slugs only, and a separate low-frequency unresolved queue. Report catalogue discovery rate, extraction outcomes, question/branch gains and verified completeness independently.

## 10. Ready-to-use assignment for Codex

> Use the existing private MyScheme Eligibility Questionnaires Notte Function `8b227803-3d83-48c4-a906-2e0e2a17f7d4`. Preserve all original and recovery archives. Load all known slugs, including zero-question records. Scan the public catalogue through `mode=catalog` in resumable 100-record pages, repeat a lightweight pass if the live catalogue shifts, and deduplicate the union. Queue only genuinely new slugs for `mode=recover`, max_states 20000, conservative throttling and small batches. Persist run envelopes/results incrementally and poll saved run IDs after interruptions. Validate identities, original options/conditions, completeness flags and references. Merge transactionally without erasing prior successes, preserve selected language and history, and update the per-scheme question-count/confirmation inventory. Never equate zero extracted questions with confirmed absence, never invent missing content, never submit applications/final eligibility decisions, and do not bypass access restrictions. Produce a dated new ZIP with deltas, merged JSON/SQLite, counts, evidence, failures, retry checkpoint and coverage report. Follow this runbook for exact arguments and response handling.
