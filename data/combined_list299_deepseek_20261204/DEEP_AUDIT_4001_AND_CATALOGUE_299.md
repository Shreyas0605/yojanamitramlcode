# Deep audit: interrupted DeepSeek request and 299-name catalogue matching

## 1. Scheme 4001: can local evidence prove remote completion?

- Catalogue scheme: **Venture Capital Fund for Scheduled Castes** (ID 4001).
- The run database records attempt 1 as `interrupted_unknown`, with a start time of `2026-12-04T18:09:12.993880+00:00`. The worker entered `EM.run_one(...)`, which synchronously calls the extraction pipeline.
- The extractor only writes `4001.json` and its per-scheme ledger entry after `EX.run_extraction(...)` returns. Neither file exists for 4001. The worker log has no 4001 result line.
- There is no request ID, provider response ID, usage record, or saved partial response for this attempt. The call could have been accepted and processed remotely before the local worker was stopped, or the client could have been waiting without a completed response.
- **Conclusion:** local artifacts cannot establish whether DeepSeek completed or billed the request. They do establish that the extraction call was entered and no result was durably saved. Treat it as *possibly billed, result unrecoverable*; check the DeepSeek usage dashboard around the run time before considering a retry.
- No network/provider request was made for this audit.

## 2. Catalogue reconciliation

Input contains **299** unique names; catalogue contains **4411** entries.

- Exact normalized catalogue title: **49 input names**.
- Explicit alias recorded in the earlier approved selection manifest: **37 input names**.
- Combined confirmed matches: **86 input names -> 82 unique catalogue IDs**.
- Names requiring manual review: **212**. The attached JSON includes up to five candidate titles, scores, and flags per name. Similarity scores alone do not establish that a regional or narrower scheme is the same scheme.
- No candidate with a shared significant title token: **1**. This does not prove absence; it may use a different title or not appear in this catalogue.

This pass deliberately confirms only exact normalized titles and aliases already recorded in the earlier selection manifest. The previously reported 82 unique IDs are therefore a confirmed lower bound, not a complete census of the 299-name list.

### Examples of rejected fuzzy matches

- National Urban Livelihoods Mission must not be mapped to the catalogue’s Rural Livelihoods Mission record.
- A request for Scheduled Caste scholarship must not be mapped to a Scheduled Tribe record even when the title similarity is high.
- Generic national pension names must not be assigned to a Bihar/Punjab/Maharashtra/Sikkim state-specific entry without evidence that the requested item is that state variant.
- Explicit degree/diploma, urban/rural, phase, and state qualifiers must be retained when comparing titles.

## 3. Confirmed IDs' extraction status

Among the confirmed catalogue IDs, earlier successful extraction ledgers showed **60** successful IDs. The December run attempted the 22 without a prior successful record: **15** completed successfully in the main run, **5** ended incomplete after retry, **1** (4001) is interrupted/unknown, and **1** (4408) completed in the separate one-item continuation. No rate-limit events were logged.

Main run records, candidate match evidence, and per-scheme outputs remain in this directory. No extraction was run for the unresolved candidate names.
