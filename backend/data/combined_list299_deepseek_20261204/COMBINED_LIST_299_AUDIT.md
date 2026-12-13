# Combined scheme list: conservative catalogue reconciliation

## Confirmed counts

- Input names: **299 unique names**.
- App catalogue size: **4,411 schemes**.
- Names matched by exact normalized title or an explicit alias in the earlier selection manifest: **86 names, mapping to 82 unique catalogue IDs**.
- Those 82 IDs with successful extraction records before this run: **60**.
- Previously unextracted confirmed IDs attempted: **22**.
- New successful extractions: **16** (15 in the main run and scheme 4408 in the one-item continuation).
- Final incomplete after retry: **5** (IDs 890, 1008, 1099, 2759, 3232).
- Interrupted with provider completion unknown: **1** (ID 4001). It was stopped after more than ten minutes and was deliberately not retried to avoid a possible duplicate paid request.
- No 429/rate-limit events were recorded in the runner summaries.

## Important matching limit

The 82 IDs above are a conservative confirmed subset. **The remaining 213 input names are not proven absent from the app.** They need review against catalogue names and variants before extraction. A fuzzy token pass produced false matches (for example, conflating national/urban and state-specific variants), so those suggestions were excluded instead of being treated as confirmed. This report does not claim a complete 299-name catalogue match.

## Run details

- Main extraction output: `data/combined_list299_deepseek_20261204/`.
- One-item continuation for scheme 4408: `data/combined_list299_deepseek_20261204/remaining_4408/`.
- Main run: DeepSeek, one worker, minimum 12-second interval, maximum two attempts per scheme.
- Scheme 4408: DeepSeek, one worker, maximum one attempt; completed in 181.6 seconds.
- Exact request IDs: 23, 34, 37, 39, 40, 500, 598, 599, 890, 1008, 1099, 1433, 1902, 1994, 2006, 2759, 3232, 3766, 3788, 3889, 4001, 4408.

## Follow-up needed

1. Review the five incomplete result files against their error notes before deciding on repair or a new provider call.
2. Check DeepSeek usage/logs for scheme 4001 before any retry.
3. Complete exact/alias reconciliation for the other 213 names. Do not assume these are absent, and do not run extraction on fuzzy candidates until confirmed.
