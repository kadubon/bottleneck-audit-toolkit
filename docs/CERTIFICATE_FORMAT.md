# Certificate Format

BATool emits a deterministic JSON certificate (`certificate.json`) and a deterministic summary text (`summary.txt`) for a given input JSONL log.

The certificate is intentionally **fail-closed**: it prefers `UNDECIDABLE` or `REJECT` over guessing, and it separates **claims** from **non-claims**.

## Verdict semantics

- `VERIFIED`: no reject/undecidable triggers, and at least one claim is produced.
- `UNDECIDABLE`: evidence is missing or ambiguous; the verifier refuses to guess.
- `REJECT`: hard contract violations prevent certification.

## Exit codes

- `0`: VERIFIED
- `1`: UNDECIDABLE
- `2`: REJECT

## Top-level fields (certificate.json)

- `schema_version` (string)
  Certificate schema version (currently `1.0.0`).

- `tool` (object)
  Tool identity, e.g. `{ "name": "batool", "version": "0.1.0" }`.

- `input_digest` (object)
  Digest of the canonicalized input events:
  - `alg`: currently `sha256`
  - `canonicalization`: currently `KEYSORT_UTF8`
  - `value`: hex digest string

- `run_id` (string)
  Run identifier inferred from the log. If multiple `run_id` values appear, the verifier emits `REJECT`.

- `strict_mode` (boolean)
  Whether strict validation was used.

- `verdict` (string enum)
  One of: `VERIFIED`, `UNDECIDABLE`, `REJECT`.

- `verdict_reasons` (object)
  Machine-readable triggers:
  - `reject`: list of reject reasons
  - `undecidable`: list of undecidable reasons

- `claims` (array)
  Machine-readable supported claims (may be empty). Claims are only meaningful in combination with `verdict`.

  Current claim types:
  - `useful_compute_floor` (steps). Evidence is based on observed `STEP_END` count only and does **not** prove training correctness.
  - `dominant_time_component` (labels such as `ALLREDUCE_DOMINANT`, `CHECKPOINT_DOMINANT`).
  - `integrity` (e.g. `OK` / `ALERT`, plus `contract_ok`).

  Evidence strength for `dominant_time_component` is derived from the number of paired events, not from statistical tail bounds.

  The integrity claim field `contract_ok` is true only when all contract obligations are satisfied.

- `non_claims` (array)
  Explicit statements of what is *not* supported, as objects like:
  `{ "topic": "...", "reason": "..." }`.

  Current `non_claims.topic` values include:
  - `dominant_time_component`
  - `useful_compute_floor`
  - `step_completeness`
  - `step_pairing`
  - `checkpoint_pairing`
  - `allreduce_pairing`
  - `usefulness_under_integrity_alert`
  - `verdict_undecidable`
  - `verifier_reject`

- `diagnostics` (object, optional)
  Informational details emitted when `verdict=REJECT`. These values are **not claims** and must not be treated as certified.

- `extensions` (object)
  Reserved for forward-compatible additions. New fields should be placed under `extensions` rather than the top level.

- `obligations` (object)
  Contract obligations:
  - `satisfied`: list of satisfied obligations
  - `violated`: list of violated obligations

- `data_quality` (object)
  Counts and missingness indicators, including:
  - `counts.events_total`
  - `counts.STEP_START`, `counts.STEP_END`, etc.
  - `duplicates_detected` (boolean)
  - `clock_skew_flags` (count)
  - `step_end_missing_rate` (float)

- `timing` (object)
  Aggregated durations (milliseconds) used for heuristic time-component detection.

## Determinism

- The certificate JSON is written with `sort_keys=true` and `indent=2`.
- Canonicalization for digests uses UTF-8 JSON with:
  - sorted keys,
  - separators `(",", ":")` (no extra whitespace),
  - `ensure_ascii=false`.
- The input digest is computed over the **line order** of the JSONL file: canonical bytes of each event joined by newline.

## Claims vs non-claims (interpretation rule)

- A **claim** appears only when the required evidence exists and is internally consistent under the verifier's validation rules.
- A **non-claim** is always explicit: missingness, ambiguity, or integrity warnings are surfaced as structured reasons.
- `UNDECIDABLE` / `REJECT` are not "errors": they are the *intended safe outputs* under insufficient or invalid telemetry.
