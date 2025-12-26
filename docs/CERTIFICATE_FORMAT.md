# Certificate Format

BATool emits two deterministic artifacts:

1) A machine-readable JSON certificate (`certificate.json`)
2) A human-readable one-page summary (`summary.txt`)

The JSON certificate is the authoritative artifact. The summary is a derived, presentation-focused view.

## Design goals

- Fail closed: if evidence is missing or inconsistent, the verifier must not guess.
- Explicit boundaries: claims and non-claims must be clearly separated.
- Auditability: inputs, versions, and key assumptions are recorded.
- Determinism: identical inputs must yield identical outputs.

## JSON certificate (authoritative)

### Top-level fields

- `certificate_version` (string)  
  Version of the *certificate format* (SemVer). Example: `"1.0.0"`.

- `schema_version` (string)  
  Version of the *event log schema* expected by the verifier. Example: `"1.0.0"`.

- `tool` (object)  
  Identifies the verifier build.
  - `name` (string) Example: `"batool"`
  - `version` (string) Example: `"0.1.0"`

- `run_id` (string)  
  Run identifier inferred from input events. If inconsistent across events, verdict must be `REJECT`.

- `strict_mode` (boolean)  
  Whether strict validation was used.

- `input_digest` (object)  
  Digest over canonicalized input events (see Determinism).
  - `alg` (string) Example: `"sha256"`
  - `canonicalization` (string) Example: `"KEYSORT_UTF8"`
  - `value` (string) Hex-encoded digest

- `time_range` (object)  
  Inclusive range inferred from timestamps.
  - `start_ts_unix_ns` (integer)
  - `end_ts_unix_ns` (integer)

- `verdict` (string enum)  
  One of: `VERIFIED`, `UNDECIDABLE`, `REJECT`.

- `verdict_reasons` (object)  
  Machine-readable triggers that led to the verdict. Empty lists are allowed.
  - `reject` (array of strings)
  - `undecidable` (array of strings)

- `data_quality` (object)  
  Quantifies observability and integrity-relevant signals.
  - `event_count` (integer)
  - `by_type` (object map: event type -> count)
  - `missingness` (object; key rates are in `[0, 1]`)
    - `step_end_missing_rate` (number)
    - (optional additional rates may be added in minor versions)
  - `duplicates_detected` (integer)
  - `clock_skew_flags` (integer)

- `claims` (object)  
  Supported claims only. Absence of a claim means the verifier did not assert it.
  Suggested structure:
  - `useful_compute_floor` (object or null)
    - `value` (number or integer)
    - `unit` (string) Example: `"steps"`
    - `method_ref` (string) Reference label describing the computation rule
  - `dominant_bottleneck` (object or null)
    - `label` (string) Example: `"ALLREDUCE_TAIL"`
    - `evidence_strength` (string enum) `high` | `medium` | `low`
    - `undecidable_reason` (string, optional; present if label is `"UNDECIDABLE"`)
  - `integrity` (object)
    - `status` (string enum) `OK` | `ALERT`
    - `alerts_count` (integer)
    - `contract_ok` (boolean)

- `non_claims` (array of strings)  
  Explicit statements of what is not supported and why. Use plain, unambiguous sentences.
  Examples:
  - `"Checkpoint I/O bottleneck is UNDECIDABLE: missing CHECKPOINT_END for ckpt_id=..."`
  - `"Coverage is incomplete: STEP_START observed without corresponding STEP_END."`

- `obligations` (object)  
  Contract obligations tracked by the verifier.
  - `satisfied` (array of strings)
  - `violated` (array of strings)

- `timing` (object)  
  Aggregated durations used for heuristic bottleneck detection. This is *not* a causal model.
  - `step_total_ms` (integer)
  - `allreduce_total_ms` (integer)
  - `checkpoint_total_ms` (integer)
  - `known_total_ms` (integer)

### Optional fields (allowed, but should remain stable)

- `notes` (string or array)  
  Freeform notes intended for humans. Avoid placing normative claims here.

## Summary text (derived)

The summary is intended for meetings and quick review. It should include:

- tool name/version
- verdict and key reasons (at least one line)
- run_id
- input digest (shortened display allowed)
- claims (if any)
- key non-claims (top 3–5)
- integrity status

The summary must be deterministic (fixed ordering, fixed formatting).

## Determinism

- The JSON certificate is serialized with:
  - sorted keys
  - `indent=2`
  - stable newline convention (`\n`)
- Digest canonicalization:
  - Canonical JSON is produced by key-sorting all object keys recursively
  - UTF-8 encoding
  - no insignificant whitespace
  - numeric fields required as integers in the event schema (avoid floats)

Digest scope:
- The digest is computed over the canonicalized bytes of each event, concatenated with `\n`, in file order.

## Claims vs non-claims (normative rules)

- Claims MUST only appear when required evidence is present and consistent.
- When evidence is missing, inconsistent, or outside tolerance:
  - Prefer `UNDECIDABLE` with explicit `non_claims`, unless it is a hard contract violation → `REJECT`.
- The certificate MUST clearly distinguish:
  - what is asserted (claims),
  - what is not asserted (non-claims),
  - why (verdict_reasons, data_quality, obligations).

## Compatibility expectations

- New optional fields may be added in MINOR versions of the certificate format.
- Removing or changing the meaning of existing fields requires a MAJOR version bump.

