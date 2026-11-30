# MiniBench V2.7 runtime contract

Status: deployed on `experiment/work-luna-sol-minibench-20261117`. Existing V1/V2 sealed envelopes and their author meanings remain valid.

## Research and routing

The existing refresh bridge, question ordering, eligibility checks, encrypted queue, one-POST rule, official readback, private-comment readback, and redacted receipt remain the production boundary. A is the independent Sol High primary forecast. B is Arena (Claude Opus High preferred); C is Gemini's strongest available no-cost model with high reasoning where supported. All three receive one frozen canonical evidence object and the same SHA-256 digest. B/C must not receive A's or each other's output, external search tools, or credentials. They have at most two model-generation HTTP calls apiece, with SDK retries disabled. After the first failure wait at least 60 seconds, or longer for `Retry-After`; if the deadline and submit reserve do not allow that wait, skip the retry. Missing credentials, provider errors, invalid output, or timeouts omit only that member. Never check account balance or initiate payment. If A is unavailable, use the existing controller fallback, accurately marked; B/C do not substitute for A.

The direct HTTP helper is `v27/aux_bridge.py`. It makes one visible request per call and exposes a bounded retry wrapper. Keys are arguments supplied by a private runtime; they are not read from repository files or printed. The caller must supply the actually selected provider model ID. No cloud Work secret injection or persistent private return path is claimed by this code. If the Work runtime cannot call a provider privately, skip that member and continue with A.

## Frozen evidence and output binding

`v27/fusion.py` implements UTF-8 canonical JSON (sorted keys, compact separators, no NaN) and SHA-256. Every admitted member binds a question ID, evidence digest, completion timestamp and structured forecast. Only outputs completed before the D decision deadline and passing the current official question contract are admitted. Keep failures and missing members as null/omitted; never substitute 0.5 or drop a valid member because of disagreement.

The V2.7 submit envelope uses `schema_version: 3`, `forecast_author: "ENSEMBLE_ARITHMETIC"`, `ensemble_members` with real A/B/C identifiers and member metadata, `evidence_sha256`, and the existing provenance fields (`sol_model`, `sol_effort`, `research_model`, `subagent_call_status`, `model_attestation`). It retains the existing `scope`, `tournament`, `mode`, and `source` constants, evidence cutoff, forecast timestamp, question identifiers, private rationale, sources, and official question type. The public receipt may expose only member IDs and model labels, never their outputs or rationale.

## D, E, G, F

D is an equal-weight arithmetic mean over every valid A/B/C member completed before the decision deadline; A is required. Binary forecasts average YES probabilities. Multiple-choice forecasts align by exact official option labels and average each option, then validate the sum. Numeric, date, and discrete forecasts are converted member-by-member with the existing `all_types_adapter.py` onto the exact current official CDF grid, including type, bounds, zero point, open-bound flags, units and `cdf_size`; D is the pointwise mean of these CDFs. The mixed CDF is validated again. The new direct-CDF input is accepted only for schema 3, only with `cdf_grid`, and never alongside percentiles. If fusion validation fails, preserve the failure and use valid A only; do not fabricate a successful fusion.

E is a pointwise median comparator and G is binary-only mean-logit consensus with the existing 0.001–0.999 safeguards. E and G are never submitted. F is a separate Sol High research pass after D is frozen; it can read member values/reasons and conduct its own research, but is sealed research-only and cannot delay D or later questions. Persist A–G privately or in a user-decryptable sealed archive when available; archival failure is `NOT_PERSISTED` and never blocks a valid D submission.

## Fixed D search and production safeguards

`V25_D_MARKET_FIXED_ROUTES.txt` is an unchanged copy of the supplied fixed five-platform specification. Execute its fixed P1/P2 routes and use P3 only if already available in the runtime; otherwise record `API_UNVERIFIED` and continue. Record source update time separately from retrieval time, preserve conflicts, and leave unavailable values null. No market access failure blocks other routes or questions.

Only the existing authorized live workflow submits forecasts. It must process only newly added, well-formed `live_pending/sealed-*.json` files from the triggering push. Pure code pushes and any `aux_pending` files produce no forecast POST. Retain official OPEN/not-forecasted/deadline checks, exact scale validation, one forecast POST, GET-only resolution of unknown POST outcomes, and forecast plus private-comment readback. The success state remains `FORECAST_AND_PRIVATE_COMMENT_CONFIRMED`. Never dispatch the live workflow manually for a test.
